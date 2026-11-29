/// Sticker Pop chrome & controls:
/// - StickerHeader
/// - StickerBottomNav
/// - StickerInput
/// - StickerSheet
/// - StickerDialog
/// - StickerProgressBar
library;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../../theme/speakaboo_theme.dart';
import 'sticker_primitives.dart';

class StickerHeader extends StatelessWidget {
  final String title;
  final String? pillText;
  final Widget? trailing;

  const StickerHeader({
    super.key,
    required this.title,
    this.pillText,
    this.trailing,
  });

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    return Row(
      children: [
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              if (pillText != null) ...[
                PillLabel(
                  text: pillText!,
                  backgroundColor: c.lime,
                  textColor: c.onAccent,
                  tiltDegrees: -1.5,
                ),
                const SizedBox(height: SpeakabooTheme.spacingSm),
              ],
              Text(
                title,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: SpeakabooTheme.displayStyle(
                  color: c.textPrimary,
                  size: SpeakabooTheme.sectionSize,
                ),
              ),
            ],
          ),
        ),
        if (trailing != null) trailing!,
      ],
    );
  }
}

class StickerNavItem {
  final IconData icon;
  final IconData activeIcon;
  final String label;

  const StickerNavItem({
    required this.icon,
    required this.activeIcon,
    required this.label,
  });
}

class StickerBottomNav extends StatelessWidget {
  final int currentIndex;
  final ValueChanged<int> onTap;
  final List<StickerNavItem> items;

  const StickerBottomNav({
    super.key,
    required this.currentIndex,
    required this.onTap,
    required this.items,
  });

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    return Container(
      decoration: BoxDecoration(
        color: c.surface,
        border: Border(
          top: BorderSide(color: c.outline, width: SpeakabooTheme.outlineWidth),
        ),
      ),
      child: SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 6),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.spaceAround,
            children: List.generate(items.length, (i) {
              final item = items[i];
              final selected = i == currentIndex;
              return Expanded(
                child: InkWell(
                  onTap: () {
                    HapticFeedback.selectionClick();
                    onTap(i);
                  },
                  borderRadius: BorderRadius.circular(SpeakabooTheme.radiusFull),
                  child: AnimatedContainer(
                    duration: const Duration(milliseconds: 140),
                    constraints: const BoxConstraints(minHeight: SpeakabooTheme.minTapTarget),
                    padding: const EdgeInsets.symmetric(vertical: 6, horizontal: 2),
                    decoration: BoxDecoration(
                      color: selected ? c.lime : Colors.transparent,
                      borderRadius: BorderRadius.circular(SpeakabooTheme.radiusFull),
                      border: selected
                          ? Border.all(color: c.outline, width: SpeakabooTheme.outlineWidth)
                          : null,
                    ),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(
                          selected ? item.activeIcon : item.icon,
                          size: 22,
                          color: selected ? c.onAccent : c.textSecondary,
                        ),
                        const SizedBox(height: 2),
                        FittedBox(
                          fit: BoxFit.scaleDown,
                          child: Text(
                            item.label,
                            maxLines: 1,
                            style: SpeakabooTheme.bodyStyle(
                              color: selected ? c.onAccent : c.textSecondary,
                              size: 11,
                              weight: selected ? FontWeight.w800 : FontWeight.w600,
                              height: 1.1,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              );
            }),
          ),
        ),
      ),
    );
  }
}

class StickerInput extends StatelessWidget {
  final TextEditingController? controller;
  final String hintText;
  final IconData? prefixIcon;
  final int maxLines;
  final ValueChanged<String>? onChanged;

  const StickerInput({
    super.key,
    this.controller,
    required this.hintText,
    this.prefixIcon,
    this.maxLines = 1,
    this.onChanged,
  });

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    return Container(
      decoration: BoxDecoration(
        color: c.surface,
        borderRadius: BorderRadius.circular(SpeakabooTheme.radiusMd),
        border: Border.all(color: c.outline, width: SpeakabooTheme.outlineWidth),
        boxShadow: [
          BoxShadow(color: c.shadow, offset: const Offset(3, 4), blurRadius: 0),
        ],
      ),
      child: TextField(
        controller: controller,
        maxLines: maxLines,
        onChanged: onChanged,
        style: SpeakabooTheme.bodyStyle(color: c.textPrimary),
        decoration: InputDecoration(
          hintText: hintText,
          hintStyle: SpeakabooTheme.bodyStyle(color: c.textSecondary),
          prefixIcon: prefixIcon != null ? Icon(prefixIcon, color: c.textPrimary) : null,
          border: InputBorder.none,
          contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
        ),
      ),
    );
  }
}

class StickerSheet {
  StickerSheet._();

