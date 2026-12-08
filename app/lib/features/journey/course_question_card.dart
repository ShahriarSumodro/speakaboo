/// One adaptive course question: multiple choice, True/False/Not Given, fill-in, or a speak/write task.
///
/// Answers are marked on the server. Listening questions are read aloud on the device; the script
/// stays hidden until the learner has answered.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/theme/speakaboo_theme.dart';
import '../../data/models/course_models.dart';
import '../ielts/ielts_speaking_screen.dart';
import '../ielts/ielts_writing_screen.dart';
import '../../core/services/analytics_service.dart';
import '../../core/api/api_service.dart';
import '../../core/services/audio_service.dart';
import '../../ui/friendly_error.dart';
import '../../ui/kit/kit.dart';

class CourseQuestionCard extends StatefulWidget {
  final String courseId;
  final String topicId;
  final String style;
  final CourseQuestion question;

  /// Called once the server has marked the answer (used by the class screen to count progress).
  final ValueChanged<AnswerResult>? onAnswered;

  const CourseQuestionCard({
    super.key,
    required this.courseId,
    required this.topicId,
    required this.style,
    required this.question,
    this.onAnswered,
  });

  @override
  State<CourseQuestionCard> createState() => CourseQuestionCardState();
}

class CourseQuestionCardState extends State<CourseQuestionCard> {
  final TextEditingController _fill = TextEditingController();
  String? _picked;
  AnswerResult? _result;
  String? _explanation;
  String? _error;
  bool _busy = false;
  bool _playing = false;
  int _plays = 0;

  @override
  void dispose() {
    _fill.dispose();
    super.dispose();
  }

