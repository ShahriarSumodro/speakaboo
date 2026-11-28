/// Sticker Pop stage, stat stickers, and topic ticker:
/// - CharacterStage
/// - StatSticker
/// - TopicTicker
library;

import 'dart:async';
import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../../theme/speakaboo_theme.dart';
import '../playful/playful_character.dart';
import 'sticker_primitives.dart';

/// Lime (#D4F03C) character stage card (radius 32, 2px outline, (4,5) shadow)
/// with floating stat/mood stickers and animated character presence.
class CharacterStage extends StatefulWidget {
  final String characterId;
  final CharacterMood mood;
  final String? badgeText;
  final List<Widget> stickers;
  final double characterSize;
  final VoidCallback? onCharacterTap;

  const CharacterStage({
    super.key,
    required this.characterId,
    this.mood = CharacterMood.idle,
    this.badgeText,
    this.stickers = const [],
    this.characterSize = 132,
    this.onCharacterTap,
  });

  @override
  State<CharacterStage> createState() => _CharacterStageState();
}

class _CharacterStageState extends State<CharacterStage>
    with SingleTickerProviderStateMixin {
  late final AnimationController _floatCtrl;

  @override
  void initState() {
    super.initState();
    _floatCtrl = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 2800),
    )..repeat(reverse: true);
  }

  @override
  void dispose() {
    _floatCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final reduceMotion = MediaQuery.disableAnimationsOf(context);

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(SpeakabooTheme.spacingMd),
      decoration: BoxDecoration(
        color: c.lime,
        borderRadius: BorderRadius.circular(SpeakabooTheme.radiusStage),
        border: Border.all(color: c.outline, width: SpeakabooTheme.outlineWidth),
        boxShadow: [
          BoxShadow(
            color: c.shadow,
            offset: SpeakabooTheme.shadowOffset,
            blurRadius: 0,
          ),
        ],
      ),
      child: Column(
        children: [
          if (widget.badgeText != null)
            Align(
              alignment: Alignment.centerLeft,
              child: PillLabel(
                text: widget.badgeText!,
                backgroundColor: c.surface,
                textColor: c.textPrimary,
                tiltDegrees: -2.0,
              ),
            ),
          const SizedBox(height: SpeakabooTheme.spacingSm),
          GestureDetector(
            onTap: widget.onCharacterTap,
            child: AnimatedBuilder(
              animation: _floatCtrl,
              builder: (context, child) {
                final dy = reduceMotion ? 0.0 : (_floatCtrl.value - 0.5) * 8.0; // ±4px float
                return Transform.translate(offset: Offset(0, dy), child: child);
              },
              child: PlayfulCharacter(
                characterId: widget.characterId,
                mood: widget.mood,
                size: widget.characterSize,
                backdropColor: c.yellow,
              ),
            ),
          ),
          if (widget.stickers.isNotEmpty) ...[
            const SizedBox(height: SpeakabooTheme.spacing12),
            Wrap(
              spacing: SpeakabooTheme.spacingSm,
              runSpacing: SpeakabooTheme.spacingSm,
              alignment: WrapAlignment.center,
              children: widget.stickers,
            ),
          ],
        ],
      ),
    );
  }
}

/// Tilted stat sticker that animates/counts up numeric values cleanly.
class StatSticker extends StatelessWidget {
  final String label;
  final num value;
  final String suffix;
  final IconData icon;
  final Color? backgroundColor;
  final Color? textColor;
  final double tiltDegrees;

  const StatSticker({
    super.key,
    required this.label,
    required this.value,
    this.suffix = '',
    required this.icon,
    this.backgroundColor,
    this.textColor,
    this.tiltDegrees = -2.0,
  });

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final reduceMotion = MediaQuery.disableAnimationsOf(context);
    final bg = backgroundColor ?? c.yellow;
    final fg = textColor ?? (bg.computeLuminance() < 0.35 ? c.textPrimary : c.onAccent);
    final clampedTilt = tiltDegrees.clamp(-4.0, 3.0);

