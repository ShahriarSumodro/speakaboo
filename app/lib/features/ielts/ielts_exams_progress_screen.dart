import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../data/models/ielts_exams_models.dart';
import '../../core/state/auth_provider.dart';
import '../../core/api/api_service.dart';

/// Unified IELTS Exams & Progress Workspace:
/// 1. 4 Academic + 4 General Full Mocks & Section Mocks (official rounding + approximate disclosures)
/// 2. Filterable Question Bank & Bookmarks
/// 3. "My Mistakes" review queue across Listening, Reading & logged Writing/Speaking errors
/// 4. Honest Progress Analytics (by skill, question type, error type, timeline, old vs new & Dhaka countdown)
///    strictly separating Effort (XP/streak) from Band estimates.
class IeltsExamsProgressScreen extends StatefulWidget {
  final ApiService? api;
  final String? userId;
  final String? examTypeOverride;

  const IeltsExamsProgressScreen({
    super.key,
    this.api,
    this.userId,
    this.examTypeOverride,
  });

  @override
  State<IeltsExamsProgressScreen> createState() =>
      _IeltsExamsProgressScreenState();
}

class _IeltsExamsProgressScreenState extends State<IeltsExamsProgressScreen> {
  late final ApiService _api;
  bool _ownsApi = false;

  int _activeTab = 0; // 0: Mocks, 1: Bank & Bookmarks, 2: Mistakes, 3: Progress
  bool _loading = true;
  String? _error;

  String _examFilter = 'ielts_academic';
  String _skillFilter = '';
  String _searchQuery = '';
  final TextEditingController _searchCtrl = TextEditingController();

  MocksCatalogResponse? _mocks;
  List<QuestionBankItem> _bankItems = const [];
  List<QuestionBookmark> _bookmarks = const [];
  List<ExamMistakeItem> _mistakes = const [];
  ExamProgressAnalytics? _progress;

  FullMockScoreResult? _lastFullMockScore;
  final TextEditingController _lBandCtrl = TextEditingController(text: '6.5');
  final TextEditingController _rBandCtrl = TextEditingController(text: '7.0');
  final TextEditingController _wBandCtrl = TextEditingController(text: '6.5');
  final TextEditingController _sBandCtrl = TextEditingController(text: '7.0');

  @override
  void initState() {
    super.initState();
    if (widget.api != null) {
      _api = widget.api!;
    } else {
      _api = ApiService();
      _ownsApi = true;
    }
    if (widget.examTypeOverride != null) {
      _examFilter = widget.examTypeOverride!;
    }
    WidgetsBinding.instance.addPostFrameCallback((_) => _loadAll());
  }

  @override
  void dispose() {
    _searchCtrl.dispose();
    _lBandCtrl.dispose();
    _rBandCtrl.dispose();
    _wBandCtrl.dispose();
    _sBandCtrl.dispose();
    if (_ownsApi) _api.dispose();
    super.dispose();
  }

  String _resolvedUserId() {
    if (widget.userId != null) return widget.userId!;
    try {
      return context.read<AuthProvider>().profile?.userId ?? '';
    } catch (_) {
      return '';
    }
  }

  Future<void> _loadAll() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final uid = _resolvedUserId();
      final mocks = await _api.getMocksCatalog(examType: _examFilter);
      final bank = await _api.getQuestionBank(
        skill: _skillFilter.isEmpty ? null : _skillFilter,
        examType: _examFilter,
        query: _searchQuery.isEmpty ? null : _searchQuery,
      );
      List<QuestionBookmark> bms = const [];
      List<ExamMistakeItem> mis = const [];
      ExamProgressAnalytics? prog;

      if (uid.isNotEmpty) {
        bms = await _api.getBookmarks(uid);
        mis = await _api.getMyMistakes(uid);
        prog = await _api.getExamProgress(uid);
      }

