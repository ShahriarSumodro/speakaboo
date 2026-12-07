/// First-run onboarding: goal, exam date, then a real spoken answer with an instant band estimate.
///
/// Three short steps (under two minutes):
///   1. Which IELTS and what target band?
///   2. When is your exam, and how many minutes a day?
///   3. Say one Part 1 answer: real microphone + speech-to-text + AI marking, with one concrete upgrade.
/// The speaking step can be skipped. The estimate is honest: a range, not an official score.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/ielts_speaking_models.dart';
import '../providers/auth_provider.dart';
import '../services/api_service.dart';
import '../services/audio_service.dart';
import '../theme/speakaboo_theme.dart';
import '../widgets/friendly_error.dart';
import '../widgets/sticker/sticker.dart';

class OnboardingScreen extends StatefulWidget {
  final VoidCallback onFinish;

  const OnboardingScreen({super.key, required this.onFinish});

  @override
  State<OnboardingScreen> createState() => _OnboardingScreenState();
}

class _OnboardingScreenState extends State<OnboardingScreen> {
  static const _bands = [6.0, 6.5, 7.0, 7.5, 8.0];
  static const _minutes = [10, 15, 20, 30];

  int _step = 0;
  String _examType = 'ielts_academic';
  double _targetBand = 7.0;
  DateTime? _examDate;
  int _dailyMinutes = 15;
  bool _banglaHelp = true;

  // speaking step
  IeltsSpeakingSet? _set;
  String _question = '';
  String? _loadError;
  bool _recording = false;
  bool _working = false; // transcribing or marking
  String _status = '';
  SpeakingEvalResult? _result;
  final Stopwatch _clock = Stopwatch();

  String _dateText(DateTime d) =>
      '${d.year.toString().padLeft(4, '0')}-${d.month.toString().padLeft(2, '0')}-${d.day.toString().padLeft(2, '0')}';

  Future<void> _saveProfile({required bool completed}) async {
    final ok = await context.read<AuthProvider>().updateProfile({
      'exam_type': _examType,
      'goal': _examType == 'ielts_general' ? 'IELTS General' : 'IELTS Academic',
      'target_band': _targetBand,
      'exam_date': _examDate == null ? '' : _dateText(_examDate!),
      'daily_goal_minutes': _dailyMinutes,
      'bangla_help_enabled': _banglaHelp,
      'age_band': 'adult',
      'onboarding_completed': completed,
    });
    if (!ok) debugPrint('[onboarding] profile was not saved');
  }

  Future<void> _pickDate() async {
    final now = DateTime.now();
    final picked = await showDatePicker(
      context: context,
      initialDate: _examDate ?? now.add(const Duration(days: 60)),
      firstDate: now,
      lastDate: now.add(const Duration(days: 730)),
      helpText: 'Your IELTS exam date',
    );
    if (picked != null && mounted) setState(() => _examDate = picked);
  }

  Future<void> _goToSpeaking() async {
    setState(() => _step = 2);
    await _saveProfile(completed: false);
    if (!mounted) return;
    try {
      final data = await context.read<ApiService>().getIeltsSpeakingSets();
      if (!mounted) return;
      if (data.sets.isEmpty || data.sets.first.part1.isEmpty) {
        throw StateError('No speaking questions are installed.');
      }
      setState(() {
        _set = data.sets.first;
        _question = data.sets.first.part1.first;
        _loadError = null;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() => _loadError = friendlyMessage(e, context: 'onboarding'));
    }
  }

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
      _clock
        ..reset()
        ..start();
      setState(() => _recording = true);
      return;
    }
    _clock.stop();
    final seconds = _clock.elapsed.inMilliseconds / 1000.0;
    setState(() {
      _recording = false;
      _working = true;
      _status = 'Listening to your answer…';
    });
    try {
      final bytes = await audio.stopRecording();
      if (bytes == null) throw StateError('No audio was captured.');
      final heard = await api.transcribeIeltsSpeaking(audioBytes: bytes);
      if (!mounted) return;
      setState(() => _status = 'Marking against IELTS descriptors…');
      final result = await api.evaluateIeltsSpeaking(
        setId: _set!.id,
        part: 'part1',
        mode: 'learn',
        prompt: _question,
        transcript: heard.transcript,
        durationSeconds: heard.durationSeconds > 0 ? heard.durationSeconds : seconds,
      );
      if (!mounted) return;
      setState(() {
        _result = result;
        _working = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() => _working = false);
      messenger.showSnackBar(SnackBar(content: Text(friendlyMessage(e, context: 'onboarding'))));
    }
  }