  static Future<T?> show<T>({
    required BuildContext context,
    required String title,
    required Widget child,
  }) {
    final c = context.colors;
    return showModalBottomSheet<T>(
      context: context,
      isScrollControlled: true,
      backgroundColor: c.surface,
      shape: RoundedRectangleBorder(
        borderRadius: const BorderRadius.vertical(top: Radius.circular(SpeakabooTheme.radiusStage)),
        side: BorderSide(color: c.outline, width: SpeakabooTheme.outlineWidth),
      ),
      builder: (ctx) => SafeArea(
        child: Padding(
          padding: EdgeInsets.fromLTRB(
            SpeakabooTheme.screenPadding,
            SpeakabooTheme.spacing12,
            SpeakabooTheme.screenPadding,
            SpeakabooTheme.spacingLg + MediaQuery.viewInsetsOf(ctx).bottom,
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Center(
                child: Container(
                  width: 48,
                  height: 5,
                  decoration: BoxDecoration(
                    color: c.outline,
                    borderRadius: BorderRadius.circular(99),
                  ),
                ),
              ),
              const SizedBox(height: SpeakabooTheme.spacingMd),
              Text(
                title,
                style: SpeakabooTheme.displayStyle(
                  color: c.textPrimary,
                  size: SpeakabooTheme.sectionSize,
                ),
              ),
              const SizedBox(height: SpeakabooTheme.spacing12),
              child,
            ],
          ),
        ),
      ),
    );
  }
}

class StickerDialog extends StatelessWidget {
  final String title;
  final String message;
  final String primaryLabel;
  final VoidCallback onPrimary;
  final String? secondaryLabel;
  final VoidCallback? onSecondary;

  const StickerDialog({
    super.key,
    required this.title,
    required this.message,
    required this.primaryLabel,
    required this.onPrimary,
    this.secondaryLabel,
    this.onSecondary,
  });

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    return Dialog(
      backgroundColor: Colors.transparent,
      elevation: 0,
      child: StickerCard(
        backgroundColor: c.surface,
        padding: const EdgeInsets.all(SpeakabooTheme.spacingLg),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              title,
              style: SpeakabooTheme.displayStyle(
                color: c.textPrimary,
                size: SpeakabooTheme.sectionSize,
              ),
            ),
            const SizedBox(height: SpeakabooTheme.spacingSm),
            Text(
              message,
              style: SpeakabooTheme.bodyStyle(color: c.textSecondary),
            ),
            const SizedBox(height: SpeakabooTheme.spacingLg),
            PopButton(
              label: primaryLabel,
              fullWidth: true,
              onPressed: onPrimary,
            ),
            if (secondaryLabel != null) ...[
              const SizedBox(height: SpeakabooTheme.spacing12),
              PopButton(
                label: secondaryLabel!,
                variant: PopButtonVariant.surface,
                fullWidth: true,
                onPressed: onSecondary ?? () => Navigator.of(context).pop(),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

/// Animated Sticker Pop progress bar with 2px outline and yellow (#FFCC3D) fill.
class StickerProgressBar extends StatelessWidget {
  final double progress;
  final String? label;

  const StickerProgressBar({
    super.key,
    required this.progress,
    this.label,
  });

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final reduceMotion = MediaQuery.disableAnimationsOf(context);
    final clamped = progress.clamp(0.0, 1.0);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (label != null) ...[
          Text(
            label!,
            style: SpeakabooTheme.bodyStyle(
              color: c.textPrimary,
              size: SpeakabooTheme.labelSize,
              weight: FontWeight.w700,
            ),
          ),
          const SizedBox(height: 6),
        ],
        Container(
          width: double.infinity,
          height: 16,
          decoration: BoxDecoration(
            color: c.surface,
            borderRadius: BorderRadius.circular(SpeakabooTheme.radiusFull),
            border: Border.all(color: c.outline, width: SpeakabooTheme.outlineWidth),
          ),
          clipBehavior: Clip.antiAlias,
          child: TweenAnimationBuilder<double>(
            tween: Tween(begin: reduceMotion ? clamped : 0.0, end: clamped),
            duration: reduceMotion ? Duration.zero : const Duration(milliseconds: 500),
            curve: Curves.easeOutBack,
            builder: (context, val, _) {
              return FractionallySizedBox(
                alignment: Alignment.centerLeft,
                widthFactor: val.clamp(0.0, 1.0),
                child: SizedBox(
                  height: double.infinity,
                  child: Container(
                    decoration: BoxDecoration(
                      color: c.yellow,
                      border: val > 0.04
                          ? Border(right: BorderSide(color: c.outline, width: SpeakabooTheme.outlineWidth))
                          : null,
                    ),
                  ),
                ),
              );
            },
          ),
        ),
      ],
    );
  }
}
