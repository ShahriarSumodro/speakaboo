/// The whole IELTS journey as a book: Parts → Chapters → one class per day, plus the learner's notebook.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/theme/speakaboo_theme.dart';
import '../../data/models/journey_models.dart';
import '../../core/api/api_service.dart';
import '../../ui/friendly_error.dart';
import '../paywall/pass_paywall.dart';
import '../../ui/kit/kit.dart';
import 'class_screen.dart';

IconData skillIcon(String skill, String kind) {
  if (kind == 'checkpoint') return Icons.emoji_events_outlined;
  if (kind == 'mixed') return Icons.shuffle_rounded;
  return switch (skill) {
    'listening' => Icons.headphones_rounded,
    'reading' => Icons.chrome_reader_mode_outlined,
    'writing' => Icons.edit_rounded,
    'speaking' => Icons.mic_rounded,
    'grammar' => Icons.spellcheck_rounded,
    'vocabulary' => Icons.abc_rounded,
    _ => Icons.explore_outlined,
  };
}

/// Opens a day: the paywall if it is locked, otherwise the class. Returns true when a class was finished.
Future<bool> openJourneyDay(BuildContext context, String courseId, JourneyDay day) async {
  if (day.locked) {
    await showPassPaywall(context, reason: 'Day ${day.day} is part of the IELTS Pass. Part 1 is free.');
    return false;
  }
  final finished = await Navigator.of(context).push<bool>(
    MaterialPageRoute(builder: (_) => ClassScreen(courseId: courseId, topicId: day.topicId)),
  );
  return finished ?? false;
}

Future<void> showNotebook(BuildContext context, JourneyOverview journey) {
  final cards = journey.notebook;
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    showDragHandle: true,
    builder: (ctx) {
      final c = ctx.colors;
      return DraggableScrollableSheet(
        expand: false,
        initialChildSize: 0.75,
        builder: (ctx, scroll) => ListView(
          controller: scroll,
          padding: const EdgeInsets.fromLTRB(20, 0, 20, 32),
          children: [
            const Text('My notebook', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 22)),
            const SizedBox(height: 4),
            Text(
              cards.isEmpty
                  ? 'Finish a class to add your first card. By Day ${journey.totalDays} this is your own summary of the whole book.'
                  : '${cards.length} of ${journey.totalDays} cards. One card for every class you finish.',
              style: TextStyle(color: c.textSecondary, height: 1.4),
            ),
            const SizedBox(height: 12),
            for (final (day, card) in cards)
              Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: StickerCard(
                  backgroundColor: c.surface,
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Text('Day $day', style: TextStyle(color: c.textSecondary, fontWeight: FontWeight.w700, fontSize: 12)),
                    const SizedBox(height: 4),
                    Text(card.rule, style: const TextStyle(fontWeight: FontWeight.w700, height: 1.4)),
                    if (card.ruleBn.isNotEmpty) ...[
                      const SizedBox(height: 6),
                      Text(card.ruleBn, style: TextStyle(color: c.textSecondary, height: 1.4)),
                    ],
                  ]),
                ),
              ),
          ],
        ),
      );
    },
  );
}

class JourneyScreen extends StatefulWidget {
  final String courseId;

  const JourneyScreen({super.key, this.courseId = kJourneyCourseId});

  @override
  State<JourneyScreen> createState() => _JourneyScreenState();
}

class _JourneyScreenState extends State<JourneyScreen> {
  JourneyOverview? _journey;
  Object? _error;
  bool _loading = true;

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
      final journey = await context.read<ApiService>().getJourney(widget.courseId);
      if (!mounted) return;
      setState(() {
        _journey = journey;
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

  Future<void> _open(JourneyDay day) async {
    await openJourneyDay(context, widget.courseId, day);
    if (mounted) _load();
  }

  @override
  Widget build(BuildContext context) {
    final j = _journey;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Your IELTS Journey'),
        actions: [
          if (j != null)
            IconButton(
              tooltip: 'My notebook',
              icon: const Icon(Icons.bookmarks_outlined),
              onPressed: () => showNotebook(context, j),
            ),
        ],
      ),
      body: _loading && j == null
          ? const Center(child: CircularProgressIndicator())
          : _error != null && j == null
              ? FriendlyError(error: _error!, onRetry: _load, context: 'journey_screen')
              : RefreshIndicator(
                  onRefresh: _load,
                  child: ListView(
                    padding: const EdgeInsets.fromLTRB(16, 8, 16, 32),
                    children: [
                      _BookHeader(journey: j!),
                      const SizedBox(height: 16),
                      for (final part in j.parts) ...[
                        _PartHeader(part: part),
                        for (final chapter in part.chapters)
                          _ChapterBlock(journey: j, chapter: chapter, onOpen: _open),
                        const SizedBox(height: 8),
                      ],
                    ],
                  ),
                ),
    );
  }
}