  Future<void> _finish() async {
    await _saveProfile(completed: true);
    if (mounted) widget.onFinish();
  }

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    return Scaffold(
      body: DotBackground(
        child: SafeArea(
          child: ListView(
            padding: const EdgeInsets.all(SpeakabooTheme.screenPadding),
            children: [
              Row(
                children: [
                  for (var i = 0; i < 3; i++)
                    Expanded(
                      child: Container(
                        height: 6,
                        margin: const EdgeInsets.only(right: 6),
                        decoration: BoxDecoration(
                          color: i <= _step ? c.orange : c.surface,
                          borderRadius: BorderRadius.circular(3),
                        ),
                      ),
                    ),
                ],
              ),
              const SizedBox(height: 24),
              if (_step == 0) _goalStep(c),
              if (_step == 1) _dateStep(c),
              if (_step == 2) _speakStep(c),
            ],
          ),
        ),
      ),
    );
  }

  Widget _goalStep(SpeakabooColors c) => Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text("Let's plan your IELTS", style: TextStyle(fontSize: 28, fontWeight: FontWeight.w900)),
          const SizedBox(height: 8),
          Text('Two quick questions, then you will try a real speaking answer.',
              style: TextStyle(color: c.textSecondary)),
          const SizedBox(height: 24),
          const Text('Which IELTS?', style: TextStyle(fontWeight: FontWeight.w800)),
          const SizedBox(height: 8),
          Wrap(spacing: 8, children: [
            ChoiceChip(
              label: const Text('Academic'),
              selected: _examType == 'ielts_academic',
              onSelected: (_) => setState(() => _examType = 'ielts_academic'),
            ),
            ChoiceChip(
              label: const Text('General Training'),
              selected: _examType == 'ielts_general',
              onSelected: (_) => setState(() => _examType = 'ielts_general'),
            ),
          ]),
          const SizedBox(height: 24),
          const Text('Your target band', style: TextStyle(fontWeight: FontWeight.w800)),
          const SizedBox(height: 8),
          Wrap(spacing: 8, children: [
            for (final b in _bands)
              ChoiceChip(
                label: Text(b.toStringAsFixed(1)),
                selected: _targetBand == b,
                onSelected: (_) => setState(() => _targetBand = b),
              ),
          ]),
          const SizedBox(height: 32),
          PopButton(label: 'Next', onPressed: () => setState(() => _step = 1), fullWidth: true),
        ],
      );

  Widget _dateStep(SpeakabooColors c) => Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text('When is your exam?', style: TextStyle(fontSize: 28, fontWeight: FontWeight.w900)),
          const SizedBox(height: 8),
          Text('We count down the days and plan your weeks around it.', style: TextStyle(color: c.textSecondary)),
          const SizedBox(height: 20),
          OutlinedButton.icon(
            onPressed: _pickDate,
            icon: const Icon(Icons.event_rounded),
            label: Text(_examDate == null ? 'Choose exam date' : _dateText(_examDate!)),
          ),
          TextButton(
            onPressed: _examDate == null ? null : () => setState(() => _examDate = null),
            child: const Text('I do not have a date yet'),
          ),
          const SizedBox(height: 16),
          const Text('Minutes a day', style: TextStyle(fontWeight: FontWeight.w800)),
          const SizedBox(height: 8),
          Wrap(spacing: 8, children: [
            for (final m in _minutes)
              ChoiceChip(
                label: Text('$m min'),
                selected: _dailyMinutes == m,
                onSelected: (_) => setState(() => _dailyMinutes = m),
              ),
          ]),
          const SizedBox(height: 8),
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            title: const Text('Bangla help (বাংলা সাহায্য)'),
            subtitle: const Text('Turn off anytime for pure English'),
            value: _banglaHelp,
            onChanged: (v) => setState(() => _banglaHelp = v),
          ),
          const SizedBox(height: 16),
          PopButton(label: 'Next', onPressed: _goToSpeaking, fullWidth: true),
          TextButton(onPressed: () => setState(() => _step = 0), child: const Text('Back')),
        ],
      );

  Widget _speakStep(SpeakabooColors c) {
    final result = _result;
    if (result != null) return _resultView(c, result.report);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Try a real answer', style: TextStyle(fontSize: 28, fontWeight: FontWeight.w900)),
        const SizedBox(height: 8),
        Text('Speak for about 20 seconds. You get a band estimate and one way to improve.',
            style: TextStyle(color: c.textSecondary)),
        const SizedBox(height: 20),
        if (_loadError != null)
          Column(children: [
            Text(_loadError!, textAlign: TextAlign.center),
            const SizedBox(height: 12),
            FilledButton(onPressed: _goToSpeaking, child: const Text('Try again')),
          ])
        else if (_set == null)
          const Center(child: CircularProgressIndicator())
        else ...[
          StickerCard(
            backgroundColor: c.yellow,
            padding: const EdgeInsets.all(18),
            child: Text(_question, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w800, height: 1.25)),
          ),
          const SizedBox(height: 24),
          Center(
            child: _working
                ? Column(children: [
                    const CircularProgressIndicator(),
                    const SizedBox(height: 12),
                    Text(_status, style: TextStyle(color: c.textSecondary)),
                  ])
                : PopButton(
                    label: _recording ? 'Tap to finish' : 'Tap and answer',
                    icon: _recording ? Icons.stop_rounded : Icons.mic_rounded,
                    onPressed: _toggleRecording,
                  ),
          ),
        ],
        const SizedBox(height: 16),
        Center(
          child: TextButton(
            onPressed: _working || _recording ? null : _finish,
            child: const Text('Skip for now'),
          ),
        ),
      ],
    );
  }

  Widget _resultView(SpeakabooColors c, SpeakingEvaluationReport report) {
    final fix = report.fixes.isEmpty ? null : report.fixes.first;
    final scored = report.sufficientEvidence;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(scored ? 'Your speaking estimate' : 'We need a little more',
            style: const TextStyle(fontSize: 26, fontWeight: FontWeight.w900)),
        const SizedBox(height: 12),
        StickerCard(
          backgroundColor: c.lime,
          padding: const EdgeInsets.all(20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(scored ? 'Band ${report.rangeLabel}' : report.rangeLabel,
                  style: const TextStyle(fontSize: 30, fontWeight: FontWeight.w900)),
              const SizedBox(height: 4),
              Text(
                scored
                    ? 'An AI estimate from what you said. Pronunciation is not scored yet. Not an official IELTS result.'
                    : report.reason,
                style: const TextStyle(height: 1.35),
              ),
            ],
          ),
        ),
        if (fix != null) ...[
          const SizedBox(height: 16),
          const Text('One upgrade', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
          const SizedBox(height: 6),
          if (fix.quote.isNotEmpty) Text('You said: "${fix.quote}"', style: TextStyle(color: c.textSecondary)),
          const SizedBox(height: 4),
          Text(fix.issue),
          const SizedBox(height: 4),
          Text('Try: ${fix.improved}', style: const TextStyle(fontWeight: FontWeight.w700)),
        ],
        const SizedBox(height: 24),
        PopButton(label: 'Start my plan', icon: Icons.arrow_forward_rounded, onPressed: _finish, fullWidth: true),
      ],
    );
  }
}
