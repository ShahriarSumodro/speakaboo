/// Today tab: one clear thing to do now.
///
/// Answers "what should I do today?" with a single primary card (the next lesson), then a short
/// progress strip. Everything else lives in Learn and Practice.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/course_models.dart';
import '../models/learning_models.dart';
import '../providers/auth_provider.dart';
import '../services/analytics_service.dart';
import '../services/api_service.dart';
import '../services/notification_service.dart';
import '../theme/speakaboo_theme.dart';
import '../widgets/friendly_error.dart';
import '../widgets/sticker/sticker.dart';
import 'ielts_speaking_screen.dart';
import 'ielts_writing_screen.dart';
import 'settings_screen.dart';
import 'topic_screen.dart';
import 'vocabulary_screen.dart';

/// Whole days from today (Asia/Dhaka, UTC+6) to [examDate] (`YYYY-MM-DD`); null if unset/invalid/past.
int? daysUntilExam(String examDate, {DateTime? nowUtc}) {
  final parsed = DateTime.tryParse(examDate.trim());
  if (parsed == null) return null;
  final now = (nowUtc ?? DateTime.now().toUtc()).add(const Duration(hours: 6));
  final today = DateTime.utc(now.year, now.month, now.day);
  final exam = DateTime.utc(parsed.year, parsed.month, parsed.day);
  final days = exam.difference(today).inDays;
  return days < 0 ? null : days;
}

class TodayScreen extends StatefulWidget {
  /// Switches the bottom tab (0 Today, 1 Learn, 2 Practice, 3 Me).
  final ValueChanged<int>? onNavigateTab;

  const TodayScreen({super.key, this.onNavigateTab});

  @override
  State<TodayScreen> createState() => _TodayScreenState();
}

