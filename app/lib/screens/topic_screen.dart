/// One lesson: teaching blocks (ordered by the learner's best-working style) + adaptive question variants.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../config/theme.dart';
import '../models/course_models.dart';
import '../services/api_service.dart';
import '../widgets/simple_markdown.dart';
import '../widgets/sticker/sticker.dart';
import 'ielts_speaking_screen.dart';
import 'ielts_writing_screen.dart';
import '../widgets/friendly_error.dart';
import '../services/analytics_service.dart';

class TopicScreen extends StatefulWidget {
  final String courseId;
  final String topicId;

  const TopicScreen({super.key, required this.courseId, required this.topicId});

  @override
  State<TopicScreen> createState() => _TopicScreenState();
}

class _TopicScreenState extends State<TopicScreen> {
  TopicContent? _content;
  String? _error;
  bool _loading = true;
  int _round = 0; // bumps on "Practise again" so question widgets reset

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _load());
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final content = await context.read<ApiService>().getCourseTopic(widget.courseId, widget.topicId);
      if (!mounted) return;
      setState(() {
        _content = content;
        _loading = false;
        _round++;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = friendlyMessage(e, context: 'topic_screen');
        _loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final content = _content;
    return Scaffold(
      appBar: AppBar(title: Text(content?.topic.title ?? 'Lesson')),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? Center(
                  child: Padding(
                    padding: const EdgeInsets.all(24),
                    child: Column(mainAxisSize: MainAxisSize.min, children: [
                      Text(_error!, textAlign: TextAlign.center),
                      const SizedBox(height: 12),
                      FilledButton(onPressed: _load, child: const Text('Try again')),
                    ]),
                  ),
                )
              : ListView(
                  padding: const EdgeInsets.all(16),
                  children: [
                    if (content!.topic.titleBn.isNotEmpty)
                      Text(content.topic.titleBn, style: TextStyle(color: c.textSecondary)),
                    if (content.topic.reviewStatus == 'draft')
                      Padding(
                        padding: const EdgeInsets.only(top: 6),
                        child: Text('Draft content, not yet teacher-checked.',
                            style: TextStyle(color: c.textSecondary, fontSize: 12)),
                      ),
                    Padding(
                      padding: const EdgeInsets.symmetric(vertical: 8),
                      child: Text(content.styleReason, style: TextStyle(color: c.textSecondary, fontSize: 12)),
                    ),
                    if (content.quizFirst) ..._questionSection(content) else ..._lessonSection(content),
                    const SizedBox(height: 8),
                    if (content.quizFirst) ..._lessonSection(content) else ..._questionSection(content),
                    const SizedBox(height: 16),
                    FilledButton.icon(
                      onPressed: _load,
                      icon: const Icon(Icons.refresh_rounded),
                      label: const Text('Practise again with new questions'),
                    ),
                    const SizedBox(height: 24),
                  ],
                ),
    );
  }

  List<Widget> _lessonSection(TopicContent content) {
    final c = context.colors;
    return [
      for (final b in content.blocks)
        Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: StickerCard(
            backgroundColor: switch (b.kind) {
              'mistake' => c.surface,
              'tip' => c.surface,
              _ => c.surface,
            },
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Row(children: [
                Icon(
                  switch (b.kind) {
                    'rule' => Icons.menu_book_rounded,
                    'example' => Icons.lightbulb_outline_rounded,
                    'mistake' => Icons.warning_amber_rounded,
                    'tip' => Icons.tips_and_updates_outlined,
                    _ => Icons.edit_note_rounded,
                  },
                  size: 20,
                ),
                const SizedBox(width: 8),
                Expanded(child: Text(b.title, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16))),
              ]),
              const SizedBox(height: 8),
              SimpleMarkdown(b.bodyMd),
              if (b.bodyBn.isNotEmpty) ...[
                const SizedBox(height: 8),
                Text(b.bodyBn, style: TextStyle(color: c.textSecondary, fontSize: 13)),
              ],
            ]),
          ),
        ),
    ];
  }

  List<Widget> _questionSection(TopicContent content) {
    if (content.questions.isEmpty) return const [];
    return [
      const Padding(
        padding: EdgeInsets.symmetric(vertical: 8),
        child: Text('Practice', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 18)),
      ),
      for (final q in content.questions)
        _QuestionCard(
          key: ValueKey('$_round-${q.groupId}-${q.variant.id}'),
          courseId: widget.courseId,
          topicId: widget.topicId,
          style: content.style,
          question: q,
        ),
    ];
  }
}

