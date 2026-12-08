import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:provider/provider.dart';
import 'package:speakaboo/core/state/auth_provider.dart';
import 'package:speakaboo/features/onboarding/onboarding_screen.dart';
import 'package:speakaboo/core/api/api_service.dart';
import 'package:speakaboo/core/services/audio_service.dart';
import 'package:speakaboo/core/theme/speakaboo_theme.dart';

Widget _app(MockClient client, VoidCallback onFinish, List<Map<String, dynamic>> profileUpdates) {
  final api = ApiService(baseUrl: 'http://localhost:8000', client: client, authToken: 'test-token');
  final auth = AuthProvider(api: api);
  return MultiProvider(
    providers: [
      Provider<ApiService>.value(value: api),
      ChangeNotifierProvider<AuthProvider>.value(value: auth),
      ChangeNotifierProvider<AudioService>(create: (_) => AudioService()),
    ],
    child: MaterialApp(theme: SpeakabooTheme.theme, home: OnboardingScreen(onFinish: onFinish)),
  );
}

Future<void> _settle(WidgetTester tester) async {
  for (var i = 0; i < 6; i++) {
    await tester.pump(const Duration(milliseconds: 100));
  }
}

void main() {
  testWidgets('onboarding collects goal, exam info, then offers a real speaking question or skip', (tester) async {
    final updates = <Map<String, dynamic>>[];
    final client = MockClient((request) async {
      final path = request.url.path;
      if (path == '/api/auth/profile') {
        updates.add(jsonDecode(request.body) as Map<String, dynamic>);
        return http.Response(
          jsonEncode({
            'user_id': 'u1',
            'display_name': 'Learner',
            'age_band': 'adult',
            'goal': 'IELTS Academic',
            'level': 'beginner',
            'daily_goal_minutes': 15,
            'reminder_time': '20:00',
            'theme': 'system',
            'has_parent_pin': false,
            'language': 'en',
            'exam_type': 'ielts_academic',
            'target_band': 7.5,
            'exam_date': '',
            'bangla_help_enabled': true,
            'onboarding_completed': updates.last['onboarding_completed'] == true,
          }),
          200,
        );
      }
      if (path == '/api/ielts-speaking/sets') {
        return http.Response(
          jsonEncode({
            'sets': [
              {
                'id': 'set1',
                'title': 'Hometown',
                'theme': 'home',
                'bangla_summary': '',
                'part1': ['Tell me about your hometown.'],
                'part2': {'topic': 'A place', 'bullets': [], 'prep_seconds': 60, 'talk_seconds': 120},
                'part3': ['Why do people move?'],
              }
            ],
            'read_aloud_scripts': [],
          }),
          200,
        );
      }
      return http.Response(jsonEncode({'detail': 'unexpected'}), 404);
    });

    var finished = false;
    await tester.pumpWidget(_app(client, () => finished = true, updates));
    await _settle(tester);

    // step 1: goal
    expect(find.text("Let's plan your IELTS"), findsOneWidget);
    await tester.tap(find.text('General Training'));
    await tester.tap(find.text('7.5'));
    await tester.tap(find.text('Next'));
    await _settle(tester);

    // step 2: exam date + minutes
    expect(find.text('When is your exam?'), findsOneWidget);
    await tester.tap(find.text('20 min'));
    await tester.tap(find.text('Next'));
    await _settle(tester);

    // step 3: a real question and the ability to skip
    expect(find.text('Try a real answer'), findsOneWidget);
    expect(find.text('Tell me about your hometown.'), findsOneWidget);
    expect(updates.first['exam_type'], 'ielts_general');
    expect(updates.first['target_band'], 7.5);
    expect(updates.first['daily_goal_minutes'], 20);
    expect(updates.first['onboarding_completed'], false);

    await tester.tap(find.text('Skip for now'));
    await _settle(tester);
    expect(finished, isTrue);
    expect(updates.last['onboarding_completed'], true);
  });
}