class _TodayScreenState extends State<TodayScreen> {
  LearningProgress? _progress;
  DailyPlan? _plan;
  String? _courseId;
  Object? _error;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _load());
  }

  Future<void> _load() async {
    if (!mounted) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    final api = context.read<ApiService>();
    final auth = context.read<AuthProvider>();
    try {
      final courses = await api.listCourses();
      LearningProgress? progress;
      DailyPlan? plan;
      String? courseId;
      try {
        progress = await api.getProgress(auth.userId);
      } on ApiException catch (e) {
        debugPrint('[Today] progress unavailable: $e');
      }
      if (courses.isNotEmpty) {
        courseId = courses.first['id'] as String;
        try {
          plan = await api.getDailyPlan(courseId);
        } on ApiException catch (e) {
          debugPrint('[Today] daily plan unavailable: $e');
        }
      }
      AnalyticsService().track('app_open', {'steps_done': plan?.doneCount ?? 0});
      AnalyticsService().flush();
      final profile = auth.profile;
      try {
        await NotificationService.reschedule(
          dueWords: plan?.dueVocabCount ?? 0,
          streak: progress?.streakDays ?? 0,
          daysToExam: daysUntilExam(profile?.examDate ?? ''),
        );
      } catch (e) {
        debugPrint('[Today] could not plan reminders: $e');
      }
      if (!mounted) return;
      setState(() {
        _progress = progress;
        _plan = plan;
        _courseId = courseId;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = e;
        _loading = false;
      });
    }
  }

  Future<void> _openStep(DailyStep step) async {
    if (step.locked) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Finish the earlier steps first.')),
      );
      return;
    }
    Widget? page;
    final target = step.target;
    if (target == 'vocabulary') {
      page = const VocabularyScreen();
    } else if (target.startsWith('topic:') && _courseId != null) {
      page = TopicScreen(courseId: _courseId!, topicId: target.substring(6));
    } else if (target == 'speaking') {
      page = const IeltsSpeakingScreen();
    } else if (target == 'writing') {
      page = const IeltsWritingScreen();
    } else if (target == 'reflect') {
      await _showReflection();
      return;
    } else {
      widget.onNavigateTab?.call(1);
      return;
    }
    await Navigator.push(context, MaterialPageRoute(builder: (_) => page!));
    if (mounted) _load();
  }

  Future<void> _showReflection() async {
    final plan = _plan;
    if (plan == null) return;
    await showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      builder: (ctx) => Padding(
        padding: const EdgeInsets.fromLTRB(24, 8, 24, 32),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              plan.allDone ? 'Great work today' : '${plan.doneCount} of ${plan.total} steps done',
              style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 22),
            ),
            const SizedBox(height: 12),
            for (final s in plan.steps.where((s) => s.id != 'reflect'))
              Padding(
                padding: const EdgeInsets.only(bottom: 6),
                child: Row(children: [
                  Icon(s.done ? Icons.check_circle_rounded : Icons.radio_button_unchecked_rounded,
                      size: 20, color: s.done ? ctx.colors.lime : ctx.colors.textSecondary),
                  const SizedBox(width: 10),
                  Expanded(child: Text('${s.title}: ${s.detail}')),
                ]),
              ),
            const SizedBox(height: 12),
            Text(
              plan.allDone
                  ? 'Come back tomorrow: your spaced review and next lesson will be ready.'
                  : 'Finish the open steps to complete today and protect your streak.',
              style: TextStyle(color: ctx.colors.textSecondary, height: 1.4),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final profile = context.watch<AuthProvider>().profile;
    final name = (profile?.displayName ?? '').trim();
    final days = daysUntilExam(profile?.examDate ?? '');
    final streak = _progress?.streakDays ?? 0;

    return Scaffold(
      body: DotBackground(
        child: SafeArea(
          child: _error != null && _plan == null && _progress == null
              ? FriendlyError(error: _error!, onRetry: _load, context: 'Today')
              : RefreshIndicator(
                  onRefresh: _load,
                  color: c.orange,
                  child: ListView(
                    padding: const EdgeInsets.fromLTRB(
                      SpeakabooTheme.screenPadding,
                      SpeakabooTheme.spacingMd,
                      SpeakabooTheme.screenPadding,
                      SpeakabooTheme.spacingXl,
                    ),
                    children: [
                      StickerHeader(
                        pillText: name.isEmpty || name == 'Learner' ? 'Welcome back' : 'Hello, $name',
                        title: 'Today',
                        trailing: IconButton(
                          tooltip: 'Settings',
                          icon: const Icon(Icons.settings_outlined),
                          onPressed: () => Navigator.push(
                            context,
                            MaterialPageRoute(builder: (_) => const SettingsScreen()),
                          ),
                        ),
                      ),
                      const SizedBox(height: SpeakabooTheme.spacingMd),
                      _StatusStrip(streak: streak, daysToExam: days, targetBand: profile?.targetBand),
                      const SizedBox(height: SpeakabooTheme.spacingLg),
                      if (_loading && _plan == null)
                        const Padding(
                          padding: EdgeInsets.symmetric(vertical: 48),
                          child: Center(child: CircularProgressIndicator()),
                        )
                      else
                        _DailyLoopCard(plan: _plan, onStep: _openStep, onOpenLearn: () => widget.onNavigateTab?.call(1)),
                      const SizedBox(height: SpeakabooTheme.spacingLg),
                      StickerCard(
                        backgroundColor: c.surface,
                        onTap: () => Navigator.push(
                          context,
                          MaterialPageRoute(builder: (_) => const IeltsSpeakingScreen()),
                        ),
                        child: Row(
                          children: [
                            Icon(Icons.mic_rounded, color: c.orange, size: 30),
                            const SizedBox(width: 12),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  const Text('Quick speaking check',
                                      style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
                                  const SizedBox(height: 2),
                                  Text('Answer one question, get a band estimate and one fix.',
                                      style: TextStyle(color: c.textSecondary, fontSize: 13)),
                                ],
                              ),
                            ),
                            const Icon(Icons.chevron_right_rounded),
                          ],
                        ),
                      ),
                      const SizedBox(height: SpeakabooTheme.spacingMd),
                      Center(
                        child: TextButton(
                          onPressed: () => widget.onNavigateTab?.call(2),
                          child: const Text('More practice'),
                        ),
                      ),
                    ],
                  ),
                ),
        ),
      ),
    );
  }
}

