import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:provider/provider.dart';
import 'package:speakaboo/models/course_models.dart';
import 'package:speakaboo/services/api_service.dart';
import 'package:speakaboo/theme/speakaboo_theme.dart';
import 'package:speakaboo/widgets/band_trend_card.dart';

Widget _app(MockClient client) {
  final api = ApiService(baseUrl: 'http://localhost:8000', client: client, authToken: 'test-token');
  return Provider<ApiService>.value(
    value: api,
    child: MaterialApp(theme: SpeakabooTheme.theme, home: const Scaffold(body: BandTrendCard())),
  );
}

void main() {
  test('share text only claims real gains', () {
    const none = SkillTrend(bands: [6.0], latest: 6.0, change: null);
    const down = SkillTrend(bands: [6.5, 6.0], latest: 6.0, change: -0.5);
    const up = SkillTrend(bands: [5.5, 6.5], latest: 6.5, change: 1.0);
    expect(buildShareText(const BandTrend(speaking: none, writing: down)), isNull);
    final text = buildShareText(const BandTrend(speaking: up, writing: down))!;
    expect(text, contains('Speaking'));
    expect(text, contains('5.5 to 6.5'));
    expect(text, contains('not an official score'));
  });

  test('DailyPlan parses steps and counts', () {
    final plan = DailyPlan.fromJson({
      'date': '2026-12-08',
      'steps': [
        {'id': 'recall', 'title': 'Recall', 'detail': 'x', 'target': 'vocabulary', 'done': true, 'locked': false},
        {'id': 'fix', 'title': 'Fix it', 'detail': 'y', 'target': 'speaking', 'done': false, 'locked': true},
      ],
      'done_count': 1,
      'total': 6,
      'all_done': false,
      'reason': 'Next topic',
      'topic_id': 't',
    });
    expect(plan.steps.length, 2);
    expect(plan.steps.last.locked, isTrue);
    expect(plan.doneCount, 1);
  });

  testWidgets('BandTrendCard shows honest empty state with no marks', (tester) async {
    final empty = {
      'skills': {
        'speaking': {'points': [], 'latest': null, 'change': null, 'count': 0},
        'writing': {'points': [], 'latest': null, 'change': null, 'count': 0},
      }
    };
    await tester.pumpWidget(_app(MockClient((_) async => http.Response(jsonEncode(empty), 200))));
    for (var i = 0; i < 6; i++) {
      await tester.pump(const Duration(milliseconds: 100));
    }
    expect(find.text('No marks yet'), findsNWidgets(2));
    expect(find.textContaining('Not an official IELTS score'), findsOneWidget);
  });

  testWidgets('BandTrendCard shows latest band and change once there are two marks', (tester) async {
    final body = {
      'skills': {
        'speaking': {
          'points': [
            {'date': '2026-12-01', 'band': 5.5},
            {'date': '2026-12-08', 'band': 6.5},
          ],
          'latest': 6.5,
          'change': 1.0,
          'count': 2,
        },
        'writing': {
          'points': [
            {'date': '2026-12-08', 'band': 6.0}
          ],
          'latest': 6.0,
          'change': null,
          'count': 1,
        },
      }
    };
    await tester.pumpWidget(_app(MockClient((_) async => http.Response(jsonEncode(body), 200))));
    for (var i = 0; i < 6; i++) {
      await tester.pump(const Duration(milliseconds: 100));
    }
    expect(find.text('6.5'), findsOneWidget);
    expect(find.text('+1.0 since your first mark'), findsOneWidget);
    expect(find.textContaining('First mark'), findsOneWidget);
  });

  testWidgets('BandTrendCard never shows a raw error', (tester) async {
    await tester.pumpWidget(_app(MockClient((_) async => http.Response('{"detail":"db exploded"}', 500))));
    for (var i = 0; i < 6; i++) {
      await tester.pump(const Duration(milliseconds: 100));
    }
    expect(find.textContaining('db exploded'), findsNothing);
    expect(find.textContaining('our side'), findsOneWidget);
  });
}
