import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:speakaboo/providers/auth_provider.dart';
import 'package:speakaboo/theme/speakaboo_theme.dart';
import 'package:speakaboo/screens/today_screen.dart';
import 'package:speakaboo/services/notification_service.dart';
import 'package:speakaboo/widgets/friendly_error.dart';
import 'package:speakaboo/services/api_service.dart';

void main() {
  group('daysUntilExam', () {
    // 2026-12-08 12:00 UTC is 18:00 on 2026-12-08 in Dhaka (UTC+6)
    final now = DateTime.utc(2026, 12, 8, 12);

    test('counts whole days from today in Dhaka time', () {
      expect(daysUntilExam('2026-12-20', nowUtc: now), 12);
      expect(daysUntilExam('2026-12-08', nowUtc: now), 0);
    });

    test('uses the Dhaka date, which has already rolled over late in the UTC evening', () {
      // 2026-12-08 19:00 UTC is already 2026-12-09 01:00 in Dhaka
      expect(daysUntilExam('2026-12-09', nowUtc: DateTime.utc(2026, 12, 8, 19)), 0);
    });

    test('returns null for blank, invalid or past dates', () {
      expect(daysUntilExam('', nowUtc: now), isNull);
      expect(daysUntilExam('soon', nowUtc: now), isNull);
      expect(daysUntilExam('2026-12-01', nowUtc: now), isNull);
    });
  });

  todayWidgetTests();
  reminderCopyTests();

  group('friendlyMessage', () {
    test('never leaks raw exception text', () {
      expect(friendlyMessage(StateError('boom: secret internals')), 'Something went wrong. Please try again.');
    });

    test('keeps the server-written limit message on 429', () {
      final msg = friendlyMessage(ApiException("You've used today's 1 Writing marks.", 429));
      expect(msg, contains('Writing marks'));
    });

    test('maps auth and server failures to plain advice', () {
      expect(friendlyMessage(ApiException('x', 401)), contains('restart'));
      expect(friendlyMessage(ApiException('x', 503)), contains('busy'));
      expect(friendlyMessage(ApiException('x', 500)), contains('our side'));
    });
  });
}

// ---- widget test: the daily loop renders and locks steps ----
Widget _todayApp(MockClient client) {
  final api = ApiService(baseUrl: 'http://localhost:8000', client: client, authToken: 'test-token');
  return MultiProvider(
    providers: [
      Provider<ApiService>.value(value: api),
      ChangeNotifierProvider<AuthProvider>.value(value: AuthProvider(api: api)),
    ],
    child: MaterialApp(theme: SpeakabooTheme.theme, home: const TodayScreen()),
  );
}

Map<String, dynamic> _step(String id, String title, {bool done = false, bool locked = false, String target = 'learn'}) =>
    {'id': id, 'title': title, 'detail': '$title detail', 'target': target, 'done': done, 'locked': locked};

void todayWidgetTests() {
  testWidgets('Today shows the six-step loop with progress and a locked Fix step', (tester) async {
    SharedPreferences.setMockInitialValues({});
    final client = MockClient((request) async {
      final path = request.url.path;
      if (path == '/api/course/list') {
        return http.Response(jsonEncode({'courses': [{'id': 'c1'}]}), 200);
      }
      if (path == '/api/course/c1/daily-plan') {
        return http.Response(
          jsonEncode({
            'date': '2026-12-08',
            'steps': [
              _step('recall', 'Recall', done: true, target: 'vocabulary'),
              _step('learn', 'Learn', target: 'topic:t1'),
              _step('practise', 'Practise', target: 'topic:t1'),
              _step('produce', 'Speak', target: 'speaking'),
              _step('fix', 'Fix it', locked: true, target: 'speaking'),
              _step('reflect', 'Reflect', locked: true, target: 'reflect'),
            ],
            'done_count': 1,
            'total': 6,
            'all_done': false,
            'reason': 'Next topic in the course.',
            'topic_id': 't1',
          }),
          200,
        );
      }
      return http.Response(jsonEncode({'detail': 'nope'}), 404);
    });
    await tester.pumpWidget(_todayApp(client));
    for (var i = 0; i < 6; i++) {
      await tester.pump(const Duration(milliseconds: 100));
    }
    expect(find.text("TODAY'S PLAN"), findsOneWidget);
    expect(find.text('1 of 6'), findsOneWidget);
    expect(find.text('Recall'), findsOneWidget);
    expect(find.byIcon(Icons.check_circle_rounded), findsOneWidget);
    expect(find.byIcon(Icons.lock_outline_rounded), findsNWidgets(2));

    await tester.tap(find.text('Fix it'));
    await tester.pump();
    expect(find.text('Finish the earlier steps first.'), findsOneWidget);
  });
}

void reminderCopyTests() {
  group('buildReminderCopy', () {
    test('today mentions due review words, singular and plural', () {
      expect(buildReminderCopy(dayIndex: 0, dueWords: 1, streak: 0).title, '1 word is due for review');
      expect(buildReminderCopy(dayIndex: 0, dueWords: 5, streak: 0).title, '5 words are due for review');
    });

    test('protects a real streak when nothing is due', () {
      expect(buildReminderCopy(dayIndex: 0, dueWords: 0, streak: 4).title, 'Keep your 4-day streak');
    });

    test('never invents a streak or counts for later days', () {
      final later = buildReminderCopy(dayIndex: 2, dueWords: 9, streak: 9);
      expect(later.title.contains('9'), isFalse);
      expect(buildReminderCopy(dayIndex: 0, dueWords: 0, streak: 1).title.contains('streak'), isFalse);
    });

    test('exam countdown appears only within 60 days', () {
      expect(buildReminderCopy(dayIndex: 0, dueWords: 0, streak: 0, daysToExam: 30).title, '30 days to your exam');
      expect(buildReminderCopy(dayIndex: 0, dueWords: 0, streak: 0, daysToExam: 200).title.contains('exam'), isFalse);
    });
  });
}
