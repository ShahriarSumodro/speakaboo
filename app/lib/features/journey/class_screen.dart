/// One day of the IELTS journey, taught like an offline class.
///
/// Steps: Opening → Warm-up → Lesson (3 styles, Bangla, read aloud) → Worked example → Guided practice
/// → Key words → Practice (marked) → Your turn (speak or write) → Recap (notebook card + next class).
/// Everything is pre-written content; the only AI calls are the optional Speaking mark and transcription.
library;

import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/theme/speakaboo_theme.dart';
import '../../data/models/course_models.dart';
import '../../data/models/ielts_speaking_models.dart';
import '../../core/services/analytics_service.dart';
import '../../core/api/api_service.dart';
import '../../core/services/audio_service.dart';
import 'course_question_card.dart';
import '../../ui/friendly_error.dart';
import '../paywall/pass_paywall.dart';
import '../../ui/simple_markdown.dart';
import '../../ui/kit/kit.dart';

/// Plain-text version of lesson markdown, for reading a lesson aloud.
String speakableText(String markdown) => markdown
    .replaceAll(RegExp(r'\*\*|\*|`|#'), '')
    .replaceAll(RegExp(r'^\s*[-•]\s*', multiLine: true), '')
    .replaceAll('→', ' becomes ')
    .replaceAll(RegExp(r'\s+'), ' ')
    .trim();

String styleLabel(String style) => switch (style) {
      'scenario' => 'Real-life story',
      'contrast' => 'Wrong vs right',
      _ => 'Step by step',
    };

class ClassScreen extends StatefulWidget {
  final String courseId;
  final String topicId;

  const ClassScreen({super.key, required this.courseId, required this.topicId});

  @override
  State<ClassScreen> createState() => _ClassScreenState();
}

class _Step {
  final String title;
  final IconData icon;
  final WidgetBuilder builder;

  const _Step(this.title, this.icon, this.builder);
}

