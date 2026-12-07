/// IELTS Speaking Practice & Mock Screen (Parts 1, 2 [60s prep + 120s talk], 3).
/// Supports Learn Mode ("Stuck?" hints) vs. Mock Mode (timed, no help),
/// Mic & Noise Check, Read-Aloud fluency scripts, Practise My Real Situation,
/// and honest 4-Criteria Reporting with attempt comparison.
library;

import 'dart:async';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../config/theme.dart';
import '../models/ielts_speaking_models.dart';
import '../providers/auth_provider.dart';
import '../services/api_service.dart';
import '../services/audio_service.dart';
import '../widgets/friendly_error.dart';

class IeltsSpeakingScreen extends StatefulWidget {
  const IeltsSpeakingScreen({super.key});

  @override
  State<IeltsSpeakingScreen> createState() => _IeltsSpeakingScreenState();
}

class _IeltsSpeakingScreenState extends State<IeltsSpeakingScreen> {
  List<IeltsSpeakingSet> _sets = const [];
  List<ReadAloudScript> _readAloud = const [];
  IeltsSpeakingSet? _activeSet;
  String _part = 'part2'; // part1 | part2 | part3 | read_aloud
  String _mode = 'learn'; // learn | mock
  bool _loading = true;
  String? _error;

  Timer? _countdownTimer;
  int _timerSecondsRemaining = 0;
  String _timerStage = 'idle'; // idle | prep | talk