class _BookHeader extends StatelessWidget {
  final JourneyOverview journey;

  const _BookHeader({required this.journey});

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final page = journey.nextDay ?? journey.totalDays;
    return StickerCard(
      backgroundColor: c.yellow,
      padding: const EdgeInsets.all(18),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text('Day $page of ${journey.totalDays}', style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 22)),
        const SizedBox(height: 6),
        LinearProgressIndicator(
          value: journey.totalDays == 0 ? 0 : journey.doneCount / journey.totalDays,
          minHeight: 8,
          borderRadius: BorderRadius.circular(4),
        ),
        const SizedBox(height: 6),
        Text('${journey.doneCount} classes finished · ${journey.notebook.length} notebook cards'),
        if (!journey.hasPass) ...[
          const SizedBox(height: 4),
          Text('Part 1 (Days 1-${journey.freeDays}) is free.', style: const TextStyle(fontSize: 12.5)),
        ],
      ]),
    );
  }
}

class _PartHeader extends StatelessWidget {
  final JourneyPart part;

  const _PartHeader({required this.part});

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.fromLTRB(2, 8, 2, 8),
        child: Row(children: [
          PillLabel(text: 'PART ${part.number}'),
          const SizedBox(width: 10),
          Expanded(child: Text(part.title, style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 18))),
        ]),
      );
}

class _ChapterBlock extends StatelessWidget {
  final JourneyOverview journey;
  final JourneyChapter chapter;
  final ValueChanged<JourneyDay> onOpen;

  const _ChapterBlock({required this.journey, required this.chapter, required this.onOpen});

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final written = [
      for (var d = chapter.firstDay; d <= chapter.lastDay; d++)
        if (journey.dayFor(d) != null) journey.dayFor(d)!,
    ];
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: StickerCard(
        backgroundColor: c.surface,
        padding: const EdgeInsets.fromLTRB(14, 12, 14, 8),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Expanded(child: Text(chapter.title, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16))),
            Text('Days ${chapter.firstDay}-${chapter.lastDay}', style: TextStyle(color: c.textSecondary, fontSize: 12)),
          ]),
          const SizedBox(height: 6),
          if (written.isEmpty)
            Padding(
              padding: const EdgeInsets.only(bottom: 6),
              child: Text('Coming soon', style: TextStyle(color: c.textSecondary)),
            )
          else
            for (final day in written)
              _DayTile(day: day, isNext: day.day == journey.nextDay, onTap: () => onOpen(day)),
        ]),
      ),
    );
  }
}

class _DayTile extends StatelessWidget {
  final JourneyDay day;
  final bool isNext;
  final VoidCallback onTap;

  const _DayTile({required this.day, required this.isNext, required this.onTap});

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final trailing = day.done
        ? Icon(Icons.check_circle_rounded, color: c.lime)
        : day.locked
            ? const Icon(Icons.lock_outline_rounded)
            : isNext
                ? const PillLabel(text: 'NEXT')
                : const Icon(Icons.chevron_right_rounded);
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(8),
      child: ConstrainedBox(
        constraints: const BoxConstraints(minHeight: 52),
        child: Row(children: [
          SizedBox(
            width: 44,
            child: Text('${day.day}', style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 18)),
          ),
          Icon(skillIcon(day.skill, day.kind), size: 20, color: c.textSecondary),
          const SizedBox(width: 10),
          Expanded(
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, mainAxisAlignment: MainAxisAlignment.center, children: [
              Text(day.title, style: TextStyle(fontWeight: isNext ? FontWeight.w800 : FontWeight.w600)),
              Text('${day.minutes} min', style: TextStyle(color: c.textSecondary, fontSize: 12)),
            ]),
          ),
          trailing,
        ]),
      ),
    );
  }
}