class _ClassScreenState extends State<ClassScreen> {
  final PageController _pages = PageController();
  TopicContent? _content;
  String? _error;
  String? _lockedMessage;
  bool _loading = true;
  int _index = 0;
  final Set<String> _answered = {};

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _load());
  }

  @override
  void dispose() {
    _pages.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
      _lockedMessage = null;
    });
    try {
      final content = await context.read<ApiService>().getCourseTopic(widget.courseId, widget.topicId);
      if (!mounted) return;
      AnalyticsService().track('class_open', {'day': content.day ?? 0});
      setState(() {
        _content = content;
        _loading = false;
      });
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() {
        if (e.statusCode == 402) {
          _lockedMessage = e.message;
        } else {
          _error = friendlyMessage(e, context: 'class_screen');
        }
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = friendlyMessage(e, context: 'class_screen');
        _loading = false;
      });
    }
  }

  List<_Step> _steps(TopicContent content) {
    final plan = content.classPlan;
    return [
      _Step('Welcome', Icons.flag_rounded, (_) => _OpeningStep(content: content)),
      if (plan?.warmup != null) _Step('Warm-up', Icons.local_fire_department_rounded, (_) => _WarmupStep(warmup: plan!.warmup!)),
      if (content.blocks.isNotEmpty) _Step('Lesson', Icons.menu_book_rounded, (_) => _LessonStep(content: content)),
      if (plan?.workedExample != null)
        _Step('Worked example', Icons.lightbulb_outline_rounded, (_) => _WorkedExampleStep(example: plan!.workedExample!)),
      if (plan != null && plan.guided.isNotEmpty)
        _Step('Try it with help', Icons.support_rounded, (_) => _GuidedStep(steps: plan.guided)),
      if (plan != null && plan.flashcards.isNotEmpty)
        _Step('Key words', Icons.style_rounded, (_) => _FlashcardsStep(cards: plan.flashcards)),
      if (content.questions.isNotEmpty)
        _Step('Practice', Icons.checklist_rounded, (_) => _PracticeStep(
              courseId: widget.courseId,
              topicId: widget.topicId,
              content: content,
              answered: _answered,
              onAnswered: (groupId) => setState(() => _answered.add(groupId)),
            )),
      if (plan?.produce != null)
        _Step('Your turn', plan!.produce!.isSpeaking ? Icons.mic_rounded : Icons.edit_rounded,
            (_) => _YourTurnStep(task: plan.produce!, day: content.day ?? 0)),
      _Step('Recap', Icons.bookmark_added_rounded, (_) => _RecapStep(
            content: content,
            answered: _answered.length,
            total: content.questions.where((q) => q.isAutoGraded).length,
          )),
    ];
  }

  void _go(int to, int count) {
    if (to < 0 || to >= count) return;
    _pages.animateToPage(to, duration: const Duration(milliseconds: 250), curve: Curves.easeOut);
  }

  @override
  Widget build(BuildContext context) {
    final content = _content;
    final title = content?.day != null ? 'Day ${content!.day}' : 'Class';
    if (_loading) {
      return Scaffold(appBar: AppBar(title: Text(title)), body: const Center(child: CircularProgressIndicator()));
    }
    if (_lockedMessage != null) {
      return Scaffold(
        appBar: AppBar(title: Text(title)),
        body: Center(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(mainAxisSize: MainAxisSize.min, children: [
              const Icon(Icons.lock_outline_rounded, size: 40),
              const SizedBox(height: 12),
              Text(_lockedMessage!, textAlign: TextAlign.center),
              const SizedBox(height: 16),
              PopButton(label: 'See the IELTS Pass', icon: Icons.workspace_premium_rounded, onPressed: () => showPassPaywall(context)),
            ]),
          ),
        ),
      );
    }
    if (_error != null || content == null) {
      return Scaffold(
        appBar: AppBar(title: Text(title)),
        body: Center(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(mainAxisSize: MainAxisSize.min, children: [
              Text(_error ?? 'Could not load this class.', textAlign: TextAlign.center),
              const SizedBox(height: 12),
              FilledButton(onPressed: _load, child: const Text('Try again')),
            ]),
          ),
        ),
      );
    }

    final steps = _steps(content);
    final last = _index == steps.length - 1;
    final c = context.colors;
    return Scaffold(
      appBar: AppBar(title: Text(title)),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 4, 16, 8),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              LinearProgressIndicator(
                value: (_index + 1) / steps.length,
                minHeight: 6,
                borderRadius: BorderRadius.circular(3),
              ),
              const SizedBox(height: 6),
              Row(children: [
                Icon(steps[_index].icon, size: 18),
                const SizedBox(width: 6),
                Text(steps[_index].title, style: const TextStyle(fontWeight: FontWeight.w800)),
                const Spacer(),
                Text('Step ${_index + 1} of ${steps.length}', style: TextStyle(color: c.textSecondary, fontSize: 12)),
              ]),
            ]),
          ),
          Expanded(
            child: PageView.builder(
              controller: _pages,
              itemCount: steps.length,
              onPageChanged: (i) => setState(() => _index = i),
              itemBuilder: (ctx, i) => steps[i].builder(ctx),
            ),
          ),
          SafeArea(
            top: false,
            child: Padding(
              padding: const EdgeInsets.fromLTRB(16, 8, 16, 12),
              child: Row(children: [
                if (_index > 0)
                  OutlinedButton.icon(
                    onPressed: () => _go(_index - 1, steps.length),
                    icon: const Icon(Icons.arrow_back_rounded),
                    label: const Text('Back'),
                  ),
                const Spacer(),
                PopButton(
                  label: last ? 'Finish class' : 'Next',
                  icon: last ? Icons.check_rounded : Icons.arrow_forward_rounded,
                  onPressed: () {
                    if (last) {
                      AnalyticsService().track('class_finish', {'day': content.day ?? 0, 'answered': _answered.length});
                      Navigator.of(context).pop(true);
                    } else {
                      _go(_index + 1, steps.length);
                    }
                  },
                ),
              ]),
            ),
          ),
        ],
      ),
    );
  }
}

