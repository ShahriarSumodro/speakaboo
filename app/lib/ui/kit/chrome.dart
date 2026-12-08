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
import '../../core/theme/speakaboo_theme.dart';
import 'primitives.dart';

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
