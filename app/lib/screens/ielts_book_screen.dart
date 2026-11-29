import 'dart:async';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../models/ielts_book_models.dart';
import '../providers/auth_provider.dart';
import '../services/api_service.dart';

/// Complete "Book" Workspace:
/// 1. 7-step IELTS Lessons (lesson, strategy, worked example, weak vs strong, guided practice, timed test, review)
/// 2. Grammar Path linked directly to the learner's logged mistake patterns
/// 3. 5-Word Vocabulary Loop (meaning, collocations, bilingual story, quiz, reuse check -> Leitner SRS)
/// 4. 6-step Pronunciation Ladder (hear difference -> word -> phrase -> stress -> sentence -> talk)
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

  int _activeTab = 0; // 0: Lessons, 1: Grammar, 2: Vocab Loop, 3: Pronunciation
  String _selectedSkill = '';
  int _selectedLessonIdx = 0;
  String? _guidedAnswer;
  final Map<String, String> _timedAnswers = {};
  bool _showTimedResults = false;
  int _timedRemaining = 0;
  Timer? _timedTimer;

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
    _timedTimer?.cancel();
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
      final catalogFuture = _api.getBookCatalog(
        skill: _selectedSkill.isEmpty ? null : _selectedSkill,
        banglaHelpEnabled: bangla,
      );
      final grammarFuture = (uid != null && uid.isNotEmpty)
          ? _api.getPersonalizedGrammarPath(uid, banglaHelpEnabled: bangla)
          : Future<GrammarPathResponse?>.value(null);

      final catalog = await catalogFuture;
      final grammar = await grammarFuture;
      if (!mounted) return;
      setState(() {
        _catalog = catalog;
        _grammar = grammar;
        _selectedLessonIdx = 0;
        _guidedAnswer = null;
        _timedAnswers.clear();
        _showTimedResults = false;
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

  void _startTimedDrill(int seconds) {
    _timedTimer?.cancel();
    setState(() {
      _timedRemaining = seconds;
      _showTimedResults = false;
      _timedAnswers.clear();
    });
    _timedTimer = Timer.periodic(const Duration(seconds: 1), (t) {
      if (!mounted) {
        t.cancel();
        return;
      }
      if (_timedRemaining <= 1) {
        t.cancel();
        setState(() {
          _timedRemaining = 0;
          _showTimedResults = true;
        });
      } else {
        setState(() => _timedRemaining -= 1);
      }
    });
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
        title: const Text('IELTS Book & Drills'),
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
                  _tabChip('Lessons', 0),
                  const SizedBox(width: 8),
                  _tabChip('Grammar Path', 1),
                  const SizedBox(width: 8),
                  _tabChip('Vocab Loop', 2),
                  const SizedBox(width: 8),
                  _tabChip('Pronunciation Ladder', 3),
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
        return _buildLessonsTab(theme);
      case 1:
        return _buildGrammarTab(theme);
      case 2:
        return _buildVocabTab(theme);
      case 3:
      default:
        return _buildPronunciationTab(theme);
    }
  }

  Widget _buildLessonsTab(ThemeData theme) {
    final lessons = _catalog?.lessons ?? const <BookLesson>[];
    if (lessons.isEmpty) {
      return const Text('No Book lessons available for this filter yet.');
    }
    final safeIdx = _selectedLessonIdx < lessons.length ? _selectedLessonIdx : 0;
    final current = lessons[safeIdx];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Wrap(
          spacing: 8,
          children: [
            for (final s in const ['', 'reading', 'listening', 'writing', 'speaking'])
              ChoiceChip(
                label: Text(s.isEmpty ? 'All Skills' : s.toUpperCase()),
                selected: _selectedSkill == s,
                onSelected: (_) {
                  setState(() => _selectedSkill = s);
                  _loadData();
                },
              ),
          ],
        ),
        const SizedBox(height: 12),
        if (lessons.length > 1)
          DropdownButtonFormField<int>(
            initialValue: safeIdx,
            decoration: const InputDecoration(
              labelText: 'Select Lesson Module',
              border: OutlineInputBorder(),
            ),
            items: [
              for (int i = 0; i < lessons.length; i++)
                DropdownMenuItem(
                  value: i,
                  child: Text('[${lessons[i].skill.toUpperCase()}] ${lessons[i].title}'),
                ),
            ],
            onChanged: (val) {
              if (val != null) {
                _timedTimer?.cancel();
                setState(() {
                  _selectedLessonIdx = val;
                  _guidedAnswer = null;
                  _timedAnswers.clear();
                  _showTimedResults = false;
                  _timedRemaining = 0;
                });
              }
            },
          ),
        const SizedBox(height: 16),
        Text(current.title, style: theme.textTheme.titleLarge),
        const SizedBox(height: 4),
        Text(
          '${current.questionType} • Status: ${current.reviewStatus}',
          style: theme.textTheme.bodySmall,
        ),
        if (current.banglaSummary.isNotEmpty) ...[
          const SizedBox(height: 8),
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(
              color: theme.colorScheme.surfaceContainerHighest,
              borderRadius: BorderRadius.circular(8),
            ),
            child: Text(current.banglaSummary),
          ),
        ],
        const SizedBox(height: 14),
        _sectionCard(theme, '1. Lesson Core', Text(current.lesson)),
        _sectionCard(
          theme,
          '2. Strategy Steps',
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              for (final step in current.strategy)
                Padding(
                  padding: const EdgeInsets.only(bottom: 4),
                  child: Text('• $step'),
                ),
            ],
          ),
        ),
        _sectionCard(
          theme,
          '3. Worked Example',
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(current.workedExample.passageSnippet),
              const SizedBox(height: 6),
              Text('Prompt: ${current.workedExample.statement}',
                  style: const TextStyle(fontWeight: FontWeight.w600)),
              Text('Answer: ${current.workedExample.answer}'),
              Text('Why: ${current.workedExample.explanation}'),
            ],
          ),
        ),
        _sectionCard(
          theme,
          '4. Weak vs. Strong Approach',
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Weak: ${current.weakVsStrong.weak}'),
              const SizedBox(height: 6),
              Text('Strong: ${current.weakVsStrong.strong}',
                  style: const TextStyle(fontWeight: FontWeight.w600)),
              const SizedBox(height: 4),
              Text(current.weakVsStrong.whyBetter),
            ],
          ),
        ),
        _sectionCard(
          theme,
          '5. Guided Practice',
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(current.guidedPractice.passage),
              const SizedBox(height: 6),
              Text(current.guidedPractice.question,
                  style: const TextStyle(fontWeight: FontWeight.w600)),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final opt in current.guidedPractice.options)
                    ChoiceChip(
                      label: Text(opt),
                      selected: _guidedAnswer == opt,
                      onSelected: (_) => setState(() => _guidedAnswer = opt),
                    ),
                ],
              ),
              if (_guidedAnswer != null) ...[
                const SizedBox(height: 8),
                Text(
                  _guidedAnswer == current.guidedPractice.answer
                      ? 'Correct! ${current.guidedPractice.explanation}'
                      : 'Hint: ${current.guidedPractice.hint} (Answer: ${current.guidedPractice.answer})',
                ),
              ],
            ],
          ),
        ),
        _sectionCard(
          theme,
          '6. Timed Mini-Test (${current.timedTest.timeLimitSeconds}s)',
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  ElevatedButton(
                    onPressed: () =>
                        _startTimedDrill(current.timedTest.timeLimitSeconds),
                    child: Text(_timedRemaining > 0
                        ? 'Remaining: ${_timedRemaining}s'
                        : 'Start Timed Check'),
                  ),
                  const SizedBox(width: 12),
                  OutlinedButton(
                    onPressed: () {
                      _timedTimer?.cancel();
                      setState(() => _showTimedResults = true);
                    },
                    child: const Text('Check Answers'),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              for (final q in current.timedTest.questions) ...[
                Text(q.prompt, style: const TextStyle(fontWeight: FontWeight.w600)),
                const SizedBox(height: 6),
                Wrap(
                  spacing: 8,
                  children: [
                    for (final opt in q.options)
                      ChoiceChip(
                        label: Text(opt),
                        selected: _timedAnswers[q.id] == opt,
                        onSelected: (_) =>
                            setState(() => _timedAnswers[q.id] = opt),
                      ),
                  ],
                ),
                if (_showTimedResults)
                  Padding(
                    padding: const EdgeInsets.only(top: 4, bottom: 10),
                    child: Text(
                      _timedAnswers[q.id] == q.answer
                          ? 'Correct — ${q.explanation}'
                          : 'Answer: ${q.answer} — ${q.explanation}',
                    ),
                  )
                else
                  const SizedBox(height: 10),
              ],
            ],
          ),
        ),
        _sectionCard(
          theme,
          '7. Self-Review Checklist',
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              for (final c in current.reviewChecklist)
                Padding(
                  padding: const EdgeInsets.only(bottom: 4),
                  child: Text('✓ $c'),
                ),
            ],
          ),
        ),
      ],
    );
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