// ---------------------------------------------------------------- steps

class _StepList extends StatelessWidget {
  final List<Widget> children;

  const _StepList({required this.children});

  @override
  Widget build(BuildContext context) =>
      ListView(padding: const EdgeInsets.fromLTRB(16, 4, 16, 24), children: children);
}

class _OpeningStep extends StatelessWidget {
  final TopicContent content;

  const _OpeningStep({required this.content});

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final plan = content.classPlan;
    final kindLabel = switch (content.kind) {
      'checkpoint' => 'CHECKPOINT',
      'mixed' => 'MIXED DAY',
      _ => content.topic.skill.toUpperCase(),
    };
    return _StepList(children: [
      StickerCard(
        backgroundColor: c.yellow,
        padding: const EdgeInsets.all(20),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            PillLabel(text: kindLabel),
            const Spacer(),
            Text('about ${content.topic.estimatedMinutes} min', style: const TextStyle(fontWeight: FontWeight.w700)),
          ]),
          const SizedBox(height: 12),
          Text(content.topic.title, style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 24, height: 1.15)),
          if (content.topic.titleBn.isNotEmpty) ...[
            const SizedBox(height: 6),
            Text(content.topic.titleBn),
          ],
        ]),
      ),
      const SizedBox(height: 16),
      if (plan != null && plan.canDo.isNotEmpty) ...[
        const Text('By the end of this class you can:', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
        const SizedBox(height: 8),
        for (final item in plan.canDo)
          Padding(
            padding: const EdgeInsets.only(bottom: 6),
            child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Icon(Icons.check_circle_outline_rounded, size: 20, color: c.textSecondary),
              const SizedBox(width: 8),
              Expanded(child: Text(item, style: const TextStyle(height: 1.35))),
            ]),
          ),
      ],
      const SizedBox(height: 12),
      Text(
        'Move through the class with Next. You can go back at any time.',
        style: TextStyle(color: c.textSecondary, fontSize: 13),
      ),
      if (content.topic.reviewStatus == 'draft') ...[
        const SizedBox(height: 8),
        Text('Draft content: not yet checked by a teacher.', style: TextStyle(color: c.textSecondary, fontSize: 12)),
      ],
    ]);
  }
}

class _WarmupStep extends StatefulWidget {
  final ClassWarmup warmup;

  const _WarmupStep({required this.warmup});

  @override
  State<_WarmupStep> createState() => _WarmupStepState();
}

class _WarmupStepState extends State<_WarmupStep> {
  String? _picked;
  bool _revealed = false;

  @override
  Widget build(BuildContext context) {
    final w = widget.warmup;
    final c = context.colors;
    return _StepList(children: [
      Text('Think first', style: TextStyle(color: c.textSecondary, fontWeight: FontWeight.w700)),
      const SizedBox(height: 6),
      Text(w.prompt, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 18, height: 1.35)),
      const SizedBox(height: 12),
      if (w.options.isNotEmpty)
        Wrap(spacing: 8, runSpacing: 8, children: [
          for (final o in w.options)
            ChoiceChip(label: Text(o), selected: _picked == o, onSelected: (_) => setState(() => _picked = o)),
        ]),
      const SizedBox(height: 16),
      if (!_revealed)
        FilledButton.tonal(onPressed: () => setState(() => _revealed = true), child: const Text('Show the answer'))
      else
        StickerCard(
          backgroundColor: c.surface,
          child: Text(w.reveal, style: const TextStyle(height: 1.45)),
        ),
    ]);
  }
}

class _LessonStep extends StatefulWidget {
  final TopicContent content;

  const _LessonStep({required this.content});

  @override
  State<_LessonStep> createState() => _LessonStepState();
}

