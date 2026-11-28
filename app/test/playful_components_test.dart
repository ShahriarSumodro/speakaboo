import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:speakaboo/screens/debug_gallery_screen.dart';
import 'package:speakaboo/theme/speakaboo_theme.dart';
import 'package:speakaboo/widgets/sticker/sticker.dart';

void main() {
  setUp(() {
    GoogleFonts.config.allowRuntimeFetching = false;
  });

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
    expect(find.byType(StickerBottomNav), findsOneWidget);

    final listScrollable = find.byType(Scrollable).first;

    await tester.scrollUntilVisible(find.byType(TopicTicker), 200, scrollable: listScrollable);
    expect(find.byType(TopicTicker), findsOneWidget);

    await tester.scrollUntilVisible(find.byType(PopButton).first, 200, scrollable: listScrollable);
    expect(find.text('Start Speaking Practice'), findsOneWidget);

    await tester.scrollUntilVisible(find.byType(StickerProgressBar), 250, scrollable: listScrollable);
    expect(find.byType(StickerProgressBar), findsOneWidget);

    await tester.scrollUntilVisible(find.byType(StickerInput), 250, scrollable: listScrollable);
    expect(find.byType(StickerInput), findsOneWidget);

    await tester.scrollUntilVisible(find.byType(StickerLoadingState), 250, scrollable: listScrollable);
    expect(find.byType(StickerLoadingState), findsOneWidget);

    await tester.scrollUntilVisible(find.byType(StickerEmptyState), 250, scrollable: listScrollable);
    expect(find.byType(StickerEmptyState), findsOneWidget);

    await tester.scrollUntilVisible(find.byType(StickerErrorState), 250, scrollable: listScrollable);
    expect(find.byType(StickerErrorState), findsOneWidget);

    // Also render Dark theme cleanly without errors
    await pumpGallery(SpeakabooTheme.darkTheme);
    expect(find.text('Dark'), findsOneWidget);
  });
}
