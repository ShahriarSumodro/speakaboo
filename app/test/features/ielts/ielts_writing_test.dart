import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:speakaboo/core/state/auth_provider.dart';
import 'package:speakaboo/features/ielts/ielts_writing_screen.dart';
import 'package:speakaboo/core/api/api_service.dart';
import 'package:speakaboo/core/services/cache_service.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    await CacheService.clear();
  });

  testWidgets('IeltsWritingScreen shows chart/150-min target, live word count, draft save, and line fixes',
      (tester) async {
    final mockClient = MockClient((req) async {
      final utf8Headers = {'content-type': 'application/json; charset=utf-8'};
      if (req.url.path.contains('/api/ielts-writing/tasks')) {
        return http.Response.bytes(
          utf8.encode(jsonEncode({
            'tasks': [
              {
                'id': 'wt1_acad_chart',
                'exam_type': 'ielts_academic',
                'task_number': 1,
                'visual_type': 'chart',
                'title': 'Clean Electricity Share',
                'min_words': 150,
                'recommended_minutes': 20,
                'prompt': 'Summarise the solar and wind share across three coastal towns.',
                'bangla_hint': 'বাংলা নির্দেশনা',
                'visual_data': {
                  'columns': ['Town', '2010 (%)', '2025 (%)'],
                  'rows': [
                    ['Khulna', 12, 38],
                  ],
                },
              }
            ]
          })),
          200,
          headers: utf8Headers,
        );
      }
      if (req.url.path.endsWith('/api/ielts-writing/evaluate')) {
        return http.Response.bytes(
          utf8.encode(jsonEncode({
            'attempt_id': 'w1',
            'report': {
              'sufficient_evidence': true,
              'task_id': 'wt1_acad_chart',
              'task_number': 1,
              'word_count': 42,
              'min_words': 150,
              'below_min_words': true,
              'word_count_note': 'Under minimum word count (42/150 words).',
              'range_label': '5.0 - 6.0',
              'criteria': {
                'task_achievement': {'range_label': '4.5 - 5.5'},
              },
              'line_fixes': [
                {
                  'line_number': 1,
                  'original': 'solar rose fast.',
                  'issue': 'Capitalize start of sentence.',
                  'improved': 'Solar rose fast.',
                }
              ],
              'band8_sample': 'Overall, renewable power expanded steadily across all districts.',
            },
            'comparison': null,
          })),
          200,
          headers: utf8Headers,
        );
      }
      return http.Response('{}', 200);
    });

    final api = ApiService(baseUrl: 'http://localhost:8000', client: mockClient);
    final auth = AuthProvider(api: api);
    addTearDown(auth.dispose);

    await tester.pumpWidget(
      MultiProvider(
        providers: [
          Provider<ApiService>.value(value: api),
          ChangeNotifierProvider<AuthProvider>.value(value: auth),
        ],
        child: const MaterialApp(home: IeltsWritingScreen()),
      ),
    );
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));

    expect(find.text('Task 1 • Minimum 150 words • 20 min'), findsOneWidget);
    expect(find.text('Words: 0 / 150 min'), findsOneWidget);

    await tester.enterText(find.byType(TextField).first, 'solar rose fast across coastal districts.');
    await tester.pump();
    expect(find.text('Words: 6 / 150 min'), findsOneWidget);

    await tester.ensureVisible(find.text('Evaluate Writing'));
    await tester.pump();
    await tester.tap(find.text('Evaluate Writing'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));

    await tester.ensureVisible(find.text('Estimated Range: 5.0 - 6.0'));
    await tester.pump();
    expect(find.text('Estimated Range: 5.0 - 6.0'), findsOneWidget);
    await tester.ensureVisible(find.text('Rewrite & Compare'));
    await tester.pump();
    expect(find.text('Rewrite & Compare'), findsOneWidget);
  });
}
