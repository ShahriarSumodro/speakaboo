import 'dart:convert';
import 'dart:io';
import 'dart:ui' as ui;
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:speakaboo/providers/auth_provider.dart';
import 'package:speakaboo/providers/conversation_provider.dart';
import 'package:speakaboo/screens/main_shell.dart';
import 'package:speakaboo/services/api_service.dart';
import 'package:speakaboo/services/audio_service.dart';
import 'package:speakaboo/services/cache_service.dart';
import 'package:speakaboo/theme/speakaboo_theme.dart';
import 'package:speakaboo/widgets/sticker/sticker.dart';

Future<void> _loadRealFonts() async {
  Future<void> loadFont(String family, String path) async {
    final file = File(path);
    if (!file.existsSync()) return;
    final bytes = file.readAsBytesSync();
    final loader = FontLoader(family)..addFont(Future.value(ByteData.sublistView(bytes)));
    await loader.load();
  }

  await loadFont('BricolageGrotesque', 'assets/fonts/BricolageGrotesque.ttf');
  await loadFont('DMSans', 'assets/fonts/DMSans.ttf');
  await loadFont('HindSiliguri', 'assets/fonts/HindSiliguri-Regular.ttf');
  await loadFont('HindSiliguri', 'assets/fonts/HindSiliguri-Bold.ttf');
  await loadFont(
    'MaterialIcons',
    'C:/flutter/bin/cache/artifacts/material_fonts/MaterialIcons-Regular.otf',
  );
}