class _LessonStepState extends State<_LessonStep> {
  int _style = 0;
  bool _bangla = true;
  bool _reading = false;

  Future<void> _readAloud(Explanation e) async {
    if (_reading) {
      await context.read<AudioService>().stopPlayback();
      if (mounted) setState(() => _reading = false);
      return;
    }
    setState(() => _reading = true);
    final text = [e.title, for (final b in e.blocks) '${b.title}. ${speakableText(b.bodyMd)}'].join('. ');
    final spoke = await context.read<AudioService>().speakOnDevice(text, speed: 0.9);
    if (!mounted) return;
    setState(() => _reading = false);
    if (!spoke) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Could not read aloud on this device. Check the volume and try again.')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final styles = widget.content.allExplanations;
    final current = styles[_style % styles.length];
    return _StepList(children: [
      if (styles.length > 1) ...[
        Text('Choose how you want it explained:', style: TextStyle(color: c.textSecondary, fontSize: 13)),
        const SizedBox(height: 6),
        Wrap(spacing: 8, runSpacing: 8, children: [
          for (var i = 0; i < styles.length; i++)
            ChoiceChip(
              label: Text(styleLabel(styles[i].style)),
              selected: i == _style % styles.length,
              onSelected: (_) {
                AnalyticsService().track('class_style', {'style': styles[i].style});
                setState(() => _style = i);
              },
            ),
        ]),
        const SizedBox(height: 8),
      ],
      Wrap(
        alignment: WrapAlignment.spaceBetween,
        crossAxisAlignment: WrapCrossAlignment.center,
        spacing: 8,
        children: [
          TextButton.icon(
            onPressed: () => _readAloud(current),
            icon: Icon(_reading ? Icons.stop_rounded : Icons.volume_up_rounded),
            label: Text(_reading ? 'Stop' : 'Listen to this lesson'),
          ),
          Row(mainAxisSize: MainAxisSize.min, children: [
            const Text('বাংলা', style: TextStyle(fontSize: 13)),
            Switch(value: _bangla, onChanged: (v) => setState(() => _bangla = v)),
          ]),
        ],
      ),
      if (current.title.isNotEmpty && styles.length > 1)
        Padding(
          padding: const EdgeInsets.only(bottom: 8),
          child: Text(current.title, style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 18)),
        ),
      for (final b in current.blocks) _BlockCard(block: b, showBangla: _bangla),
      if (styles.length > 1)
        Padding(
          padding: const EdgeInsets.only(top: 4),
          child: Text(
            'Still not clear? Try another way of explaining it above.',
            style: TextStyle(color: c.textSecondary, fontSize: 12),
          ),
        ),
    ]);
  }
}

class _BlockCard extends StatelessWidget {
  final LessonBlock block;
  final bool showBangla;

  const _BlockCard({required this.block, required this.showBangla});

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: StickerCard(
        backgroundColor: c.surface,
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Icon(
              switch (block.kind) {
                'rule' => Icons.menu_book_rounded,
                'example' => Icons.lightbulb_outline_rounded,
                'mistake' => Icons.warning_amber_rounded,
                'tip' => Icons.tips_and_updates_outlined,
                _ => Icons.edit_note_rounded,
              },
              size: 20,
            ),
            const SizedBox(width: 8),
            Expanded(child: Text(block.title, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16))),
          ]),
          const SizedBox(height: 8),
          SimpleMarkdown(block.bodyMd),
          if (showBangla && block.bodyBn.isNotEmpty) ...[
            const SizedBox(height: 8),
            Text(block.bodyBn, style: TextStyle(color: c.textSecondary, fontSize: 13.5, height: 1.4)),
          ],
        ]),
      ),
    );
  }
}

class _WorkedExampleStep extends StatelessWidget {
  final WorkedExample example;

