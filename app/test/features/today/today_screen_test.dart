import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:speakaboo/core/state/auth_provider.dart';
import 'package:speakaboo/core/theme/speakaboo_theme.dart';
import 'package:speakaboo/features/today/today_screen.dart';
import 'package:speakaboo/core/services/notification_service.dart';
import 'package:speakaboo/ui/friendly_error.dart';
import 'package:speakaboo/core/api/api_service.dart';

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

// ---- widget tests: the home screen is the start of the IELTS journey ----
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

Map<String, dynamic> _day(int n, {bool done = false, bool locked = false}) => {
      'day': n,
      'topic_id': 'day-$n',
      'title': 'Class $n title',
      'kind': n % 7 == 0 ? 'checkpoint' : 'lesson',
      'skill': 'strategy',
      'minutes': 35,
      'chapter_id': n <= 7 ? 'ch01' : 'ch02',
      'chapter_title': n <= 7 ? 'Chapter 1: Know the exam' : 'Chapter 2: Accuracy basics',
      'done': done,
      'locked': locked,
      'notebook': done ? {'rule': 'Rule card $n', 'rule_bn': ''} : null,
    };

Map<String, dynamic> _journey({required List<Map<String, dynamic>> days, required int? nextDay, String? nextTopic}) => {
      'course_id': 'ielts_journey_v1',
      'title': 'Your IELTS Journey',
      'total_days': 90,
      'free_days': 14,
      'has_pass': false,
      'parts': [
        {
          'number': 1,
          'title': 'Foundations',
          'chapters': [
            {'id': 'ch01', 'title': 'Know the exam', 'first_day': 1, 'last_day': 7},
            {'id': 'ch02', 'title': 'Accuracy basics', 'first_day': 8, 'last_day': 14},
          ],
        },
        {
          'number': 2,
          'title': 'Accuracy',
          'chapters': [
            {'id': 'ch03', 'title': 'Details that score', 'first_day': 15, 'last_day': 21},
          ],
        },
      ],
      'days': days,
      'done_count': days.where((d) => d['done'] == true).length,
      'next_day': nextDay,
      'next_topic_id': nextTopic,
    };

MockClient _clientFor(Map<String, dynamic> journey) => MockClient((request) async {
      final path = request.url.path;
      if (path == '/api/course/ielts_journey_v1/journey') {
        return http.Response(jsonEncode(journey), 200);
      }
      return http.Response(jsonEncode({'detail': 'nope'}), 404);
    });

Future<void> _settle(WidgetTester tester) async {
  for (var i = 0; i < 6; i++) {
    await tester.pump(const Duration(milliseconds: 100));
  }
}

void todayWidgetTests() {
  testWidgets('A new learner is invited to start the journey at Day 1', (tester) async {
    SharedPreferences.setMockInitialValues({});
    final days = [for (var n = 1; n <= 14; n++) _day(n)];
    await tester.pumpWidget(_todayApp(_clientFor(_journey(days: days, nextDay: 1, nextTopic: 'day-1'))));
    await _settle(tester);
    expect(find.text('Start your IELTS journey'), findsOneWidget);
    expect(find.text('Start Day 1'), findsOneWidget);
    expect(find.text('0/90'), findsOneWidget);
    expect(find.text('Quick speaking check'), findsNothing);
  });

  testWidgets('A learner part-way through continues from the next day', (tester) async {
    SharedPreferences.setMockInitialValues({});
    final days = [for (var n = 1; n <= 14; n++) _day(n, done: n == 1)];
    await tester.pumpWidget(_todayApp(_clientFor(_journey(days: days, nextDay: 2, nextTopic: 'day-2'))));
    await _settle(tester);
    expect(find.text('DAY 2 OF 90'), findsOneWidget);
    expect(find.text('Class 2 title'), findsOneWidget);
    expect(find.text('Continue: Day 2'), findsOneWidget);
    expect(find.text('Notebook (1)'), findsOneWidget);
  });

  testWidgets('Finishing Part 1 offers the IELTS Pass for Day 15', (tester) async {
    SharedPreferences.setMockInitialValues({});
    final days = [for (var n = 1; n <= 14; n++) _day(n, done: true), _day(15, locked: true)];
    await tester.pumpWidget(_todayApp(_clientFor(_journey(days: days, nextDay: 15, nextTopic: 'day-15'))));
    await _settle(tester);
    expect(find.text('PART 1 COMPLETE'), findsOneWidget);
    expect(find.text('See the IELTS Pass'), findsOneWidget);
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
