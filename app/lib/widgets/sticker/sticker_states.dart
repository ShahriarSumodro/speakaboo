/// Sticker Pop designed empty, loading, and error states.
library;

import 'package:flutter/material.dart';
import '../../theme/speakaboo_theme.dart';
import '../playful/playful_character.dart';
import 'sticker_primitives.dart';

class StickerEmptyState extends StatelessWidget {
  final String title;
  final String message;
  final String? actionLabel;
  final VoidCallback? onAction;
  final String characterId;

  const StickerEmptyState({
    super.key,
    required this.title,
    required this.message,
    this.actionLabel,
    this.onAction,
    this.characterId = 'examiner_tariq',
  });

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    return StickerCard(
      backgroundColor: c.surface,
      padding: const EdgeInsets.all(SpeakabooTheme.spacingLg),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          PlayfulCharacter(
            characterId: characterId,
            mood: CharacterMood.encouraging,
            size: 96,
          ),
          const SizedBox(height: SpeakabooTheme.spacingMd),
          Text(
            title,
            textAlign: TextAlign.center,
            style: SpeakabooTheme.displayStyle(
              color: c.textPrimary,
              size: SpeakabooTheme.sectionSize,
            ),
          ),
          const SizedBox(height: SpeakabooTheme.spacingSm),
          Text(
            message,
            textAlign: TextAlign.center,
            style: SpeakabooTheme.bodyStyle(color: c.textSecondary),
          ),
          if (actionLabel != null && onAction != null) ...[
            const SizedBox(height: SpeakabooTheme.spacingMd),
            PopButton(label: actionLabel!, fullWidth: true, onPressed: onAction),
          ],
        ],
      ),
    );
  }
}

class StickerLoadingState extends StatelessWidget {
  final String message;

  const StickerLoadingState({super.key, this.message = 'Preparing your study set...'});

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    return StickerCard(
      backgroundColor: c.surfaceWarm,
      padding: const EdgeInsets.all(SpeakabooTheme.spacingLg),
      child: Row(
        children: [
          SizedBox(
            width: 24,
            height: 24,
            child: CircularProgressIndicator(strokeWidth: 3, color: c.orange),
          ),
          const SizedBox(width: SpeakabooTheme.spacingMd),
          Expanded(
            child: Text(
              message,
              style: SpeakabooTheme.bodyStyle(
                color: c.textPrimary,
                weight: FontWeight.w700,
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class StickerErrorState extends StatelessWidget {
  final String message;
  final VoidCallback? onRetry;

  const StickerErrorState({
    super.key,
    required this.message,
    this.onRetry,
  });

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    return StickerCard(
      backgroundColor: c.pastelPink,
      padding: const EdgeInsets.all(SpeakabooTheme.spacingLg),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          PillLabel(
            text: 'Connection Issue',
            icon: Icons.wifi_off_rounded,
            backgroundColor: c.orange,
            textColor: c.onOrange,
          ),
          const SizedBox(height: SpeakabooTheme.spacing12),
          Text(
            message,
            textAlign: TextAlign.center,
            style: SpeakabooTheme.bodyStyle(color: c.textPrimary),
          ),
          if (onRetry != null) ...[
            const SizedBox(height: SpeakabooTheme.spacingMd),
            PopButton(
              label: 'Try Again',
              icon: Icons.refresh_rounded,
              variant: PopButtonVariant.surface,
              fullWidth: true,
              onPressed: onRetry,
            ),
          ],
        ],
      ),
    );
  }
}