  const _WorkedExampleStep({required this.example});

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    return _StepList(children: [
      Text('Watch how it is done', style: TextStyle(color: c.textSecondary, fontWeight: FontWeight.w700)),
      const SizedBox(height: 6),
      Text(example.title, style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 18)),
      const SizedBox(height: 10),
      StickerCard(
        backgroundColor: c.surface,
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          const Text('The task', style: TextStyle(fontWeight: FontWeight.w800)),
          const SizedBox(height: 4),
          Text(example.task, style: const TextStyle(height: 1.4)),
        ]),
      ),
      const SizedBox(height: 12),
      StickerCard(
        backgroundColor: c.yellow,
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          const Text('A model answer', style: TextStyle(fontWeight: FontWeight.w800)),
          const SizedBox(height: 4),
          SimpleMarkdown(example.model),
        ]),
      ),
      const SizedBox(height: 12),
      const Text('Why it works', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
      const SizedBox(height: 6),
      for (var i = 0; i < example.notes.length; i++)
        Padding(
          padding: const EdgeInsets.only(bottom: 8),
          child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            CircleAvatar(radius: 12, child: Text('${i + 1}', style: const TextStyle(fontSize: 12))),
            const SizedBox(width: 10),
            Expanded(child: Text(example.notes[i], style: const TextStyle(height: 1.4))),
          ]),
        ),
    ]);
  }
}

class _GuidedStep extends StatelessWidget {
  final List<GuidedStep> steps;

  const _GuidedStep({required this.steps});

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    return _StepList(children: [
      Text('Try each one yourself first. Open the hint if you are stuck, then check.',
          style: TextStyle(color: c.textSecondary, fontSize: 13)),
      const SizedBox(height: 10),
      for (var i = 0; i < steps.length; i++) _GuidedCard(number: i + 1, step: steps[i]),
    ]);
  }
}

class _GuidedCard extends StatefulWidget {
  final int number;
  final GuidedStep step;

  const _GuidedCard({required this.number, required this.step});

  @override
  State<_GuidedCard> createState() => _GuidedCardState();
}

class _GuidedCardState extends State<_GuidedCard> {
  final TextEditingController _try = TextEditingController();
  bool _hint = false;
  bool _answer = false;

  @override
  void dispose() {
    _try.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: StickerCard(
        backgroundColor: c.surface,
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text('${widget.number}. ${widget.step.prompt}', style: const TextStyle(fontWeight: FontWeight.w700, height: 1.4)),
          const SizedBox(height: 8),
          TextField(
            controller: _try,
            minLines: 1,
            maxLines: 3,
            decoration: const InputDecoration(
              isDense: true,
              border: OutlineInputBorder(),
              hintText: 'Your try (not marked)',
            ),
          ),
          const SizedBox(height: 8),
          Wrap(spacing: 8, children: [
            if (!_hint) ActionChip(label: const Text('Show hint'), onPressed: () => setState(() => _hint = true)),
            if (!_answer) ActionChip(label: const Text('Check answer'), onPressed: () => setState(() => _answer = true)),
          ]),
          if (_hint) ...[
            const SizedBox(height: 6),
            Text('Hint: ${widget.step.hint}', style: TextStyle(color: c.textSecondary, height: 1.4)),
          ],
          if (_answer) ...[
            const SizedBox(height: 6),
            Text(widget.step.answer, style: const TextStyle(fontWeight: FontWeight.w700, height: 1.4)),
          ],
        ]),
      ),
    );
  }
}

class _FlashcardsStep extends StatelessWidget {
  final List<Flashcard> cards;

  const _FlashcardsStep({required this.cards});

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    return _StepList(children: [
      Text('Tap a card to turn it over. Say the word out loud before you turn it.',
          style: TextStyle(color: c.textSecondary, fontSize: 13)),
      const SizedBox(height: 10),
      for (final card in cards) _FlipCard(card: card),
    ]);
  }
}

class _FlipCard extends StatefulWidget {
  final Flashcard card;

  const _FlipCard({required this.card});

