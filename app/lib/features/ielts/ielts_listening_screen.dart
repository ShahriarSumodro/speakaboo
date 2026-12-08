/// Calm IELTS Listening Screen (4 Parts, 40 Questions, Mock Plays-Once, Multi-Voice Audio, Transcripts & Explanations).
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme/speakaboo_theme.dart';
import '../../data/models/ielts_listening_models.dart';
import '../../core/state/auth_provider.dart';
import '../../core/api/api_service.dart';
import '../../core/services/audio_service.dart';
import '../../ui/friendly_error.dart';

class IeltsListeningScreen extends StatefulWidget {
  const IeltsListeningScreen({super.key});

  @override
  State<IeltsListeningScreen> createState() => _IeltsListeningScreenState();
}

class _IeltsListeningScreenState extends State<IeltsListeningScreen> {
  List<ListeningSummary> _tests = const [];
  ListeningTestPaper? _paper;
  String _mode = 'learn'; // learn | mock
  int _activePartIndex = 0;
  final Map<String, String> _answers = {};
  final Map<int, int> _playCounts = {};
  bool _loading = true;
  String? _error;
  ListeningGradeReport? _report;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _loadCatalog());
  }

  Future<void> _loadCatalog() async {
    try {
      final api = context.read<ApiService>();
      final list = await api.getListeningTests();
      ListeningTestPaper? firstPaper;
      if (list.isNotEmpty) {
        firstPaper = await api.getListeningTest(list.first.id, mode: _mode);
      }
      if (!mounted) return;
      setState(() {
        _tests = list;
        _paper = firstPaper;
        _loading = false;
        _error = null;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = 'Could not load listening tests. ${friendlyMessage(e, context: 'ielts_listening_screen')}';
        _loading = false;
      });
    }
  }

  Future<void> _switchMode(String newMode) async {
    if (_paper == null) return;
    setState(() {
      _mode = newMode;
      _report = null;
      _playCounts.clear();
    });
    final api = context.read<ApiService>();
    final updated = await api.getListeningTest(_paper!.id, mode: newMode);
    if (mounted) setState(() => _paper = updated);
  }

  Future<void> _playActivePartAudio() async {
    if (_paper == null) return;
    final part = _paper!.parts[_activePartIndex];
    final used = _playCounts[part.partNumber] ?? 0;
    if (_mode == 'mock' && used >= 1) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Audio plays once only in Mock mode.')),
      );
      return;
    }
    try {
      final api = context.read<ApiService>();
      final auth = context.read<AuthProvider>();
      final audio = context.read<AudioService>();
      final wav = await api.getListeningPartAudio(
        userId: auth.userId.isEmpty ? null : auth.userId,
        testId: _paper!.id,
        partNumber: part.partNumber,
        mode: _mode,
      );
      if (mounted) {
        setState(() => _playCounts[part.partNumber] = used + 1);
      }
      await audio.playAudio(wav, timeout: const Duration(minutes: 8));
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(friendlyMessage(e, context: 'ielts_listening_screen'))));
      }
    }
  }

  Future<void> _submitAnswers() async {
    if (_paper == null) return;
    final api = context.read<ApiService>();
    final auth = context.read<AuthProvider>();
    final res = await api.gradeListeningTest(
      userId: auth.userId.isEmpty ? null : auth.userId,
      testId: _paper!.id,
      mode: _mode,
      answers: _answers,
    );
    if (mounted) setState(() => _report = res);
  }

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    return Scaffold(
      appBar: AppBar(title: const Text('IELTS Listening (4 Parts • 40 Qs)')),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? Center(child: Text(_error!, style: TextStyle(color: c.error)))
              : _paper == null
                  ? const Center(child: Text('No listening tests found.'))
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
                                final p = await context.read<ApiService>().getListeningTest(id, mode: _mode);
                                if (mounted) {
                                  setState(() {
                                    _paper = p;
                                    _activePartIndex = 0;
                                    _report = null;
                                    _playCounts.clear();
                                  });
                                }
                              },
                            ),
                          Row(
                            children: [
                              ChoiceChip(
                                label: const Text('Learn Mode'),
                                selected: _mode == 'learn',
                                onSelected: (_) => _switchMode('learn'),
                              ),
                              const SizedBox(width: 8),
                              ChoiceChip(
                                label: const Text('Mock Mode (Plays Once)'),
                                selected: _mode == 'mock',
                                onSelected: (_) => _switchMode('mock'),
                              ),
                            ],
                          ),
                          const SizedBox(height: 10),
                          Wrap(
                            spacing: 6,
                            children: List.generate(_paper!.parts.length, (idx) {
                              final p = _paper!.parts[idx];
                              return ChoiceChip(
                                label: Text('Part ${p.partNumber}'),
                                selected: idx == _activePartIndex,
                                onSelected: (_) => setState(() => _activePartIndex = idx),
                              );
                            }),
                          ),
                          const SizedBox(height: 10),
                          Builder(builder: (ctx) {
                            final part = _paper!.parts[_activePartIndex];
                            final plays = _playCounts[part.partNumber] ?? 0;
                            final locked = _mode == 'mock' && plays >= 1;
                            return Column(
                              crossAxisAlignment: CrossAxisAlignment.stretch,
                              children: [
                                Text(part.title, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                                Text(part.context, style: TextStyle(color: c.textSecondary, fontSize: 12)),
                                const SizedBox(height: 8),
                                ElevatedButton.icon(
                                  onPressed: locked ? null : _playActivePartAudio,
                                  icon: Icon(locked ? Icons.lock_outline : Icons.volume_up_rounded),
                                  label: Text(locked
                                      ? 'Mock Audio Played (1/1 Limit)'
                                      : 'Play Part ${part.partNumber} Audio'),
                                ),
                                const SizedBox(height: 10),
                                ...part.questions.map((q) => Padding(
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
                                              decoration: const InputDecoration(
                                                hintText: 'Type your answer',
                                                isDense: true,
                                              ),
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
                            onPressed: _submitAnswers,
                            child: const Text('Submit & View Transcripts'),
                          ),
                          if (_report != null) ...[
                            const SizedBox(height: 14),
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
                                    const Text('Post-Test Explanations:', style: TextStyle(fontWeight: FontWeight.bold)),
                                    ..._report!.questionResults.take(5).map((r) => Text(
                                          'Q${r['number']}: Expected "${r['expected_answer']}" — ${r['explanation']}',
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
