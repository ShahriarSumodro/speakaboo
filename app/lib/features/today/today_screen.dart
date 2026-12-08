/// Today tab: one clear thing to do now.
///
/// The home of the IELTS journey: one card that starts or continues today's class (a 90-day course
/// read like a book). Free practice lives in the Practice tab.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../data/models/journey_models.dart';
import '../../data/models/learning_models.dart';
import '../../core/state/auth_provider.dart';
import '../../core/services/analytics_service.dart';
import '../../core/api/api_service.dart';
import '../../core/services/notification_service.dart';
import '../../core/theme/speakaboo_theme.dart';
import '../../ui/friendly_error.dart';
import '../../ui/kit/kit.dart';
import '../paywall/pass_paywall.dart';
import '../journey/journey_screen.dart';
import '../settings/settings_screen.dart';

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
  /// Switches the bottom tab (0 Today, 1 Journey, 2 Practice, 3 Me).
  final ValueChanged<int>? onNavigateTab;

  const TodayScreen({super.key, this.onNavigateTab});

  @override
  State<TodayScreen> createState() => _TodayScreenState();
}

class _TodayScreenState extends State<TodayScreen> {
  LearningProgress? _progress;
  JourneyOverview? _journey;
  Object? _journeyError;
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
      LearningProgress? progress;
      var dueWords = 0;
      JourneyOverview? journey;
      Object? journeyError;
      try {
        journey = await api.getJourney(kJourneyCourseId);
      } catch (e) {
        debugPrint('[Today] journey unavailable: $e');
        journeyError = e;
      }
      try {
        progress = await api.getProgress(auth.userId);
      } on ApiException catch (e) {
        debugPrint('[Today] progress unavailable: $e');
      }
      if (auth.userId.isNotEmpty) {
        try {
          dueWords = (await api.getDueVocabulary(auth.userId)).length;
        } on ApiException catch (e) {
          debugPrint('[Today] due words unavailable: $e');
        }
      }
      AnalyticsService().track('app_open', {'classes_done': journey?.doneCount ?? 0});
      AnalyticsService().flush();
      final profile = auth.profile;
      try {
        await NotificationService.reschedule(
          dueWords: dueWords,
          streak: progress?.streakDays ?? 0,
          daysToExam: daysUntilExam(profile?.examDate ?? ''),
        );
      } catch (e) {
        debugPrint('[Today] could not plan reminders: $e');
      }
      if (!mounted) return;
      setState(() {
        _progress = progress;
        _journey = journey;
        _journeyError = journeyError;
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

  Future<void> _openDay(JourneyDay day) async {
    await openJourneyDay(context, kJourneyCourseId, day);
    if (mounted) _load();
  }

  /// The whole journey is the Journey tab.
  void _openJourney() => widget.onNavigateTab?.call(1);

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
          child: _error != null && _journey == null && _progress == null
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
                      if (_loading && _journey == null)
                        const Padding(
                          padding: EdgeInsets.symmetric(vertical: 48),
                          child: Center(child: CircularProgressIndicator()),
                        )
                      else
                        _JourneyHomeCard(
                          journey: _journey,
                          error: _journeyError,
                          onRetry: _load,
                          onOpenDay: _openDay,
                          onOpenJourney: _openJourney,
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

class _JourneyHomeCard extends StatelessWidget {
  final JourneyOverview? journey;
  final Object? error;
  final VoidCallback onRetry;
  final ValueChanged<JourneyDay> onOpenDay;
  final VoidCallback onOpenJourney;

  const _JourneyHomeCard({
    required this.journey,
    required this.error,
    required this.onRetry,
    required this.onOpenDay,
    required this.onOpenJourney,
  });

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final j = journey;
    if (j == null) {
      return StickerCard(
        backgroundColor: c.yellow,
        padding: const EdgeInsets.all(20),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          const PillLabel(text: 'YOUR IELTS JOURNEY'),
          const SizedBox(height: 12),
          Text(error == null ? 'Your journey is loading' : friendlyMessage(error!, context: 'Today journey'),
              style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 18)),
          const SizedBox(height: 12),
          PopButton(label: 'Try again', icon: Icons.refresh_rounded, onPressed: onRetry),
        ]),
      );
    }

    final next = j.nextClass;
    final nextDay = j.nextDay;
    final part = nextDay == null ? null : j.partForDay(nextDay);
    final chapter = nextDay == null ? null : j.chapterForDay(nextDay);
    final String pill;
    final String headline;
    final String detail;
    Widget action;

    if (j.notStarted && next != null) {
      pill = 'YOUR IELTS JOURNEY';
      headline = 'Start your IELTS journey';
      detail = '${j.totalDays} days, one class a day, like reading a book. '
          'Part 1 (${j.freeDays} days) is free.\nDay 1: ${next.title} · ${next.minutes} min';
      action = PopButton(label: 'Start Day 1', icon: Icons.play_arrow_rounded, onPressed: () => onOpenDay(next), fullWidth: true);
    } else if (next != null && next.locked) {
      pill = 'PART 1 COMPLETE';
      headline = 'You finished Part 1. Ready for Part 2?';
      detail = 'Day ${next.day} onwards is part of the IELTS Pass, which unlocks the whole journey.';
      action = PopButton(
        label: 'See the IELTS Pass',
        icon: Icons.workspace_premium_rounded,
        onPressed: () => showPassPaywall(context, reason: 'Continue your journey from Day ${next.day}.'),
        fullWidth: true,
      );
    } else if (next != null) {
      pill = 'DAY ${next.day} OF ${j.totalDays}';
      headline = next.title;
      detail = [
        if (part != null) 'Part ${part.number}: ${part.title}',
        if (chapter != null) chapter.title,
        '${next.minutes} min',
      ].join(' · ');
      action = PopButton(label: 'Continue: Day ${next.day}', icon: Icons.play_arrow_rounded, onPressed: () => onOpenDay(next), fullWidth: true);
    } else if (nextDay != null) {
      pill = 'DAY $nextDay OF ${j.totalDays}';
      headline = 'Day $nextDay is coming soon';
      detail = 'You are up to date. Review your notebook while the next class is being written.';
      action = PopButton(label: 'Open my notebook', icon: Icons.bookmarks_outlined, onPressed: () => showNotebook(context, j), fullWidth: true);
    } else {
      pill = 'BOOK COMPLETE';
      headline = 'You finished the whole journey';
      detail = 'Every class is done. Your notebook is your summary of the book.';
      action = PopButton(label: 'Open my notebook', icon: Icons.bookmarks_outlined, onPressed: () => showNotebook(context, j), fullWidth: true);
    }

    return StickerCard(
      backgroundColor: c.yellow,
      padding: const EdgeInsets.all(20),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          PillLabel(text: pill),
          const Spacer(),
          Text('${j.doneCount}/${j.totalDays}', style: const TextStyle(fontWeight: FontWeight.w800)),
        ]),
        const SizedBox(height: 10),
        LinearProgressIndicator(
          value: j.totalDays == 0 ? 0 : j.doneCount / j.totalDays,
          minHeight: 8,
          borderRadius: BorderRadius.circular(4),
        ),
        const SizedBox(height: 12),
        Text(headline, style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 24, height: 1.15)),
        const SizedBox(height: 6),
        Text(detail, style: const TextStyle(fontSize: 13.5, height: 1.4)),
        const SizedBox(height: 16),
        action,
        const SizedBox(height: 8),
        Wrap(
          alignment: WrapAlignment.spaceBetween,
          spacing: 8,
          children: [
            TextButton.icon(onPressed: onOpenJourney, icon: const Icon(Icons.route_rounded), label: const Text('Whole journey')),
            TextButton.icon(
              onPressed: () => showNotebook(context, j),
              icon: const Icon(Icons.bookmarks_outlined),
              label: Text('Notebook (${j.notebook.length})'),
            ),
          ],
        ),
      ]),
    );
  }
}