  @override
  State<_FlipCard> createState() => _FlipCardState();
}

class _FlipCardState extends State<_FlipCard> {
  bool _back = false;

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: StickerCard(
        backgroundColor: _back ? c.surface : c.yellow,
        onTap: () => setState(() => _back = !_back),
        child: AnimatedSwitcher(
          duration: const Duration(milliseconds: 200),
          child: _back
              ? Column(
                  key: const ValueKey('back'),
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(widget.card.back, style: const TextStyle(height: 1.4)),
                    if (widget.card.bn.isNotEmpty) ...[
                      const SizedBox(height: 6),
                      Text(widget.card.bn, style: TextStyle(color: c.textSecondary)),
                    ],
                  ],
                )
              : SizedBox(
                  key: const ValueKey('front'),
                  width: double.infinity,
                  child: Text(widget.card.front, style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 18)),
                ),
        ),
      ),
    );
  }
}

class _PracticeStep extends StatelessWidget {
  final String courseId;
  final String topicId;
  final TopicContent content;
  final Set<String> answered;
  final ValueChanged<String> onAnswered;

  const _PracticeStep({
    required this.courseId,
    required this.topicId,
    required this.content,
    required this.answered,
    required this.onAnswered,
  });

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final marked = content.questions.where((q) => q.isAutoGraded).length;
    return _StepList(children: [
      Text(
        content.kind == 'checkpoint'
            ? 'No notes, no looking back. Answer from memory, then read each explanation.'
            : 'Answer every question to complete the class. Read the explanation after each one.',
        style: TextStyle(color: c.textSecondary, fontSize: 13),
      ),
      const SizedBox(height: 4),
      Text('Answered ${answered.length} of $marked', style: const TextStyle(fontWeight: FontWeight.w800)),
      const SizedBox(height: 10),
      for (final q in content.questions)
        CourseQuestionCard(
          key: ValueKey('${q.groupId}-${q.variant.id}'),
          courseId: courseId,
          topicId: topicId,
          style: content.style,
          question: q,
          onAnswered: (_) => onAnswered(q.groupId),
        ),
    ]);
  }
}

class _YourTurnStep extends StatefulWidget {
  final ProduceTask task;
  final int day;

  const _YourTurnStep({required this.task, required this.day});

  @override
  State<_YourTurnStep> createState() => _YourTurnStepState();
}

class _YourTurnStepState extends State<_YourTurnStep> {
  final TextEditingController _text = TextEditingController();
  final Stopwatch _watch = Stopwatch();
  Timer? _ticker;
  int _prepLeft = 0;
  bool _recording = false;
  bool _busy = false;
  bool _showModel = false;
  double _seconds = 0;
  late List<bool> _ticks = List<bool>.filled(widget.task.checklist.length, false);
  SpeakingEvalResult? _mark;

  @override
  void dispose() {
    _ticker?.cancel();
    _text.dispose();
    super.dispose();
  }

  int get _words => _text.text.trim().isEmpty ? 0 : _text.text.trim().split(RegExp(r'\s+')).length;

  void _startPrep() {
    _ticker?.cancel();
    setState(() => _prepLeft = widget.task.prepSeconds);
    _ticker = Timer.periodic(const Duration(seconds: 1), (t) {
      if (!mounted) {
        t.cancel();
        return;
      }
      setState(() => _prepLeft = (_prepLeft - 1).clamp(0, 600));
      if (_prepLeft == 0) t.cancel();
    });
  }

