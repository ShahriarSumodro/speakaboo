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
import '../services/api_service.dart';
import '../theme/speakaboo_theme.dart';
import '../widgets/friendly_error.dart';
import '../widgets/sticker/sticker.dart';
import 'ielts_speaking_screen.dart';
import 'settings_screen.dart';
import 'topic_screen.dart';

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
  NextUp? _next;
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
      NextUp? next;
      String? courseId;
      try {
        progress = await api.getProgress(auth.userId);
      } on ApiException catch (e) {
        debugPrint('[Today] progress unavailable: $e');
      }
      if (courses.isNotEmpty) {
        courseId = courses.first['id'] as String;
        try {
          next = await api.getCourseNextUp(courseId);
        } on ApiException catch (e) {
          debugPrint('[Today] next-up unavailable: $e');
        }
      }
      if (!mounted) return;
      setState(() {
        _progress = progress;
        _next = next;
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

  Future<void> _openLesson() async {
    final next = _next;
    final courseId = _courseId;
    if (next == null || courseId == null) {
      widget.onNavigateTab?.call(1);
      return;
    }
    await Navigator.push(
      context,
      MaterialPageRoute(builder: (_) => TopicScreen(courseId: courseId, topicId: next.topic.id)),
    );
    if (mounted) _load();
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
          child: _error != null && _next == null && _progress == null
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
                      if (_loading && _next == null)
                        const Padding(
                          padding: EdgeInsets.symmetric(vertical: 48),
                          child: Center(child: CircularProgressIndicator()),
                        )
                      else
                        _LessonCard(next: _next, onStart: _openLesson),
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

class _LessonCard extends StatelessWidget {
  final NextUp? next;
  final VoidCallback onStart;

  const _LessonCard({required this.next, required this.onStart});

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final n = next;
    return StickerCard(
      backgroundColor: c.yellow,
      padding: const EdgeInsets.all(20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const PillLabel(text: "TODAY'S LESSON"),
          const SizedBox(height: 12),
          Text(
            n?.topic.title ?? 'Pick your first lesson',
            style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 24, height: 1.15),
          ),
          const SizedBox(height: 6),
          Text(
            n == null
                ? 'Open the Learn tab to see every lesson in order.'
                : '${n.reason} · about ${n.topic.estimatedMinutes} min',
            style: const TextStyle(fontSize: 14, height: 1.35),
          ),
          const SizedBox(height: 16),
          PopButton(label: n == null ? 'Open Learn' : 'Start lesson', icon: Icons.play_arrow_rounded, onPressed: onStart, fullWidth: true),
        ],
      ),
    );
  }
}