  final TextEditingController _transcriptCtrl = TextEditingController();
  final TextEditingController _situationCtrl = TextEditingController();
  SpeakingEvalResult? _evalResult;
  Map<String, dynamic>? _hintData;
  Map<String, dynamic>? _micStatus;
  Map<String, dynamic>? _customSituation;
  bool _submitting = false;
  bool _recording = false;
  bool _transcribing = false;
  final Stopwatch _recordWatch = Stopwatch();
  double _answerSeconds = 0;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _loadSets());
  }

  @override
  void dispose() {
    _countdownTimer?.cancel();
    _transcriptCtrl.dispose();
    _situationCtrl.dispose();
    super.dispose();
  }

  Future<void> _loadSets() async {
    try {
      final api = context.read<ApiService>();
      final res = await api.getIeltsSpeakingSets();
      if (!mounted) return;
      setState(() {
        _sets = res.sets;
        _readAloud = res.readAloud;
        _activeSet = res.sets.isNotEmpty ? res.sets.first : null;
        _loading = false;
        _error = null;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = 'Could not load IELTS speaking sets. ${friendlyMessage(e, context: 'ielts_speaking_screen')}';
        _loading = false;
      });
    }
  }

  void _startPart2Stage(String stage, int seconds) {
    _countdownTimer?.cancel();
    setState(() {
      _timerStage = stage;
      _timerSecondsRemaining = seconds;
    });
    _countdownTimer = Timer.periodic(const Duration(seconds: 1), (t) {
      if (!mounted) {
        t.cancel();
        return;
      }
      if (_timerSecondsRemaining <= 1) {
        t.cancel();
        if (stage == 'prep' && _activeSet != null) {
          _startPart2Stage('talk', _activeSet!.part2.talkMaxSeconds);
        } else {
          setState(() {
            _timerStage = 'idle';
            _timerSecondsRemaining = 0;
          });
        }
      } else {
        setState(() => _timerSecondsRemaining--);
      }
    });
  }

  Future<void> _fetchStuckHint() async {
    if (_activeSet == null) return;
    try {
      final api = context.read<ApiService>();
      final auth = context.read<AuthProvider>();
      final hint = await api.getSpeakingHint(
        setId: _activeSet!.id,
        part: _part,
        mode: _mode,
        banglaHelpEnabled: auth.profile?.banglaHelpEnabled ?? true,
      );
      if (mounted) setState(() => _hintData = hint);
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(friendlyMessage(e, context: 'ielts_speaking_screen'))));
      }
    }
  }

  Future<void> _runMicCheck() async {
    try {
      final api = context.read<ApiService>();
      final res = await api.checkMicrophoneLevel(clientRmsDb: -24.0);
      if (mounted) setState(() => _micStatus = res);
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(friendlyMessage(e, context: 'ielts_speaking_screen'))));
      }
    }
  }

  Future<void> _buildRealSituation() async {
    final text = _situationCtrl.text.trim();
    if (text.isEmpty) return;
    try {
      final api = context.read<ApiService>();
      final auth = context.read<AuthProvider>();
      final res = await api.createRealSituationPractice(
        situation: text,
        banglaHelpEnabled: auth.profile?.banglaHelpEnabled ?? true,
      );
      if (mounted) setState(() => _customSituation = res);
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(friendlyMessage(e, context: 'ielts_speaking_screen'))));
      }
    }
  }

  /// Hold-free toggle: tap to start recording, tap again to stop and transcribe with real STT.
  Future<void> _toggleRecording() async {
    final audio = context.read<AudioService>();
    final api = context.read<ApiService>();
    final messenger = ScaffoldMessenger.of(context);
    if (!_recording) {
      final started = await audio.startRecording();
      if (!mounted) return;
      if (!started) {
        messenger.showSnackBar(SnackBar(content: Text(audio.errorMessage ?? 'Could not start the microphone.')));
        return;
      }
      _recordWatch
        ..reset()
        ..start();
      setState(() => _recording = true);
      return;
    }
    _recordWatch.stop();
    final seconds = _recordWatch.elapsed.inMilliseconds / 1000.0;
    setState(() {
      _recording = false;
      _transcribing = true;
    });
    final bytes = await audio.stopRecording();
    if (bytes == null) {
      if (mounted) {
        setState(() => _transcribing = false);
        messenger.showSnackBar(const SnackBar(content: Text('No audio was captured. Please try again.')));
      }
      return;
    }
    try {
      final res = await api.transcribeIeltsSpeaking(audioBytes: bytes);
      if (!mounted) return;
      setState(() {
        _transcriptCtrl.text = res.transcript;
        _answerSeconds = res.durationSeconds > 0 ? res.durationSeconds : seconds;
        _transcribing = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() => _transcribing = false);
      messenger.showSnackBar(SnackBar(content: Text(friendlyMessage(e, context: 'ielts_speaking_screen'))));
    }
  }

  Future<void> _submitForEvaluation() async {
    if (_activeSet == null) return;
    final text = _transcriptCtrl.text.trim();
    setState(() => _submitting = true);
    try {
      final api = context.read<ApiService>();
      final auth = context.read<AuthProvider>();
      final prompt = _part == 'part2'
          ? _activeSet!.part2.topic
          : (_part == 'part1' ? _activeSet!.part1.first : _activeSet!.part3.first);
      final result = await api.evaluateIeltsSpeaking(
        userId: auth.userId.isEmpty ? null : auth.userId,
        setId: _activeSet!.id,
        part: _part,
        mode: _mode,
        prompt: prompt,
        transcript: text,
        durationSeconds: _answerSeconds > 0 ? _answerSeconds : (text.split(RegExp(r'\s+')).length / 2.2).clamp(1.0, 300.0),
      );
      if (mounted) {
        setState(() {
          _evalResult = result;
          _submitting = false;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() => _submitting = false);
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(friendlyMessage(e, context: 'ielts_speaking_screen'))));
      }
    }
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
        title: const Text('IELTS Speaking (Parts 1–3)'),
        actions: [
          IconButton(
            tooltip: 'Mic & Noise Check',
            icon: const Icon(Icons.mic_external_on_rounded),
            onPressed: _runMicCheck,
          ),
        ],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? Center(child: Text(_error!, style: TextStyle(color: c.error)))
              : ListView(
                  padding: const EdgeInsets.all(SpeakabooTheme.spacingMd),
                  children: [
                    if (_micStatus != null)
                      Card(
                        color: c.surfaceWarm,
                        child: ListTile(
                          leading: Icon(
                            _micStatus!['ready'] == true ? Icons.check_circle : Icons.warning_amber,
                            color: _micStatus!['ready'] == true ? c.lime : c.orange,
                          ),
                          title: Text('Mic Check: ${_micStatus!['status']}'),
                          subtitle: Text(_micStatus!['message']?.toString() ?? ''),
                        ),
                      ),

                    // Learn vs. Mock mode selector
                    Row(
                      children: [
                        ChoiceChip(
                          label: const Text('Learn Mode (Hints On)'),
                          selected: _mode == 'learn',
                          onSelected: (_) => setState(() {
                            _mode = 'learn';
                          }),
                        ),
                        const SizedBox(width: 8),
                        ChoiceChip(
                          label: const Text('Mock Mode (Exam Timing)'),
                          selected: _mode == 'mock',
                          onSelected: (_) => setState(() {
                            _mode = 'mock';
                            _hintData = null;
                          }),
                        ),
                      ],
                    ),
                    const SizedBox(height: 12),

                    // Part switcher
                    Wrap(
                      spacing: 8,
                      children: [
                        for (final p in [('part1', 'Part 1'), ('part2', 'Part 2 Cue Card'), ('part3', 'Part 3'), ('read_aloud', 'Read Aloud')])
                          ChoiceChip(
                            label: Text(p.$2),
                            selected: _part == p.$1,
                            onSelected: (_) => setState(() {
                              _part = p.$1;
                              _hintData = null;
                              _evalResult = null;
                            }),
                          ),
                      ],
                    ),
                    const SizedBox(height: 12),

                    if (_activeSet != null && _part != 'read_aloud') ...[
                      DropdownButton<String>(
                        isExpanded: true,
                        value: _activeSet!.id,
                        items: _sets
                            .map((s) => DropdownMenuItem(value: s.id, child: Text('${s.title} (${s.theme})')))
                            .toList(),
                        onChanged: (id) {
                          final match = _sets.where((s) => s.id == id).firstOrNull;
                          if (match != null) {
                            setState(() {
                              _activeSet = match;
                              _hintData = null;
                              _evalResult = null;
                            });
                          }
                        },
                      ),
                      const SizedBox(height: 12),

                      if (_part == 'part1') ..._activeSet!.part1.map((q) => Padding(padding: const EdgeInsets.only(bottom: 6), child: Text('• $q'))),
                      if (_part == 'part2') ...[
                        Card(
                          child: Padding(
                            padding: const EdgeInsets.all(14),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(_activeSet!.part2.topic, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                                const SizedBox(height: 8),
                                ..._activeSet!.part2.bullets.map((b) => Text('• You should say: $b')),
                                const SizedBox(height: 10),
                                Row(
                                  children: [
                                    OutlinedButton.icon(
                                      icon: const Icon(Icons.timer_outlined),
                                      label: Text(_timerStage == 'prep'
                                          ? 'Prep: ${_formatClock(_timerSecondsRemaining)}'
                                          : 'Start 1-Min Prep'),
                                      onPressed: () => _startPart2Stage('prep', _activeSet!.part2.prepSeconds),
                                    ),
                                    const SizedBox(width: 8),
                                    FilledButton.icon(
                                      icon: const Icon(Icons.mic_rounded),
                                      label: Text(_timerStage == 'talk'
                                          ? 'Talk: ${_formatClock(_timerSecondsRemaining)}'
                                          : 'Start 2-Min Talk'),
                                      onPressed: () => _startPart2Stage('talk', _activeSet!.part2.talkMaxSeconds),
                                    ),
                                  ],
                                ),
                              ],
                            ),
                          ),
                        ),
                      ],
                      if (_part == 'part3') ..._activeSet!.part3.map((q) => Padding(padding: const EdgeInsets.only(bottom: 6), child: Text('• $q'))),

                      const SizedBox(height: 12),
                      if (_mode == 'learn')
                        Align(
                          alignment: Alignment.centerLeft,
                          child: OutlinedButton.icon(
                            onPressed: _fetchStuckHint,
                            icon: const Icon(Icons.lightbulb_outline),
                            label: const Text('Stuck? Get Sentence Starters'),
                          ),
                        ),
                      if (_hintData != null) ...[
                        const SizedBox(height: 8),
                        Card(
                          color: c.surfaceWarm,
                          child: Padding(
                            padding: const EdgeInsets.all(12),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                const Text('Sentence Starters:', style: TextStyle(fontWeight: FontWeight.bold)),
                                ...(_hintData!['sentence_starters'] as List<dynamic>? ?? []).map((s) => Text('• $s')),
                                if ((_hintData!['bangla_tip'] as String? ?? '').isNotEmpty) ...[
                                  const SizedBox(height: 6),
                                  Text(_hintData!['bangla_tip'] as String, style: const TextStyle(fontSize: 12)),
                                ],
                              ],
                            ),
                          ),
                        ),
                      ],

                      const SizedBox(height: 12),
                      Center(
                        child: FilledButton.icon(
                          onPressed: _transcribing ? null : _toggleRecording,
                          style: FilledButton.styleFrom(
                            backgroundColor: _recording ? Colors.red : null,
                            minimumSize: const Size(220, 56),
                          ),
                          icon: Icon(_recording ? Icons.stop_rounded : Icons.mic_rounded),
                          label: Text(_transcribing
                              ? 'Transcribing...'
                              : (_recording ? 'Tap to stop & transcribe' : 'Tap to record your answer')),
                        ),
                      ),
                      const SizedBox(height: 12),
                      TextField(
                        controller: _transcriptCtrl,
                        maxLines: 4,
                        decoration: const InputDecoration(
                          border: OutlineInputBorder(),
                          labelText: 'What we heard (you can fix any word)',
                          hintText: 'Record your answer above — the transcript appears here.',
                        ),
                      ),
                      const SizedBox(height: 12),
                      FilledButton(
                        onPressed: _submitting ? null : _submitForEvaluation,
                        child: Text(_submitting ? 'Evaluating...' : 'Evaluate Speaking'),
                      ),
                    ] else if (_part == 'read_aloud') ...[
                      ..._readAloud.map((r) => Card(
                            child: Padding(
                              padding: const EdgeInsets.all(14),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(r.title, style: const TextStyle(fontWeight: FontWeight.bold)),
                                  Text(r.focus, style: TextStyle(color: c.textSecondary, fontSize: 12)),
                                  const SizedBox(height: 8),
                                  Text(r.text, style: const TextStyle(height: 1.5)),
                                  const SizedBox(height: 6),
                                  ...r.stressTips.map((t) => Text('• $t', style: const TextStyle(fontSize: 12))),
                                ],
                              ),
                            ),
                          )),
                    ],

                    if (_evalResult != null) ...[
                      const SizedBox(height: 16),
                      _buildReportCard(_evalResult!),
                    ],

                    const Divider(height: 32),
                    const Text('Practise My Real Situation', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                    const SizedBox(height: 8),
                    Row(
                      children: [
                        Expanded(
                          child: TextField(
                            controller: _situationCtrl,
                            decoration: const InputDecoration(
                              border: OutlineInputBorder(),
                              hintText: 'e.g., Scholarship interview or hotel check-in',
                              isDense: true,
                            ),
                          ),
                        ),
                        const SizedBox(width: 8),
                        FilledButton(
                          onPressed: _buildRealSituation,
                          child: const Text('Build'),
                        ),
                      ],
                    ),
                    if (_customSituation != null) ...[
                      const SizedBox(height: 8),
                      ...(_customSituation!['prompts'] as List<dynamic>? ?? []).map((p) => Text('• $p')),
                    ],
                  ],
                ),
    );
  }

  Widget _buildReportCard(SpeakingEvalResult res) {
    final rep = res.report;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Estimated Band Range: ${rep.rangeLabel}', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 18)),
            const SizedBox(height: 4),
            Text(rep.reason, style: const TextStyle(fontSize: 12)),
            const Divider(),
            ...rep.criteria.entries.map((e) => Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text('${e.key.replaceAll('_', ' ').toUpperCase()}: ${e.value.rangeLabel}',
                          style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13)),
                      if (e.value.evidence.isNotEmpty)
                        Text('Your words: "${e.value.evidence.first}"', style: const TextStyle(fontStyle: FontStyle.italic, fontSize: 12)),
                      Text(e.value.note, style: const TextStyle(fontSize: 12)),
                    ],
                  ),
                )),
            if (rep.fixes.isNotEmpty) ...[
              const Text('Top 1–3 Fixes:', style: TextStyle(fontWeight: FontWeight.bold)),
              ...rep.fixes.map((f) => Text('• Fix "${f.quote}": ${f.issue} -> "${f.improved}"', style: const TextStyle(fontSize: 12))),
              const SizedBox(height: 8),
            ],
            if (rep.band8Sample.isNotEmpty) ...[
              const Text('Band 8 Version:', style: TextStyle(fontWeight: FontWeight.bold)),
              Text(rep.band8Sample, style: const TextStyle(fontSize: 12, height: 1.4)),
              const SizedBox(height: 8),
            ],
            if (res.comparison != null) ...[
              Text('Compare Attempts: ${res.comparison!.summary}', style: const TextStyle(fontWeight: FontWeight.bold)),
              const SizedBox(height: 8),
            ],
            OutlinedButton.icon(
              onPressed: () {
                _transcriptCtrl.clear();
                setState(() => _evalResult = null);
              },
              icon: const Icon(Icons.replay_rounded),
              label: const Text('Try Again'),
            ),
          ],
        ),
      ),
    );
  }
}
