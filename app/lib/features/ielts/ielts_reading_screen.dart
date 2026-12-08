/// Calm IELTS Reading Workspace (Academic & General, 40 Qs, 60-min Timer, Highlighting & Proving Sentences).
library;

import 'dart:async';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme/speakaboo_theme.dart';
import '../../data/models/ielts_reading_models.dart';
import '../../core/state/auth_provider.dart';
import '../../core/api/api_service.dart';
import '../../ui/friendly_error.dart';

class IeltsReadingScreen extends StatefulWidget {
  const IeltsReadingScreen({super.key});

  @override
  State<IeltsReadingScreen> createState() => _IeltsReadingScreenState();
}

class _IeltsReadingScreenState extends State<IeltsReadingScreen> {
  List<ReadingSummary> _tests = const [];
  ReadingTestPaper? _paper;
  int _activePassageIndex = 0;
  final Map<String, String> _answers = {};
  final List<Map<String, String>> _localHighlights = [];
  Timer? _timer;
  int _secondsRemaining = 3600;
  bool _timerRunning = false;
  bool _loading = true;
  String? _error;
  ReadingGradeReport? _report;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _loadCatalog());
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  Future<void> _loadCatalog() async {
    try {
      final api = context.read<ApiService>();
      final auth = context.read<AuthProvider>();
      final list = await api.getReadingTests(examType: auth.profile?.examType);
      ReadingTestPaper? first;
      if (list.isNotEmpty) {
        first = await api.getReadingTest(list.first.id);
      }
      if (!mounted) return;
      setState(() {
        _tests = list;
        _paper = first;
        _secondsRemaining = (first?.durationMinutes ?? 60) * 60;
        _loading = false;
        _error = null;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = 'Could not load reading papers. ${friendlyMessage(e, context: 'ielts_reading_screen')}';
        _loading = false;
      });
    }
  }

  void _toggleTimer() {
    if (_timerRunning) {
      _timer?.cancel();
      setState(() => _timerRunning = false);
      return;
    }
    setState(() => _timerRunning = true);
    _timer = Timer.periodic(const Duration(seconds: 1), (t) {
      if (!mounted) {
        t.cancel();
        return;
      }
      if (_secondsRemaining <= 1) {
        t.cancel();
        setState(() {
          _secondsRemaining = 0;
          _timerRunning = false;
        });
      } else {
        setState(() => _secondsRemaining--);
      }
    });
  }

  Future<void> _addHighlightOrNote(ReadingPassage passage, String paragraph) async {
    final noteCtrl = TextEditingController();
    final quote = paragraph.length > 90 ? paragraph.substring(0, 90) : paragraph;
    await showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Save Highlight & Note'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('"$quote..."', style: const TextStyle(fontSize: 12, fontStyle: FontStyle.italic)),
            const SizedBox(height: 8),
            TextField(
              controller: noteCtrl,
              decoration: const InputDecoration(
                border: OutlineInputBorder(),
                hintText: 'Add brief margin note...',
                isDense: true,
              ),
            ),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.of(ctx).pop(), child: const Text('Cancel')),
          FilledButton(
            onPressed: () async {
              final note = noteCtrl.text.trim();
              setState(() {
                _localHighlights.add({'passage_id': passage.id, 'quote': quote, 'note': note});
              });
              Navigator.of(ctx).pop();
              final auth = context.read<AuthProvider>();
              final api = context.read<ApiService>();
              if (auth.userId.isNotEmpty && _paper != null) {
                await api
                    .saveReadingAnnotation(
                      userId: auth.userId,
                      testId: _paper!.id,
                      passageId: passage.id,
                      quoteText: quote,
                      noteText: note,
                    )
                    .catchError((_) => <String, dynamic>{});
              }
            },
            child: const Text('Save Note'),
          ),
        ],
      ),
    );
    noteCtrl.dispose();
  }

  Future<void> _gradePaper() async {
    if (_paper == null) return;
    final api = context.read<ApiService>();
    final auth = context.read<AuthProvider>();
    final res = await api.gradeReadingTest(
      userId: auth.userId.isEmpty ? null : auth.userId,
      testId: _paper!.id,
      answers: _answers,
    );
    if (mounted) setState(() => _report = res);
  }

  String _formatClock(int sec) {
    final m = (sec ~/ 60).toString().padLeft(2, '0');
    final s = (sec % 60).toString().padLeft(2, '0');
    return '$m:$s';
  }

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    return Scaffold(
      appBar: AppBar(
        title: const Text('IELTS Reading (40 Qs • 60m)'),
        actions: [
          TextButton.icon(
            onPressed: _toggleTimer,
            icon: Icon(_timerRunning ? Icons.pause : Icons.timer_outlined),
            label: Text(_formatClock(_secondsRemaining)),
          ),
        ],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? Center(child: Text(_error!, style: TextStyle(color: c.error)))
              : _paper == null
                  ? const Center(child: Text('No reading papers available.'))
                  : SingleChildScrollView(
                      padding: const EdgeInsets.all(SpeakabooTheme.spacingMd),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          if (_tests.length > 1)
                            DropdownButton<String>(
                              isExpanded: true,
                              value: _paper!.id,
                              items: _tests
                                  .map((t) => DropdownMenuItem(value: t.id, child: Text(t.title)))
                                  .toList(),
                              onChanged: (id) async {
                                if (id == null) return;
                                final p = await context.read<ApiService>().getReadingTest(id);
                                if (mounted) {
                                  setState(() {
                                    _paper = p;
                                    _activePassageIndex = 0;
                                    _report = null;
                                  });
                                }
                              },
                            ),
                          Wrap(
                            spacing: 8,
                            children: List.generate(_paper!.passages.length, (idx) {
                              final p = _paper!.passages[idx];
                              return ChoiceChip(
                                label: Text('Section ${p.passageNumber}'),
                                selected: idx == _activePassageIndex,
                                onSelected: (_) => setState(() => _activePassageIndex = idx),
                              );
                            }),
                          ),
                          const SizedBox(height: 10),
                          Builder(builder: (ctx) {
                            final passage = _paper!.passages[_activePassageIndex];
                            return Column(
                              crossAxisAlignment: CrossAxisAlignment.stretch,
                              children: [
                                Text(passage.title, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                                const SizedBox(height: 6),
                                ...passage.paragraphs.map((para) => Card(
                                      color: c.surfaceWarm,
                                      child: InkWell(
                                        onTap: () => _addHighlightOrNote(passage, para),
                                        child: Padding(
                                          padding: const EdgeInsets.all(10),
                                          child: Text(para, style: const TextStyle(height: 1.5)),
                                        ),
                                      ),
                                    )),
                                if (_localHighlights.isNotEmpty) ...[
                                  const SizedBox(height: 6),
                                  Text(
                                    'Saved Highlights/Notes (${_localHighlights.length})',
                                    style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 12),
                                  ),
                                ],
                                const SizedBox(height: 12),
                                ...passage.questions.map((q) => Padding(
                                      padding: const EdgeInsets.only(bottom: 10),
                                      child: Column(
                                        crossAxisAlignment: CrossAxisAlignment.start,
                                        children: [
                                          Text('${q.number}. [${q.type}] ${q.prompt}',
                                              style: const TextStyle(fontWeight: FontWeight.w600)),
                                          if (q.options.isNotEmpty)
                                            Wrap(
                                              spacing: 6,
                                              children: q.options
                                                  .map((opt) => ChoiceChip(
                                                        label: Text(opt, style: const TextStyle(fontSize: 12)),
                                                        selected: _answers[q.id] == opt,
                                                        onSelected: (_) => setState(() => _answers[q.id] = opt),
                                                      ))
                                                  .toList(),
                                            )
                                          else
                                            TextField(
                                              decoration: const InputDecoration(hintText: 'Your answer', isDense: true),
                                              onChanged: (v) => _answers[q.id] = v,
                                            ),
                                        ],
                                      ),
                                    )),
                              ],
                            );
                          }),
                          const SizedBox(height: 12),
                          FilledButton(
                            onPressed: _gradePaper,
                            child: const Text('Grade Reading Answers'),
                          ),
                          if (_report != null) ...[
                            const SizedBox(height: 12),
                            Card(
                              child: Padding(
                                padding: const EdgeInsets.all(14),
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      'Score: ${_report!.correctCount}/${_report!.totalQuestions} • Approx. Band ${_report!.approximateBand}',
                                      style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 17),
                                    ),
                                    Text(_report!.disclaimer, style: const TextStyle(fontSize: 12)),
                                    const Divider(),
                                    const Text('Proving Sentences:', style: TextStyle(fontWeight: FontWeight.bold)),
                                    ..._report!.questionResults.take(4).map((r) => Text(
                                          'Q${r['number']} (${r['expected_answer']}): "${r['proving_sentence']}"',
                                          style: const TextStyle(fontSize: 12),
                                        )),
                                  ],
                                ),
                              ),
                            ),
                          ],
                        ],
                      ),
                    ),
    );
  }
}