  Future<void> _toggleRecord() async {
    final audio = context.read<AudioService>();
    if (!_recording) {
      final ok = await audio.startRecording();
      if (!mounted) return;
      if (!ok) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(
          content: Text(audio.errorMessage ?? 'Could not start the microphone. You can type your answer instead.'),
        ));
        return;
      }
      _ticker?.cancel();
      _watch
        ..reset()
        ..start();
      _ticker = Timer.periodic(const Duration(seconds: 1), (_) {
        if (mounted) setState(() {});
      });
      setState(() => _recording = true);
      return;
    }
    _watch.stop();
    _ticker?.cancel();
    setState(() {
      _recording = false;
      _busy = true;
      _seconds = _watch.elapsedMilliseconds / 1000;
    });
    final bytes = await audio.stopRecording();
    if (!mounted) return;
    if (bytes == null || bytes.isEmpty) {
      setState(() => _busy = false);
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Nothing was recorded. Try again.')));
      return;
    }
    try {
      final res = await context.read<ApiService>().transcribeIeltsSpeaking(audioBytes: bytes);
      if (!mounted) return;
      setState(() {
        _text.text = res.transcript;
        if (res.durationSeconds > 0) _seconds = res.durationSeconds;
        _busy = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() => _busy = false);
      showApiError(context, e, context: 'class_your_turn');
    }
  }

  Future<void> _getMark() async {
    final transcript = _text.text.trim();
    if (transcript.isEmpty) return;
    setState(() => _busy = true);
    try {
      final words = transcript.split(RegExp(r'\s+')).length;
      final result = await context.read<ApiService>().evaluateIeltsSpeaking(
            setId: 'journey_day_${widget.day}',
            part: widget.task.part,
            mode: 'learn',
            prompt: widget.task.prompt,
            transcript: transcript,
            durationSeconds: _seconds > 0 ? _seconds : (words / 2.2).clamp(1.0, 300.0),
          );
      AnalyticsService().track('class_mark', {'day': widget.day});
      if (!mounted) return;
      setState(() {
        _mark = result;
        _busy = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() => _busy = false);
      showApiError(context, e, context: 'class_your_turn');
    }
  }

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final t = widget.task;
    return _StepList(children: [
      StickerCard(
        backgroundColor: c.yellow,
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          PillLabel(text: t.isSpeaking ? 'SPEAK' : 'WRITE'),
          const SizedBox(height: 8),
          Text(t.prompt, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16, height: 1.4)),
          const SizedBox(height: 6),
          Text(
            t.isSpeaking
                ? 'Aim for about ${t.targetSeconds} seconds.'
                : 'Aim for at least ${t.minWords} words.',
            style: const TextStyle(fontSize: 13),
          ),
        ]),
      ),
      const SizedBox(height: 12),
      if (t.prepSeconds > 0) ...[
        Align(
          alignment: Alignment.centerLeft,
          child: OutlinedButton.icon(
            onPressed: _prepLeft > 0 ? null : _startPrep,
            icon: const Icon(Icons.timer_outlined),
            label: Text(_prepLeft > 0 ? 'Preparing: $_prepLeft s' : 'Start ${t.prepSeconds}-second preparation'),
          ),
        ),
        const SizedBox(height: 8),
      ],
      if (t.isSpeaking) ...[
        PopButton(
          label: _recording ? 'Stop (${_watch.elapsed.inSeconds} s)' : 'Record my answer',
          icon: _recording ? Icons.stop_rounded : Icons.mic_rounded,
          loading: _busy && !_recording,
          onPressed: _busy && !_recording ? null : _toggleRecord,
          fullWidth: true,
        ),
        const SizedBox(height: 8),
      ],
      TextField(
        controller: _text,
        minLines: t.isSpeaking ? 3 : 6,
        maxLines: 14,
        onChanged: (_) => setState(() {}),
        decoration: InputDecoration(
          border: const OutlineInputBorder(),
          hintText: t.isSpeaking ? 'Your words appear here after recording. You can also type them.' : 'Write here...',
        ),
      ),
      if (!t.isSpeaking) ...[
        const SizedBox(height: 4),
        Text('$_words words', style: TextStyle(color: _words >= t.minWords ? c.textPrimary : c.textSecondary, fontSize: 12)),
      ],
      const SizedBox(height: 12),
      if (t.aiMark) ...[
        FilledButton.icon(
          onPressed: _busy || _text.text.trim().isEmpty ? null : _getMark,
          icon: const Icon(Icons.grading_rounded),
          label: const Text('Get my band estimate (uses 1 daily mark)'),
        ),
        if (_mark != null) _MarkCard(result: _mark!),
        const SizedBox(height: 12),
      ],
      const Text('Check your answer', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
      for (var i = 0; i < t.checklist.length; i++)
        CheckboxListTile(
          contentPadding: EdgeInsets.zero,
          controlAffinity: ListTileControlAffinity.leading,
          value: _ticks[i],
          onChanged: (v) => setState(() => _ticks = [..._ticks]..[i] = v ?? false),
          title: Text(t.checklist[i], style: const TextStyle(height: 1.3)),
        ),
      const SizedBox(height: 8),
      if (!_showModel)
        OutlinedButton(onPressed: () => setState(() => _showModel = true), child: const Text('Show a model answer'))
      else
        StickerCard(
          backgroundColor: c.surface,
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            const Text('One good answer', style: TextStyle(fontWeight: FontWeight.w800)),
            const SizedBox(height: 4),
            Text(t.modelAnswer, style: const TextStyle(height: 1.45)),
            const SizedBox(height: 6),
            Text('Yours does not need to match. Compare the shape, not the words.',
                style: TextStyle(color: c.textSecondary, fontSize: 12)),
          ]),
        ),
    ]);
  }
}