      if (!mounted) return;
      setState(() {
        _mocks = mocks;
        _bankItems = bank;
        _bookmarks = bms;
        _mistakes = mis;
        _progress = prog;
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

  Future<void> _toggleBookmark(QuestionBankItem item) async {
    final uid = _resolvedUserId();
    if (uid.isEmpty) return;
    final already = _bookmarks.any((b) => b.itemId == item.itemId);
    try {
      if (already) {
        await _api.deleteBookmark(uid, item.itemId);
      } else {
        await _api.createBookmark(
          userId: uid,
          itemId: item.itemId,
          skill: item.skill,
          examType: item.examType,
          questionType: item.questionType,
          title: item.title,
        );
      }
      final updated = await _api.getBookmarks(uid);
      if (!mounted) return;
      setState(() => _bookmarks = updated);
    } catch (e) {
      if (!mounted) return;
      setState(() => _error = e.toString());
    }
  }

  Future<void> _toggleMistakeResolved(ExamMistakeItem item) async {
    final uid = _resolvedUserId();
    if (uid.isEmpty) return;
    try {
      await _api.resolveExamMistake(
        userId: uid,
        skill: item.skill,
        questionId: item.questionId,
        resolved: !item.resolved,
      );
      final updated = await _api.getMyMistakes(uid);
      if (!mounted) return;
      setState(() => _mistakes = updated);
    } catch (e) {
      if (!mounted) return;
      setState(() => _error = e.toString());
    }
  }

  Future<void> _calculateFullMockScore(String mockId) async {
    final uid = _resolvedUserId();
    if (uid.isEmpty) return;
    try {
      final res = await _api.submitFullMockScore(
        userId: uid,
        mockId: mockId,
        listeningBand: double.tryParse(_lBandCtrl.text.trim()),
        readingBand: double.tryParse(_rBandCtrl.text.trim()),
        writingBand: double.tryParse(_wBandCtrl.text.trim()),
        speakingBand: double.tryParse(_sBandCtrl.text.trim()),
      );
      final prog = await _api.getExamProgress(uid);
      if (!mounted) return;
      setState(() {
        _lastFullMockScore = res;
        _progress = prog;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() => _error = e.toString());
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      appBar: AppBar(
        title: const Text('Exams & Progress'),
        actions: [
          IconButton(
            tooltip: 'Refresh',
            onPressed: _loadAll,
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            child: Wrap(
              spacing: 8,
              runSpacing: 6,
              children: [
                ChoiceChip(
                  label: const Text('Full & Section Mocks'),
                  selected: _activeTab == 0,
                  onSelected: (_) => setState(() => _activeTab = 0),
                ),
                ChoiceChip(
                  label: const Text('Question Bank & Bookmarks'),
                  selected: _activeTab == 1,
                  onSelected: (_) => setState(() => _activeTab = 1),
                ),
                ChoiceChip(
                  label: Text('My Mistakes (${_mistakes.length})'),
                  selected: _activeTab == 2,
                  onSelected: (_) => setState(() => _activeTab = 2),
                ),
                ChoiceChip(
                  label: const Text('Progress & Countdown'),
                  selected: _activeTab == 3,
                  onSelected: (_) => setState(() => _activeTab = 3),
                ),
              ],
            ),
          ),
          Expanded(
            child: _loading
                ? const Center(child: CircularProgressIndicator())
                : _error != null
                    ? Center(
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Text(_error!, textAlign: TextAlign.center),
                            const SizedBox(height: 10),
                            FilledButton(
                                onPressed: _loadAll,
                                child: const Text('Retry')),
                          ],
                        ),
                      )
                    : SingleChildScrollView(
                        padding: const EdgeInsets.all(16),
                        child: _buildBody(theme),
                      ),
          ),
        ],
      ),
    );
  }

  Widget _buildBody(ThemeData theme) {
    switch (_activeTab) {
      case 0:
        return _buildMocksTab(theme);
      case 1:
        return _buildBankTab(theme);
      case 2:
        return _buildMistakesTab(theme);
      case 3:
      default:
        return _buildProgressTab(theme);
    }
  }

  Widget _buildMocksTab(ThemeData theme) {
    final full = _mocks?.fullMocks ?? const <FullMockSet>[];
    final sec = _mocks?.sectionMocks ?? const {};

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Wrap(
          spacing: 8,
          children: [
            ChoiceChip(
              label: const Text('Academic'),
              selected: _examFilter == 'ielts_academic',
              onSelected: (_) {
                setState(() => _examFilter = 'ielts_academic');
                _loadAll();
              },
            ),
            ChoiceChip(
              label: const Text('General Training'),
              selected: _examFilter == 'ielts_general',
              onSelected: (_) {
                setState(() => _examFilter = 'ielts_general');
                _loadAll();
              },
            ),
          ],
        ),
        const SizedBox(height: 14),
        Text(
          'Full 4-Skill Mock Exams (${full.length} sets)',
          style: theme.textTheme.titleLarge,
        ),
        const SizedBox(height: 6),
        const Text(
          'Official IELTS overall = arithmetic mean of Listening, Reading, Writing & Speaking rounded to nearest 0.5 band. L/R conversions are labelled approximate.',
        ),
        const SizedBox(height: 12),
        for (final m in full)
          Container(
            width: double.infinity,
            margin: const EdgeInsets.only(bottom: 10),
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: theme.colorScheme.outlineVariant),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(m.title, style: theme.textTheme.titleMedium),
                const SizedBox(height: 4),
                Text(
                    'L: ${m.listeningTestId} • R: ${m.readingTestId} • W: ${m.writingTask1Id} + ${m.writingTask2Id} • S: ${m.speakingSetId}'),
                const SizedBox(height: 8),
                ElevatedButton(
                  onPressed: () => _calculateFullMockScore(m.id),
                  child: const Text('Compute Official Overall Score'),
                ),
              ],
            ),
          ),
        const SizedBox(height: 10),
        Text('Quick Section Score Calculator (Mock Summary)',
            style: theme.textTheme.titleMedium),
        const SizedBox(height: 8),
        Row(
          children: [
            Expanded(
              child: TextField(
                controller: _lBandCtrl,
                decoration: const InputDecoration(
                    labelText: 'L (Approx)', border: OutlineInputBorder()),
              ),
            ),
            const SizedBox(width: 8),
            Expanded(
              child: TextField(
                controller: _rBandCtrl,
                decoration: const InputDecoration(
                    labelText: 'R (Approx)', border: OutlineInputBorder()),
              ),
            ),
            const SizedBox(width: 8),
            Expanded(
              child: TextField(
                controller: _wBandCtrl,
                decoration: const InputDecoration(
                    labelText: 'W', border: OutlineInputBorder()),
              ),
            ),
            const SizedBox(width: 8),
            Expanded(
              child: TextField(
                controller: _sBandCtrl,
                decoration: const InputDecoration(
                    labelText: 'S (No Pron.)', border: OutlineInputBorder()),
              ),
            ),
          ],
        ),
        if (_lastFullMockScore != null) ...[
          const SizedBox(height: 12),
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: theme.colorScheme.surfaceContainerHighest,
              borderRadius: BorderRadius.circular(10),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  _lastFullMockScore!.isComplete
                      ? 'Official Overall Band: ${_lastFullMockScore!.overallBand} (Range: ${_lastFullMockScore!.overallBandRange}, Mean: ${_lastFullMockScore!.rawAverage})'
                      : 'Incomplete Mock — missing: ${_lastFullMockScore!.missingSections.join(', ')}',
                  style: const TextStyle(fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 4),
                Text(_lastFullMockScore!.honestNotice),
              ],
            ),
          ),
        ],
        const SizedBox(height: 16),
        Text('Section Mocks Available', style: theme.textTheme.titleMedium),
        for (final entry in sec.entries)
          Padding(
            padding: const EdgeInsets.only(top: 6),
            child: Text(
                '• ${entry.key.toUpperCase()}: ${entry.value.length} section sets ready'),
          ),
      ],
    );
  }

  Widget _buildBankTab(ThemeData theme) {
    final bookmarkedIds = _bookmarks.map((b) => b.itemId).toSet();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        TextField(
          controller: _searchCtrl,
          decoration: InputDecoration(
            labelText: 'Search questions, prompts or types',
            border: const OutlineInputBorder(),
            suffixIcon: IconButton(
              onPressed: () {
                _searchQuery = _searchCtrl.text;
                _loadAll();
              },
              icon: const Icon(Icons.search),
            ),
          ),
          onSubmitted: (v) {
            _searchQuery = v;
            _loadAll();
          },
        ),
        const SizedBox(height: 10),
        Wrap(
          spacing: 8,
          children: [
            for (final sk in const ['', 'listening', 'reading', 'writing', 'speaking'])
              ChoiceChip(
                label: Text(sk.isEmpty ? 'ALL' : sk.toUpperCase()),
                selected: _skillFilter == sk,
                onSelected: (_) {
                  setState(() => _skillFilter = sk);
                  _loadAll();
                },
              ),
          ],
        ),
        const SizedBox(height: 12),
        if (_bookmarks.isNotEmpty) ...[
          Text('Saved Bookmarks (${_bookmarks.length})',
              style: theme.textTheme.titleMedium),
          for (final bm in _bookmarks)
            Text('★ [${bm.skill.toUpperCase()}] ${bm.title}'),
          const Divider(height: 24),
        ],
        Text('Question Bank (${_bankItems.length} shown)',
            style: theme.textTheme.titleMedium),
        const SizedBox(height: 8),
        for (final item in _bankItems.take(25))
          ListTile(
            contentPadding: EdgeInsets.zero,
            title: Text(item.title),
            subtitle: Text('${item.questionType} • ${item.reviewStatus}\n${item.prompt}'),
            isThreeLine: true,
            trailing: IconButton(
              tooltip: 'Bookmark question',
              onPressed: () => _toggleBookmark(item),
              icon: Icon(
                bookmarkedIds.contains(item.itemId)
                    ? Icons.bookmark
                    : Icons.bookmark_border,
              ),
            ),
          ),
      ],
    );
  }

  Widget _buildMistakesTab(ThemeData theme) {
    if (_mistakes.isEmpty) {
      return const Text(
          'No mistakes logged yet. Any wrong Listening/Reading items or Speaking/Writing error patterns will appear here automatically.');
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('My Mistakes Review Queue', style: theme.textTheme.titleLarge),
        const SizedBox(height: 10),
        for (final m in _mistakes)
          Container(
            width: double.infinity,
            margin: const EdgeInsets.only(bottom: 10),
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(10),
              border: Border.all(color: theme.colorScheme.outlineVariant),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('[${m.skill.toUpperCase()}] ${m.questionType}',
                    style: theme.textTheme.labelMedium),
                const SizedBox(height: 4),
                Text(m.prompt, style: const TextStyle(fontWeight: FontWeight.w600)),
                Text('Your answer: ${m.userAnswer}  |  Better: ${m.correctAnswer}'),
                if (m.provingDetail.isNotEmpty)
                  Text('Evidence: ${m.provingDetail}'),
                const SizedBox(height: 6),
                OutlinedButton(
                  onPressed: () => _toggleMistakeResolved(m),
                  child: Text(m.resolved ? 'Resolved ✓ (Reopen)' : 'Mark Reviewed'),
                ),
              ],
            ),
          ),
      ],
    );
  }

  Widget _buildProgressTab(ThemeData theme) {
    final prog = _progress;
    if (prog == null) {
      return const Text('Sign in to view your countdown and progress analytics.');
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Container(
          width: double.infinity,
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: theme.colorScheme.outlineVariant),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Exam Countdown (Asia/Dhaka: ${prog.todayDhaka})',
                  style: theme.textTheme.titleMedium),
              Text(prog.daysRemaining != null
                  ? '${prog.daysRemaining} days left until ${prog.examDate}'
                  : 'No exam date set yet in onboarding.'),
            ],
          ),
        ),
        const SizedBox(height: 12),
        Container(
          width: double.infinity,
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(
            color: theme.colorScheme.surfaceContainerHighest,
            borderRadius: BorderRadius.circular(12),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Habit & Effort (Separate from Band Score)',
                  style: theme.textTheme.titleMedium),
              Text('Effort XP: ${prog.xpTotal} • Streak: ${prog.streakDays} day(s)'),
              Text(prog.effortNote, style: theme.textTheme.bodySmall),
            ],
          ),
        ),
        const SizedBox(height: 12),
        Text('Skill Estimates (${prog.fullMocksCount} Full Mocks Completed)',
            style: theme.textTheme.titleMedium),
        Text(prog.separationNotice, style: theme.textTheme.bodySmall),
        const SizedBox(height: 8),
        for (final entry in prog.bySkill.entries)
          Text(
            '• ${entry.key.toUpperCase()}: '
            '${entry.value['latest_band'] != null ? '${entry.value['latest_band']} (${entry.value['attempts']} attempts)' : 'Not tested yet'}'
            '${entry.value['is_approximate'] == true ? ' [Approximate / Excludes Phoneme Pronunciation]' : ''}',
          ),
        const SizedBox(height: 12),
        if (prog.byQuestionType.isNotEmpty) ...[
          Text('Accuracy by Question Type', style: theme.textTheme.titleMedium),
          for (final qt in prog.byQuestionType)
            Text('• ${qt['question_type']}: ${qt['correct']}/${qt['total']} (${qt['accuracy_pct']}%)'),
          const SizedBox(height: 12),
        ],
        if (prog.answerComparisons.isNotEmpty) ...[
          Text('Old vs. New Answers', style: theme.textTheme.titleMedium),
          for (final cmp in prog.answerComparisons)
            Text('• ${cmp['key']}: Band ${cmp['old_band']} → Band ${cmp['new_band']}'),
        ],
      ],
    );
  }
}