class _QuestionCard extends StatefulWidget {
  final String courseId;
  final String topicId;
  final String style;
  final CourseQuestion question;

  const _QuestionCard({
    super.key,
    required this.courseId,
    required this.topicId,
    required this.style,
    required this.question,
  });

  @override
  State<_QuestionCard> createState() => _QuestionCardState();
}

class _QuestionCardState extends State<_QuestionCard> {
  final TextEditingController _fill = TextEditingController();
  String? _picked;
  AnswerResult? _result;
  String? _explanation;
  String? _error;
  bool _busy = false;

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
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = friendlyMessage(e, context: 'topic_screen');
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
        _error = friendlyMessage(e, context: 'topic_screen');
        _busy = false;
      });
    }
  }

  void _openPractice() {
    final isSpeak = widget.question.type == 'speak';
    Navigator.push(
      context,
      MaterialPageRoute(builder: (_) => isSpeak ? const IeltsSpeakingScreen() : const IeltsWritingScreen()),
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
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          if (v.passage.isNotEmpty) ...[
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(color: c.background, borderRadius: BorderRadius.circular(8)),
              child: Text(v.passage, style: const TextStyle(fontStyle: FontStyle.italic, height: 1.4)),
            ),
            const SizedBox(height: 8),
          ],
          Text(v.stem, style: const TextStyle(fontWeight: FontWeight.w700, height: 1.4)),
          const SizedBox(height: 10),
          if (!q.isAutoGraded) ...[
            Text(v.taskPrompt, style: TextStyle(color: c.textSecondary, height: 1.4)),
            const SizedBox(height: 10),
            OutlinedButton.icon(
              onPressed: _openPractice,
              icon: Icon(q.type == 'speak' ? Icons.mic_rounded : Icons.edit_rounded),
              label: Text(q.type == 'speak' ? 'Practise speaking (AI examiner)' : 'Practise writing (AI examiner)'),
            ),
          ] else if (q.type == 'fill') ...[
            Row(children: [
              Expanded(
                child: TextField(
                  controller: _fill,
                  enabled: _result == null,
                  decoration: const InputDecoration(border: OutlineInputBorder(), isDense: true, hintText: 'Your answer'),
                  onSubmitted: _submit,
                ),
              ),
              const SizedBox(width: 8),
              FilledButton(
                onPressed: _result == null && !_busy ? () => _submit(_fill.text) : null,
                child: const Text('Check'),
              ),
            ]),
          ] else ...[
            for (final option in v.options)
              Padding(
                padding: const EdgeInsets.only(bottom: 6),
                child: SizedBox(
                  width: double.infinity,
                  child: OutlinedButton(
                    style: OutlinedButton.styleFrom(
                      alignment: Alignment.centerLeft,
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                      backgroundColor: _result == null
                          ? null
                          : option == _result!.correctAnswer
                              ? Colors.green.withValues(alpha: 0.18)
                              : option == _picked
                                  ? Colors.red.withValues(alpha: 0.15)
                                  : null,
                    ),
                    onPressed: _result == null && !_busy ? () => _submit(option) : null,
                    child: Text(option, textAlign: TextAlign.left),
                  ),
                ),
              ),
          ],
          if (_result != null) ...[
            const SizedBox(height: 8),
            Text(
              _result!.correct ? 'Correct!' : 'Not quite. Answer: ${_result!.correctAnswer}',
              style: TextStyle(
                fontWeight: FontWeight.w800,
                color: _result!.correct ? Colors.green.shade700 : Colors.red.shade700,
              ),
            ),
            const SizedBox(height: 4),
            Text(_result!.explanation, style: const TextStyle(height: 1.4)),
            const SizedBox(height: 8),
            Wrap(spacing: 8, children: [
              ActionChip(label: const Text('Explain simpler'), onPressed: _busy ? null : () => _explain('simpler')),
              ActionChip(label: const Text('Give new examples'), onPressed: _busy ? null : () => _explain('example')),
              if (!_result!.correct)
                ActionChip(label: const Text('Why was I wrong?'), onPressed: _busy ? null : () => _explain('why_wrong')),
            ]),
          ],
          if (_explanation != null) ...[
            const SizedBox(height: 8),
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(color: c.background, borderRadius: BorderRadius.circular(8)),
              child: Text('AI tutor: $_explanation', style: const TextStyle(height: 1.4)),
            ),
          ],
          if (_error != null) ...[
            const SizedBox(height: 8),
            Text(_error!, style: TextStyle(color: Colors.red.shade700)),
          ],
        ]),
      ),
    );
  }
}
