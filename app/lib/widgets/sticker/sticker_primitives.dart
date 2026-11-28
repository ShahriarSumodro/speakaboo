/// Core Sticker Pop primitive components:
/// - DotBackground
/// - StickerCard
/// - PopButton
/// - PillLabel
/// - HighlightHeadline
library;

import 'dart:math' as math;
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../../theme/speakaboo_theme.dart';

/// Faint dot-grid background for Sticker Pop hub/exploratory screens.
/// Calm exam & conversation screens should NOT use DotBackground.
class DotBackground extends StatelessWidget {
  final Widget child;
  final bool enabled;

  const DotBackground({
    super.key,
    required this.child,
    this.enabled = true,
  });

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    if (!enabled) {
      return ColoredBox(color: c.background, child: child);
    }
    return CustomPaint(
      painter: _DotGridPainter(dotColor: c.dotGrid, bgColor: c.background),
      child: child,
    );
  }
}

class _DotGridPainter extends CustomPainter {
  final Color dotColor;
  final Color bgColor;

  _DotGridPainter({required this.dotColor, required this.bgColor});

  @override
  void paint(Canvas canvas, Size size) {
    canvas.drawRect(Offset.zero & size, Paint()..color = bgColor);
    final paint = Paint()..color = dotColor;
    const step = 22.0;
    for (double y = 12; y < size.height; y += step) {
      for (double x = 12; x < size.width; x += step) {
        canvas.drawCircle(Offset(x, y), 1.4, paint);
      }
    }
  }

  @override
  bool shouldRepaint(_DotGridPainter old) =>
      old.dotColor != dotColor || old.bgColor != bgColor;
}

/// Neo-brutalist sticker card: 2px dark outline, hard (4,5) zero-blur offset shadow,
/// radius 22, optional sticker tilt (-4 to +3 deg).
class StickerCard extends StatelessWidget {
  final Widget child;
  final Color? backgroundColor;
  final EdgeInsetsGeometry? padding;
  final VoidCallback? onTap;
  final double tiltDegrees;
  final double borderRadius;
  final bool showShadow;

  const StickerCard({
    super.key,
    required this.child,
    this.backgroundColor,
    this.padding,
    this.onTap,
    this.tiltDegrees = 0.0,
    this.borderRadius = SpeakabooTheme.radiusCard,
    this.showShadow = true,
  });

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final clampedTilt = tiltDegrees.clamp(-4.0, 3.0);

    Widget card = Container(
      padding: padding ?? const EdgeInsets.all(SpeakabooTheme.spacingMd),
      decoration: BoxDecoration(
        color: backgroundColor ?? c.surface,
        borderRadius: BorderRadius.circular(borderRadius),
        border: Border.all(color: c.outline, width: SpeakabooTheme.outlineWidth),
        boxShadow: showShadow
            ? [
                BoxShadow(
                  color: c.shadow,
                  offset: SpeakabooTheme.shadowOffset,
                  blurRadius: 0,
                  spreadRadius: 0,
                ),
              ]
            : null,
      ),
      child: child,
    );

    if (onTap != null) {
      card = Material(
        color: Colors.transparent,
        child: InkWell(
          borderRadius: BorderRadius.circular(borderRadius),
          onTap: onTap,
          child: card,
        ),
      );
    }

    if (clampedTilt != 0.0) {
      card = Transform.rotate(
        angle: clampedTilt * math.pi / 180.0,
        child: card,
      );
    }
    return card;
  }
}

enum PopButtonVariant { orange, lime, yellow, blue, surface }

/// Chunky pill button (height >= 56, 2px outline, (4,5) offset shadow).
/// Press moves smoothly into its shadow in 80ms with light haptic.
class PopButton extends StatefulWidget {
  final String label;
  final IconData? icon;
  final VoidCallback? onPressed;
  final PopButtonVariant variant;
  final bool fullWidth;
  final bool loading;

  const PopButton({
    super.key,
    required this.label,
    this.icon,
    this.onPressed,
    this.variant = PopButtonVariant.orange,
    this.fullWidth = false,
    this.loading = false,
  });

  @override
  State<PopButton> createState() => _PopButtonState();
}

class _PopButtonState extends State<PopButton> {
  bool _pressed = false;

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final reduceMotion = MediaQuery.disableAnimationsOf(context);
    final enabled = widget.onPressed != null && !widget.loading;

    late final Color fill;
    late final Color fg;
    switch (widget.variant) {
      case PopButtonVariant.orange:
        fill = c.orange;
        fg = c.onOrange; // White on orange only for bold 19px+
      case PopButtonVariant.lime:
        fill = c.lime;
        fg = c.onAccent;
      case PopButtonVariant.yellow:
        fill = c.yellow;
        fg = c.onAccent;
      case PopButtonVariant.blue:
        fill = c.blue;
        fg = c.onAccent;
      case PopButtonVariant.surface:
        fill = c.surface;
        fg = c.textPrimary;
    }

    final offset = _pressed ? SpeakabooTheme.shadowOffset : Offset.zero;
    final remainingShadow = _pressed ? Offset.zero : SpeakabooTheme.shadowOffset;