  Future<void> _submit(String answer) async {
    if (answer.trim().isEmpty || _busy) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final q = widget.question;
      AnalyticsService().track('lesson_answer', {'topic': widget.topicId});
      final res = await context.read<ApiService>().submitCourseAnswer(
        courseId: widget.courseId,
        topicId: widget.topicId,
        groupId: q.groupId,
        variantId: q.variant.id,
        answer: answer,
        style: widget.style,
      );
      if (!mounted) return;
      setState(() {
        _result = res;
        _picked = answer;
        _busy = false;
      });
      widget.onAnswered?.call(res);
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = friendlyMessage(e, context: 'class_screen');
        _busy = false;
      });
    }
  }

  Future<void> _explain(String mode) async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final q = widget.question;
      final text = await context.read<ApiService>().explainCourseTopic(
        courseId: widget.courseId,
        topicId: widget.topicId,
        mode: mode,
        groupId: q.groupId,
        variantId: q.variant.id,
        learnerAnswer: _picked ?? '',
      );
      if (!mounted) return;
      setState(() {
        _explanation = text;
        _busy = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = friendlyMessage(e, context: 'class_screen');
        _busy = false;
      });
    }
  }

  void _openPractice() {
    final isSpeak = widget.question.type == 'speak';
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) =>
            isSpeak ? const IeltsSpeakingScreen() : const IeltsWritingScreen(),
      ),
    );
  }

  Future<void> _play(String script) async {
    if (_playing) return;
    setState(() => _playing = true);
    final spoke = await context.read<AudioService>().speakOnDevice(script, speed: 0.9);
    if (!mounted) return;
    setState(() {
      _playing = false;
      _plays++;
    });
    if (!spoke) {
      setState(() => _error = 'Could not play the recording on this device. Check the volume, then try again.');
    }
  }

  Widget _listeningPanel(QuestionVariant v) {
    final c = context.colors;
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          FilledButton.tonalIcon(
            onPressed: _playing ? null : () => _play(v.audioScript),
            icon: Icon(_playing ? Icons.graphic_eq_rounded : Icons.play_arrow_rounded),
            label: Text(_playing ? 'Playing...' : (_plays == 0 ? 'Play the recording' : 'Play again')),
          ),
          const SizedBox(height: 4),
          Text(
            'In the exam you hear it once. Here you can replay it while you learn.',
            style: TextStyle(color: c.textSecondary, fontSize: 12),
          ),
          if (_result != null)
            ExpansionTile(
              tilePadding: EdgeInsets.zero,
              title: const Text('Show what was said', style: TextStyle(fontSize: 14)),
              children: [
                Align(
                  alignment: Alignment.centerLeft,
                  child: Text(v.audioScript, style: const TextStyle(height: 1.4, fontStyle: FontStyle.italic)),
                ),
              ],
            ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final q = widget.question;
    final v = q.variant;
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: StickerCard(
        backgroundColor: c.surface,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (v.isListening) _listeningPanel(v),
            if (v.passage.isNotEmpty) ...[
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(
                  color: c.background,
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Text(
                  v.passage,
                  style: const TextStyle(
                    fontStyle: FontStyle.italic,
                    height: 1.4,
                  ),
                ),
              ),
              const SizedBox(height: 8),
            ],
            Text(
              v.stem,
              style: const TextStyle(fontWeight: FontWeight.w700, height: 1.4),
            ),
            const SizedBox(height: 10),
            if (!q.isAutoGraded) ...[
              Text(
                v.taskPrompt,
                style: TextStyle(color: c.textSecondary, height: 1.4),
              ),
              const SizedBox(height: 10),
              OutlinedButton.icon(
                onPressed: _openPractice,
                icon: Icon(
                  q.type == 'speak' ? Icons.mic_rounded : Icons.edit_rounded,
                ),
                label: Text(
                  q.type == 'speak'
                      ? 'Practise speaking (AI examiner)'
                      : 'Practise writing (AI examiner)',
                ),
              ),
            ] else if (q.type == 'fill') ...[
              Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _fill,
                      enabled: _result == null,
                      decoration: const InputDecoration(
                        border: OutlineInputBorder(),
                        isDense: true,
                        hintText: 'Your answer',
                      ),
                      onSubmitted: _submit,
                    ),
                  ),
                  const SizedBox(width: 8),
                  FilledButton(
                    onPressed: _result == null && !_busy
                        ? () => _submit(_fill.text)
                        : null,
                    child: const Text('Check'),
                  ),
                ],
              ),
            ] else ...[
              for (final option in v.options)
                Padding(
                  padding: const EdgeInsets.only(bottom: 6),
                  child: SizedBox(
                    width: double.infinity,
                    child: OutlinedButton(
                      style: OutlinedButton.styleFrom(
                        alignment: Alignment.centerLeft,
                        padding: const EdgeInsets.symmetric(
                          horizontal: 14,
                          vertical: 12,
                        ),
                        backgroundColor: _result == null
                            ? null
                            : option == _result!.correctAnswer
                            ? Colors.green.withValues(alpha: 0.18)
                            : option == _picked
                            ? Colors.red.withValues(alpha: 0.15)
                            : null,
                      ),
                      onPressed: _result == null && !_busy
                          ? () => _submit(option)
                          : null,
                      child: Text(option, textAlign: TextAlign.left),
                    ),
                  ),
                ),
            ],
            if (_result != null) ...[
              const SizedBox(height: 8),
              Text(
                _result!.correct
                    ? 'Correct!'
                    : 'Not quite. Answer: ${_result!.correctAnswer}',
                style: TextStyle(
                  fontWeight: FontWeight.w800,
                  color: _result!.correct
                      ? Colors.green.shade700
                      : Colors.red.shade700,
                ),
              ),
              const SizedBox(height: 4),
              Text(_result!.explanation, style: const TextStyle(height: 1.4)),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                children: [
                  ActionChip(
                    label: const Text('Explain simpler'),
                    onPressed: _busy ? null : () => _explain('simpler'),
                  ),
                  ActionChip(
                    label: const Text('Give new examples'),
                    onPressed: _busy ? null : () => _explain('example'),
                  ),
                  if (!_result!.correct)
                    ActionChip(
                      label: const Text('Why was I wrong?'),
                      onPressed: _busy ? null : () => _explain('why_wrong'),
                    ),
                ],
              ),
            ],
            if (_explanation != null) ...[
              const SizedBox(height: 8),
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(10),
                decoration: BoxDecoration(
                  color: c.background,
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Text(
                  'AI tutor: $_explanation',
                  style: const TextStyle(height: 1.4),
                ),
              ),
            ],
            if (_error != null) ...[
              const SizedBox(height: 8),
              Text(_error!, style: TextStyle(color: Colors.red.shade700)),
            ],
          ],
        ),
      ),
    );
  }
}