class _StatusStrip extends StatelessWidget {
  final int streak;
  final int? daysToExam;
  final double? targetBand;

  const _StatusStrip({required this.streak, required this.daysToExam, required this.targetBand});

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final chips = <Widget>[
      PillLabel(
        icon: Icons.local_fire_department_rounded,
        text: streak == 0 ? 'Start your streak' : '$streak-day streak',
        backgroundColor: streak == 0 ? c.surface : c.yellow,
      ),
      if (daysToExam != null)
        PillLabel(
          icon: Icons.event_rounded,
          text: daysToExam == 0 ? 'Exam is today' : '$daysToExam days to your exam',
          backgroundColor: c.surface,
        ),
      if (targetBand != null)
        PillLabel(
          icon: Icons.flag_rounded,
          text: 'Target ${targetBand!.toStringAsFixed(1)}',
          backgroundColor: c.surface,
        ),
    ];
    return Wrap(spacing: 8, runSpacing: 8, children: chips);
  }
}

class _DailyLoopCard extends StatelessWidget {
  final DailyPlan? plan;
  final ValueChanged<DailyStep> onStep;
  final VoidCallback onOpenLearn;

  const _DailyLoopCard({required this.plan, required this.onStep, required this.onOpenLearn});

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final p = plan;
    if (p == null) {
      return StickerCard(
        backgroundColor: c.yellow,
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const PillLabel(text: "TODAY'S LESSON"),
            const SizedBox(height: 12),
            const Text('Pick your first lesson',
                style: TextStyle(fontWeight: FontWeight.w900, fontSize: 24, height: 1.15)),
            const SizedBox(height: 6),
            const Text('Open the Learn tab to see every lesson in order.'),
            const SizedBox(height: 16),
            PopButton(label: 'Open Learn', icon: Icons.menu_book_rounded, onPressed: onOpenLearn, fullWidth: true),
          ],
        ),
      );
    }
    return StickerCard(
      backgroundColor: c.yellow,
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(children: [
            const PillLabel(text: "TODAY'S PLAN"),
            const Spacer(),
            Text('${p.doneCount} of ${p.total}', style: const TextStyle(fontWeight: FontWeight.w800)),
          ]),
          const SizedBox(height: 10),
          LinearProgressIndicator(
            value: p.total == 0 ? 0 : p.doneCount / p.total,
            minHeight: 8,
            borderRadius: BorderRadius.circular(4),
          ),
          if (p.reason.isNotEmpty) ...[
            const SizedBox(height: 10),
            Text(p.reason, style: const TextStyle(fontSize: 13.5, height: 1.35)),
          ],
          const SizedBox(height: 8),
          for (final step in p.steps) _StepRow(step: step, onTap: () => onStep(step)),
        ],
      ),
    );
  }
}

class _StepRow extends StatelessWidget {
  final DailyStep step;
  final VoidCallback onTap;

  const _StepRow({required this.step, required this.onTap});

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final muted = step.locked ? c.textSecondary : c.textPrimary;
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(8),
      child: ConstrainedBox(
        constraints: const BoxConstraints(minHeight: 48),
        child: Row(
          children: [
            Icon(
              step.done
                  ? Icons.check_circle_rounded
                  : step.locked
                      ? Icons.lock_outline_rounded
                      : Icons.radio_button_unchecked_rounded,
              color: step.done ? c.textPrimary : muted,
              size: 24,
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Text(step.title,
                      style: TextStyle(
                        fontWeight: FontWeight.w800,
                        fontSize: 15,
                        color: muted,
                        decoration: step.done ? TextDecoration.lineThrough : null,
                      )),
                  Text(step.detail, style: TextStyle(fontSize: 12.5, color: c.textSecondary)),
                ],
              ),
            ),
            if (!step.done && !step.locked) const Icon(Icons.chevron_right_rounded),
          ],
        ),
      ),
    );
  }
}
