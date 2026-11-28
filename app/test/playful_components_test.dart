import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:speakaboo/screens/debug_gallery_screen.dart';
import 'package:speakaboo/theme/speakaboo_theme.dart';
import 'package:speakaboo/widgets/sticker/sticker.dart';

void main() {
  testWidgets('Sticker Pop Gallery renders all components in Light & Dark themes', (tester) async {
    Future<void> pumpGallery(ThemeData theme) async {
      await tester.pumpWidget(
        MaterialApp(
          key: ValueKey(theme.brightness),
          theme: theme,
          home: const DebugGalleryScreen(),
        ),
      );
      await tester.pump(const Duration(milliseconds: 600));
    }

    await pumpGallery(SpeakabooTheme.theme);

    expect(find.text('Sticker Pop Gallery'), findsOneWidget);
    expect(find.byType(DotBackground), findsOneWidget);
    expect(find.byType(StickerHeader), findsOneWidget);
    expect(find.byType(HighlightHeadline), findsOneWidget);
    expect(find.byType(CharacterStage), findsOneWidget);
    expect(find.byType(StatSticker), findsNWidgets(3));
    expect(find.byType(TopicTicker), findsOneWidget);
    expect(find.text('Start Speaking Practice'), findsOneWidget);
    expect(find.byType(StickerProgressBar), findsOneWidget);
    expect(find.byType(StickerInput), findsOneWidget);
    expect(find.byType(StickerLoadingState), findsOneWidget);
    expect(find.byType(StickerEmptyState), findsOneWidget);
    expect(find.byType(StickerErrorState), findsOneWidget);
    expect(find.byType(StickerBottomNav), findsOneWidget);

    await tester.ensureVisible(find.byType(StickerErrorState));
    await tester.pump(const Duration(milliseconds: 200));

    // Also render Dark theme cleanly without errors
    await pumpGallery(SpeakabooTheme.darkTheme);
    expect(find.text('Dark'), findsOneWidget);
  });
}