MockClient _buildMockHomeClient() {
  return MockClient((request) async {
    if (request.url.path.contains('/api/learning/progress')) {
      return http.Response(
        jsonEncode({
          'user_id': 'u1',
          'level': 'upper_intermediate',
          'xp': 140,
          'total_words_spoken': 680,
          'streak_days': 6,
          'weekly_minutes': 45.0,
          'accuracy_score': 0.82,
        }),
        200,
      );
    }
    if (request.url.path.contains('/api/learning/missions')) {
      return http.Response(
        jsonEncode({
          'date': '2026-11-28',
          'missions': [
            {
              'id': 'm1',
              'title': 'Complete a Part 2 cue card talk',
              'description': 'Speak clearly for 2 minutes on a travel topic.',
              'target': 1,
              'progress': 0,
              'xp_reward': 30,
              'completed': false,
            }
          ],
          'streak': 6,
          'freezes': 1,
        }),
        200,
      );
    }
    if (request.url.path.contains('/api/characters')) {
      return http.Response(
        jsonEncode([
          {
            'id': 'examiner_tariq',
            'name': 'Dr. Tariq Rahman',
            'role': 'Examiner',
            'age_range': '16+',
            'tagline': 'Calm official-style mock examiner',
            'personality': 'Neutral, precise, timed',
            'voice_id': 'austin',
            'is_free': true,
            'price_bdt': 0,
          },
          {
            'id': 'professor_anika',
            'name': 'Professor Anika',
            'role': 'Coach',
            'age_range': '16+',
            'tagline': 'Warm IELTS mentor from Dhaka',
            'personality': 'Constructive, patient',
            'voice_id': 'autumn',
            'is_free': true,
            'price_bdt': 0,
          },
          {
            'id': 'dhaka_detective',
            'name': 'Detective Kabir',
            'role': 'Practice Friend',
            'age_range': '16+',
            'tagline': 'Relaxed mystery & daily fluency partner',
            'personality': 'Curious, encouraging',
            'voice_id': 'troy',
            'is_free': false,
            'price_bdt': 350,
          },
        ]),
        200,
      );
    }
    if (request.url.path.contains('/api/auth/profile')) {
      return http.Response(
        jsonEncode({
          'user_id': 'u1',
          'display_name': 'Nadia',
          'age_band': 'adult',
          'goal': 'IELTS Band 8.0',
          'level': 'upper_intermediate',
          'daily_goal_minutes': 20,
          'reminder_time': '20:00',
          'theme': 'system',
          'exam_type': 'academic',
          'target_band': 8.0,
          'bangla_help_enabled': true,
          'onboarding_completed': true,
          'has_parent_pin': false,
          'created_at': '',
          'updated_at': '',
        }),
        200,
      );
    }
    return http.Response(jsonEncode({'status': 'ok'}), 200);
  });
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({
      'speakaboo_user_id': 'u1',
      'speakaboo_auth_token': 'tok-123',
    });
    await CacheService.clear();
  });

  testWidgets('Sticker Pop Home renders Light & Dark themes and exports screenshots', (tester) async {
    await _loadRealFonts();
    tester.view.physicalSize = const Size(1080, 2400);
    tester.view.devicePixelRatio = 2.75;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    Future<void> pumpAndCapture(ThemeData theme, String filename) async {
      final api = ApiService(baseUrl: 'http://localhost:8000', client: _buildMockHomeClient());
      final auth = AuthProvider(api: api);
      addTearDown(auth.dispose);
      final audio = AudioService();
      final conv = ConversationProvider(api: api, audio: audio);

      final boundaryKey = GlobalKey();
      await tester.pumpWidget(
        RepaintBoundary(
          key: boundaryKey,
          child: MultiProvider(
            providers: [
              Provider<ApiService>.value(value: api),
              ChangeNotifierProvider<AuthProvider>.value(value: auth),
              ChangeNotifierProvider<AudioService>.value(value: audio),
              ChangeNotifierProvider<ConversationProvider>.value(value: conv),
            ],
            child: MaterialApp(
              key: ValueKey(theme.brightness),
              debugShowCheckedModeBanner: false,
              theme: theme,
              home: const MainShell(),
            ),
          ),
        ),
      );

      await tester.pump();
      await tester.pump(const Duration(milliseconds: 500));
      await tester.pump(const Duration(milliseconds: 500));

      expect(find.byType(DotBackground), findsOneWidget);
      expect(find.byType(StickerHeader), findsOneWidget);
      expect(find.byType(HighlightHeadline), findsOneWidget);
      expect(find.byType(CharacterStage), findsOneWidget);
      expect(find.byType(StatSticker), findsNWidgets(3));
      expect(find.text('Start Speaking'), findsOneWidget);
      expect(find.text("Today's Study Plan"), findsOneWidget);

      await tester.runAsync(() async {
        final boundary = boundaryKey.currentContext!.findRenderObject()! as RenderRepaintBoundary;
        final image = await boundary.toImage(pixelRatio: 2.75);
        final byteData = await image.toByteData(format: ui.ImageByteFormat.png);
        if (byteData != null) {
          final out = File('../design/after/$filename');
          out.parent.createSync(recursive: true);
          out.writeAsBytesSync(byteData.buffer.asUint8List());
        }
      });

      final scrollable = find.byType(Scrollable).first;
      await tester.scrollUntilVisible(find.byType(TopicTicker), 220, scrollable: scrollable);
      expect(find.byType(TopicTicker), findsOneWidget);
      await tester.scrollUntilVisible(find.byType(StickerProgressBar), 220, scrollable: scrollable);
      expect(find.byType(StickerProgressBar), findsOneWidget);
      await tester.scrollUntilVisible(find.text('Practice Modes'), 220, scrollable: scrollable);
      expect(find.text('Free Talk'), findsOneWidget);
      if (theme.brightness == Brightness.light) {
        await tester.scrollUntilVisible(find.text('Study Partners'), 220, scrollable: scrollable);
        await tester.pump(const Duration(milliseconds: 250));
        await tester.runAsync(() async {
          final boundary = boundaryKey.currentContext!.findRenderObject()! as RenderRepaintBoundary;
          final image = await boundary.toImage(pixelRatio: 2.75);
          final byteData = await image.toByteData(format: ui.ImageByteFormat.png);
          if (byteData != null) {
            final out = File('../design/after/home_v4_light_lower.png');
            out.parent.createSync(recursive: true);
            out.writeAsBytesSync(byteData.buffer.asUint8List());
          }
        });
      }

      await tester.pumpWidget(const SizedBox());
    }

    await pumpAndCapture(SpeakabooTheme.theme, 'home_v4_light.png');
    await pumpAndCapture(SpeakabooTheme.darkTheme, 'home_v4_dark.png');
  });
}
