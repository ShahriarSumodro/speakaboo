import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../data/models/ielts_book_models.dart';
import '../../core/state/auth_provider.dart';
import '../../core/api/api_service.dart';

/// Vocabulary & grammar drills (Practice tab). Lessons live in the IELTS journey.
/// 1. Grammar Path linked directly to the learner's logged mistake patterns
/// 2. 5-Word Vocabulary Loop (meaning, collocations, bilingual story, quiz, reuse check -> Leitner SRS)
/// 3. 6-step Pronunciation Ladder (hear difference -> word -> phrase -> stress -> sentence -> talk)
class IeltsBookScreen extends StatefulWidget {
  final ApiService? api;
  final String? userId;
  final bool? banglaHelpOverride;

  const IeltsBookScreen({
    super.key,
    this.api,
    this.userId,
    this.banglaHelpOverride,
  });

  @override
  State<IeltsBookScreen> createState() => _IeltsBookScreenState();
}

class _IeltsBookScreenState extends State<IeltsBookScreen> {
  late final ApiService _api;
  bool _ownsApi = false;

  bool _loading = true;
  String? _error;
  BookCatalogResponse? _catalog;
  GrammarPathResponse? _grammar;

  int _activeTab = 0; // 0: Grammar, 1: Vocab Loop, 2: Pronunciation

  int _selectedVocabIdx = 0;
  final Map<String, String> _vocabQuizAnswers = {};
  final TextEditingController _reuseController = TextEditingController();
  VocabReuseResult? _reuseResult;
  bool _checkingReuse = false;

  @override
  void initState() {
    super.initState();
    if (widget.api != null) {
      _api = widget.api!;
    } else {
      _api = ApiService();
      _ownsApi = true;
    }
    WidgetsBinding.instance.addPostFrameCallback((_) => _loadData());
  }

  @override
  void dispose() {
    _reuseController.dispose();
    if (_ownsApi) {
      _api.dispose();
    }
    super.dispose();
  }

  String? _resolvedUserId() {
    if (widget.userId != null) return widget.userId;
    try {
      return context.read<AuthProvider>().profile?.userId;
    } catch (_) {
      return null;
    }
  }

  bool _banglaEnabled() {
    if (widget.banglaHelpOverride != null) return widget.banglaHelpOverride!;
    try {
      return context.read<AuthProvider>().profile?.banglaHelpEnabled ?? true;
    } catch (_) {
      return true;
    }
  }

  Future<void> _loadData() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final bangla = _banglaEnabled();
      final uid = _resolvedUserId();
      final catalogFuture = _api.getBookCatalog(banglaHelpEnabled: bangla);
      final grammarFuture = (uid != null && uid.isNotEmpty)
          ? _api.getPersonalizedGrammarPath(uid, banglaHelpEnabled: bangla)
          : Future<GrammarPathResponse?>.value(null);