    return Semantics(
      button: true,
      enabled: enabled,
      label: widget.label,
      child: GestureDetector(
        onTapDown: enabled
            ? (_) {
                HapticFeedback.lightImpact();
                setState(() => _pressed = true);
              }
            : null,
        onTapUp: enabled
            ? (_) {
                setState(() => _pressed = false);
                widget.onPressed?.call();
              }
            : null,
        onTapCancel: () => setState(() => _pressed = false),
        child: AnimatedContainer(
          duration: reduceMotion ? Duration.zero : const Duration(milliseconds: 80),
          curve: Curves.easeOut,
          transform: Matrix4.translationValues(offset.dx, offset.dy, 0),
          constraints: const BoxConstraints(
            minHeight: SpeakabooTheme.buttonHeight,
            minWidth: SpeakabooTheme.minTapTarget,
          ),
          width: widget.fullWidth ? double.infinity : null,
          padding: const EdgeInsets.symmetric(
            horizontal: SpeakabooTheme.spacingLg,
            vertical: SpeakabooTheme.spacing12,
          ),
          decoration: BoxDecoration(
            color: enabled ? fill : fill.withValues(alpha: 0.55),
            borderRadius: BorderRadius.circular(SpeakabooTheme.radiusFull),
            border: Border.all(color: c.outline, width: SpeakabooTheme.outlineWidth),
            boxShadow: [
              BoxShadow(
                color: c.shadow,
                offset: remainingShadow,
                blurRadius: 0,
                spreadRadius: 0,
              ),
            ],
          ),
          child: Row(
            mainAxisSize: widget.fullWidth ? MainAxisSize.max : MainAxisSize.min,
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              if (widget.loading) ...[
                SizedBox(
                  width: 20,
                  height: 20,
                  child: CircularProgressIndicator(strokeWidth: 2.5, color: fg),
                ),
                const SizedBox(width: SpeakabooTheme.spacingSm),
              ] else if (widget.icon != null) ...[
                Icon(widget.icon, color: fg, size: 22),
                const SizedBox(width: SpeakabooTheme.spacingSm),
              ],
              Flexible(
                child: Text(
                  widget.label,
                  overflow: TextOverflow.ellipsis,
                  style: SpeakabooTheme.displayStyle(
                    color: fg,
                    size: 19.0,
                    weight: FontWeight.w800,
                    height: 1.1,
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

/// Chunky rounded sticker pill label (for greetings, status badges, honest AI tags).
class PillLabel extends StatelessWidget {
  final String text;
  final IconData? icon;
  final Color? backgroundColor;
  final Color? textColor;
  final double tiltDegrees;

  const PillLabel({
    super.key,
    required this.text,
    this.icon,
    this.backgroundColor,
    this.textColor,
    this.tiltDegrees = 0.0,
  });

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final bg = backgroundColor ?? c.yellow;
    final fg = textColor ?? c.onAccent;
    final clampedTilt = tiltDegrees.clamp(-4.0, 3.0);

    Widget pill = Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(SpeakabooTheme.radiusFull),
        border: Border.all(color: c.outline, width: SpeakabooTheme.outlineWidth),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (icon != null) ...[
            Icon(icon, size: 15, color: fg),
            const SizedBox(width: 6),
          ],
          Flexible(
            child: Text(
              text,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: SpeakabooTheme.bodyStyle(
                color: fg,
                size: SpeakabooTheme.labelSize,
                weight: FontWeight.w800,
                height: 1.2,
              ),
            ),
          ),
        ],
      ),
    );

    if (clampedTilt != 0.0) {
      pill = Transform.rotate(
        angle: clampedTilt * math.pi / 180.0,
        child: pill,
      );
    }
    return pill;
  }
}

/// Giant friendly headline with one orange underlined focus word that draws once.
class HighlightHeadline extends StatefulWidget {
  final String prefix;
  final String highlighted;
  final String suffix;
  final double fontSize;
  final TextAlign textAlign;

  const HighlightHeadline({
    super.key,
    required this.prefix,
    required this.highlighted,
    this.suffix = '',
    this.fontSize = SpeakabooTheme.titleSize,
    this.textAlign = TextAlign.start,
  });

  @override
  State<HighlightHeadline> createState() => _HighlightHeadlineState();
}

class _HighlightHeadlineState extends State<HighlightHeadline>
    with SingleTickerProviderStateMixin {
  late final AnimationController _underlineCtrl;

  @override
  void initState() {
    super.initState();
    _underlineCtrl = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 520),
    )..forward();
  }

  @override
  void dispose() {
    _underlineCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final reduceMotion = MediaQuery.disableAnimationsOf(context);
    final style = SpeakabooTheme.displayStyle(
      color: c.textPrimary,
      size: widget.fontSize,
      weight: FontWeight.w800,
      height: 1.05,
    );

    return AnimatedBuilder(
      animation: _underlineCtrl,
      builder: (context, _) {
        final progress = reduceMotion ? 1.0 : Curves.easeOutCubic.transform(_underlineCtrl.value);
        return Text.rich(
          TextSpan(
            style: style,
            children: [
              if (widget.prefix.isNotEmpty) TextSpan(text: widget.prefix),
              WidgetSpan(
                alignment: PlaceholderAlignment.baseline,
                baseline: TextBaseline.alphabetic,
                child: IntrinsicWidth(
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Text(
                        widget.highlighted,
                        style: style.copyWith(color: c.orange),
                      ),
                      const SizedBox(height: 2),
                      Align(
                        alignment: Alignment.centerLeft,
                        child: FractionallySizedBox(
                          widthFactor: progress.clamp(0.05, 1.0),
                          child: Container(
                            height: 5,
                            decoration: BoxDecoration(
                              color: c.orange,
                              borderRadius: BorderRadius.circular(99),
                            ),
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
              if (widget.suffix.isNotEmpty) TextSpan(text: widget.suffix),
            ],
          ),
          textAlign: widget.textAlign,
        );
      },
    );
  }
}