class _MarkCard extends StatelessWidget {
  final SpeakingEvalResult result;

  const _MarkCard({required this.result});

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final r = result.report;
    return Padding(
      padding: const EdgeInsets.only(top: 10),
      child: StickerCard(
        backgroundColor: c.surface,
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          if (r.sufficientEvidence)
            Text('Band estimate: ${r.rangeLabel}', style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 18))
          else
            Text(r.reason.isEmpty ? 'Not enough speech to give a band. Try a longer answer.' : r.reason,
                style: const TextStyle(fontWeight: FontWeight.w700)),
          for (final fix in r.fixes.take(2)) ...[
            const SizedBox(height: 8),
            Text('You said: "${fix.quote}"', style: TextStyle(color: c.textSecondary)),
            Text('Better: ${fix.improved}', style: const TextStyle(fontWeight: FontWeight.w700)),
          ],
        ]),
      ),
    );
  }
}

class _RecapStep extends StatelessWidget {
  final TopicContent content;
  final int answered;
  final int total;

  const _RecapStep({required this.content, required this.answered, required this.total});

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final plan = content.classPlan;
    final complete = total == 0 || answered >= total;
    return _StepList(children: [
      Text(
        complete ? 'Class complete' : 'Almost there',
        style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 24),
      ),
      const SizedBox(height: 4),
      Text(
        complete
            ? 'Well done. This page of your book is finished.'
            : 'You answered $answered of $total practice questions. Go back to Practice to finish this class.',
        style: TextStyle(color: c.textSecondary, height: 1.4),
      ),
      if (plan != null) ...[
        const SizedBox(height: 16),
        StickerCard(
          backgroundColor: c.yellow,
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            const PillLabel(text: 'YOUR NOTEBOOK'),
            const SizedBox(height: 10),
            Text(plan.notebook.rule, style: const TextStyle(fontWeight: FontWeight.w800, height: 1.4)),
            if (plan.notebook.ruleBn.isNotEmpty) ...[
              const SizedBox(height: 8),
              Text(plan.notebook.ruleBn, style: const TextStyle(height: 1.4)),
            ],
          ]),
        ),
        if (plan.hook.isNotEmpty) ...[
          const SizedBox(height: 16),
          Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
            const Icon(Icons.arrow_forward_rounded),
            const SizedBox(width: 8),
            Expanded(child: Text(plan.hook, style: const TextStyle(fontWeight: FontWeight.w700, height: 1.4))),
          ]),
        ],
      ],
    ]);
  }
}