      final catalog = await catalogFuture;
      final grammar = await grammarFuture;
      if (!mounted) return;
      setState(() {
        _catalog = catalog;
        _grammar = grammar;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = e.toString();
        _loading = false;
      });
    }
  }

  Future<void> _submitVocabReuse(String loopId) async {
    final text = _reuseController.text.trim();
    if (text.isEmpty) return;
    setState(() => _checkingReuse = true);
    try {
      final result = await _api.submitVocabLoopReuse(
        userId: _resolvedUserId(),
        loopId: loopId,
        responseText: text,
      );
      if (!mounted) return;
      setState(() {
        _reuseResult = result;
        _checkingReuse = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = e.toString();
        _checkingReuse = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      appBar: AppBar(
        title: const Text('Vocabulary & grammar'),
        actions: [
          IconButton(
            tooltip: 'Reload',
            onPressed: _loadData,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            child: SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              child: Row(
                children: [
                  _tabChip('Grammar Path', 0),
                  const SizedBox(width: 8),
                  _tabChip('Vocab Loop', 1),
                  const SizedBox(width: 8),
                  _tabChip('Pronunciation Ladder', 2),
                ],
              ),
            ),
          ),
          Expanded(
            child: _loading
                ? const Center(child: CircularProgressIndicator())
                : _error != null
                    ? Center(
                        child: Padding(
                          padding: const EdgeInsets.all(20),
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Text(_error!, textAlign: TextAlign.center),
                              const SizedBox(height: 12),
                              FilledButton(
                                onPressed: _loadData,
                                child: const Text('Try Again'),
                              ),
                            ],
                          ),
                        ),
                      )
                    : SingleChildScrollView(
                        padding: const EdgeInsets.all(16),
                        child: _buildActiveSection(theme),
                      ),
          ),
        ],
      ),
    );
  }

  Widget _tabChip(String label, int index) {
    return ChoiceChip(
      label: Text(label),
      selected: _activeTab == index,
      onSelected: (_) => setState(() => _activeTab = index),
    );
  }

  Widget _buildActiveSection(ThemeData theme) {
    switch (_activeTab) {
      case 0:
        return _buildGrammarTab(theme);
      case 1:
        return _buildVocabTab(theme);
      case 2:
      default:
        return _buildPronunciationTab(theme);
    }
  }

  Widget _buildGrammarTab(ThemeData theme) {
    final grammar = _grammar;
    if (grammar == null) {
      return const Text(
          'Sign in or complete a diagnostic/speaking turn first so your grammar mistakes can personalize this path.');
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          grammar.personalized
              ? 'Personalized From Your Real Mistakes'
              : 'Starter Grammar Foundation',
          style: theme.textTheme.titleLarge,
        ),
        const SizedBox(height: 6),
        Text(grammar.note),
        const SizedBox(height: 14),
        for (final mod in grammar.modules)
          _sectionCard(
            theme,
            '${mod.title}${mod.occurrences > 0 ? ' (${mod.occurrences}x logged)' : ''}',
            Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(mod.rule),
                if (mod.banglaRule.isNotEmpty) ...[
                  const SizedBox(height: 6),
                  Text(mod.banglaRule),
                ],
                const SizedBox(height: 8),
                Text('Example: ${mod.fixExample}',
                    style: const TextStyle(fontWeight: FontWeight.w600)),
                if (mod.yourRecentSlips.isNotEmpty) ...[
                  const SizedBox(height: 8),
                  const Text('Your recent logged slips:',
                      style: TextStyle(fontWeight: FontWeight.w600)),
                  for (final slip in mod.yourRecentSlips)
                    Text('• "${slip.original}" → "${slip.better}"'),
                ],
              ],
            ),
          ),
      ],
    );
  }

  Widget _buildVocabTab(ThemeData theme) {
    final loops = _catalog?.vocabLoops ?? const <VocabLoopSet>[];
    if (loops.isEmpty) return const Text('No vocabulary loops loaded.');
    final idx = _selectedVocabIdx < loops.length ? _selectedVocabIdx : 0;
    final loop = loops[idx];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Wrap(
          spacing: 8,
          children: [
            for (int i = 0; i < loops.length; i++)
              ChoiceChip(
                label: Text(loops[i].title),
                selected: idx == i,
                onSelected: (_) => setState(() {
                  _selectedVocabIdx = i;
                  _vocabQuizAnswers.clear();
                  _reuseResult = null;
                }),
              ),
          ],
        ),
        const SizedBox(height: 12),
        if (loop.banglaTitle.isNotEmpty)
          Text(loop.banglaTitle, style: theme.textTheme.titleMedium),
        const SizedBox(height: 10),
        _sectionCard(
          theme,
          'Step 1: 5 Words, Collocations & Meanings',
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              for (final w in loop.words)
                Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text('${w.word} ${w.phonetic} — ${w.meaningEn}',
                          style: const TextStyle(fontWeight: FontWeight.w600)),
                      if (w.meaningBn.isNotEmpty) Text('Bangla: ${w.meaningBn}'),
                      Text('Collocations: ${w.collocations.join(' | ')}'),
                      Text('Example: ${w.example}'),
                    ],
                  ),
                ),
            ],
          ),
        ),
        _sectionCard(
          theme,
          'Step 2: Bilingual Story in Context',
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(loop.storyEn),
              if (loop.storyBn.isNotEmpty) ...[
                const SizedBox(height: 8),
                Text(loop.storyBn),
              ],
            ],
          ),
        ),
        _sectionCard(
          theme,
          'Step 3: Quick Meaning Quiz',
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              for (final q in loop.quiz) ...[
                Text(q.prompt, style: const TextStyle(fontWeight: FontWeight.w600)),
                const SizedBox(height: 6),
                Wrap(
                  spacing: 8,
                  children: [
                    for (final opt in q.options)
                      ChoiceChip(
                        label: Text(opt),
                        selected: _vocabQuizAnswers[q.id] == opt,
                        onSelected: (_) =>
                            setState(() => _vocabQuizAnswers[q.id] = opt),
                      ),
                  ],
                ),
                if (_vocabQuizAnswers[q.id] != null)
                  Padding(
                    padding: const EdgeInsets.only(top: 4, bottom: 8),
                    child: Text(
                      _vocabQuizAnswers[q.id] == q.answer
                          ? 'Correct!'
                          : 'Target word: ${q.answer}',
                    ),
                  )
                else
                  const SizedBox(height: 8),
              ],
            ],
          ),
        ),
        _sectionCard(
          theme,
          'Step 4: Active Reuse (Speaking / Writing) -> Spaced Review',
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(loop.reusePrompt),
              const SizedBox(height: 10),
              TextField(
                controller: _reuseController,
                maxLines: 3,
                decoration: const InputDecoration(
                  hintText: 'Write 2+ sentences using at least 2 target words...',
                  border: OutlineInputBorder(),
                ),
              ),
              const SizedBox(height: 10),
              FilledButton(
                onPressed: _checkingReuse ? null : () => _submitVocabReuse(loop.id),
                child: Text(_checkingReuse ? 'Checking...' : 'Verify Reuse & Save to SRS'),
              ),
              if (_reuseResult != null) ...[
                const SizedBox(height: 8),
                Text(_reuseResult!.feedback),
              ],
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildPronunciationTab(ThemeData theme) {
    final steps = _catalog?.pronunciationLadder ?? const <PronunciationLadderStep>[];
    if (steps.isEmpty) return const Text('No pronunciation ladder loaded.');

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('6-Step Pronunciation Ladder', style: theme.textTheme.titleLarge),
        const SizedBox(height: 6),
        const Text(
            'Hear difference -> Word stress -> Phrase linking -> Contrast stress -> Full sentence -> Mini-talk.'),
        const SizedBox(height: 12),
        for (final step in steps)
          _sectionCard(
            theme,
            step.title,
            Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (step.banglaTip.isNotEmpty) ...[
                  Text(step.banglaTip),
                  const SizedBox(height: 8),
                ],
                for (final item in step.practiceItems)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 6),
                    child: Text(
                      item.entries.map((e) => '${e.key}: ${e.value}').join(' — '),
                    ),
                  ),
                if (step.honestNote.isNotEmpty) ...[
                  const SizedBox(height: 6),
                  Text(step.honestNote,
                      style: theme.textTheme.bodySmall
                          ?.copyWith(fontStyle: FontStyle.italic)),
                ],
              ],
            ),
          ),
      ],
    );
  }

  Widget _sectionCard(ThemeData theme, String title, Widget child) {
    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: theme.colorScheme.surface,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: theme.colorScheme.outlineVariant),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(title, style: theme.textTheme.titleMedium),
          const SizedBox(height: 8),
          child,
        ],
      ),
    );
  }
}
