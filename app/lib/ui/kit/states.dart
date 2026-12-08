/// Sticker Pop designed empty, loading, and error states.
library;

import 'package:flutter/material.dart';
import '../../core/theme/speakaboo_theme.dart';
import 'character_avatar.dart';
import 'primitives.dart';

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
          CharacterAvatar(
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