    return Transform.rotate(
      angle: clampedTilt * math.pi / 180.0,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
        decoration: BoxDecoration(
          color: bg,
          borderRadius: BorderRadius.circular(SpeakabooTheme.radiusCard),
          border: Border.all(color: c.outline, width: SpeakabooTheme.outlineWidth),
          boxShadow: [
            BoxShadow(
              color: c.shadow,
              offset: const Offset(3, 4),
              blurRadius: 0,
            ),
          ],
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, color: fg, size: 18),
            const SizedBox(width: 6),
            TweenAnimationBuilder<double>(
              tween: Tween(begin: reduceMotion ? value.toDouble() : 0.0, end: value.toDouble()),
              duration: reduceMotion ? Duration.zero : const Duration(milliseconds: 450),
              curve: Curves.easeOutCubic,
              builder: (context, val, _) {
                final formatted = value is int ? val.round().toString() : val.toStringAsFixed(1);
                return Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(
                      '$formatted$suffix',
                      style: SpeakabooTheme.displayStyle(
                        color: fg,
                        size: 18,
                        weight: FontWeight.w800,
                        height: 1.0,
                      ),
                    ),
                    Text(
                      label,
                      style: SpeakabooTheme.bodyStyle(
                        color: fg,
                        size: 11,
                        weight: FontWeight.w700,
                        height: 1.2,
                      ),
                    ),
                  ],
                );
              },
            ),
          ],
        ),
      ),
    );
  }
}

/// High-contrast black band ticker that scrolls smoothly and pauses on touch.
class TopicTicker extends StatefulWidget {
  final List<String> items;
  final ValueChanged<String>? onItemTap;

  const TopicTicker({
    super.key,
    required this.items,
    this.onItemTap,
  });

  @override
  State<TopicTicker> createState() => _TopicTickerState();
}

class _TopicTickerState extends State<TopicTicker> {
  final ScrollController _scrollCtrl = ScrollController();
  Timer? _timer;
  bool _paused = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _startTicker());
  }

  void _startTicker() {
    _timer?.cancel();
    _timer = Timer.periodic(const Duration(milliseconds: 32), (_) {
      if (!mounted || _paused || !_scrollCtrl.hasClients) return;
      final reduceMotion = MediaQuery.disableAnimationsOf(context);
      if (reduceMotion) return;
      final max = _scrollCtrl.position.maxScrollExtent;
      if (max <= 0) return;
      final next = _scrollCtrl.offset + 0.9;
      _scrollCtrl.jumpTo(next >= max ? 0.0 : next);
    });
  }

  @override
  void dispose() {
    _timer?.cancel();
    _scrollCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    if (widget.items.isEmpty) return const SizedBox.shrink();
    final repeated = [...widget.items, ...widget.items];

    return Listener(
      onPointerDown: (_) => _paused = true,
      onPointerUp: (_) => _paused = false,
      onPointerCancel: (_) => _paused = false,
      child: Container(
        height: 44,
        decoration: BoxDecoration(
          color: c.blackBand,
          borderRadius: BorderRadius.circular(SpeakabooTheme.radiusFull),
          border: Border.all(color: c.outline, width: SpeakabooTheme.outlineWidth),
        ),
        clipBehavior: Clip.antiAlias,
        child: ListView.separated(
          controller: _scrollCtrl,
          scrollDirection: Axis.horizontal,
          padding: const EdgeInsets.symmetric(horizontal: 16),
          itemCount: repeated.length,
          separatorBuilder: (_, _) => Center(
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 10),
              child: Text(
                '•',
                style: SpeakabooTheme.displayStyle(color: c.lime, size: 16),
              ),
            ),
          ),
          itemBuilder: (context, idx) {
            final label = repeated[idx];
            return InkWell(
              onTap: widget.onItemTap == null ? null : () => widget.onItemTap!(label),
              child: Center(
                child: Text(
                  label,
                  style: SpeakabooTheme.bodyStyle(
                    color: c.onBlackBand,
                    size: 13,
                    weight: FontWeight.w700,
                    height: 1.2,
                  ),
                ),
              ),
            );
          },
        ),
      ),
    );
  }
}
