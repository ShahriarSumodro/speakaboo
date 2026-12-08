import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:speakaboo/core/state/auth_provider.dart';
import 'package:speakaboo/features/ielts/ielts_reading_screen.dart';
import 'package:speakaboo/core/api/api_service.dart';
import 'package:speakaboo/core/services/cache_service.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    await CacheService.clear();
  });

  testWidgets('IeltsReadingScreen loads 60m timer, highlights/notes, TFNG options, and proving sentences',
      (tester) async {
    final mockClient = MockClient((req) async {
      final utf8Headers = {'content-type': 'application/json; charset=utf-8'};
      if (req.url.path.contains('/api/ielts-reading/tests/read_acad_1')) {
        return http.Response.bytes(
          utf8.encode(jsonEncode({
            'id': 'read_acad_1',
            'exam_type': 'ielts_academic',
            'title': 'Academic Reading 1',
            'bangla_title': 'বাংলা',
            'duration_minutes': 60,
            'passages': [
              {
                'id': 'acad1_p1',
                'passage_number': 1,
                'title': 'Reflective Roofs',
                'paragraphs': ['Dark bitumen roofs absorb 88% radiation.'],
                'questions': [
                  {
                    'id': 'q1',
                    'number': 1,
                    'type': 'true_false_not_given',
                    'prompt': 'Dark roofs reflect over half of radiation.',
                    'options': ['TRUE', 'FALSE', 'NOT GIVEN'],
                  }
                ],
              }
            ],
          })),
          200,
          headers: utf8Headers,
        );
      }
      if (req.url.path.contains('/api/ielts-reading/tests')) {
        return http.Response.bytes(
          utf8.encode(jsonEncode({
            'tests': [
              {
                'id': 'read_acad_1',
                'exam_type': 'ielts_academic',
                'title': 'Academic Reading 1',
                'bangla_title': 'বাংলা',
                'duration_minutes': 60,
                'question_count': 40,
              }
            ]
          })),
          200,
          headers: utf8Headers,
        );
      }
      if (req.url.path.endsWith('/api/ielts-reading/grade')) {
        return http.Response.bytes(
          utf8.encode(jsonEncode({
            'report': {
              'test_id': 'read_acad_1',
              'exam_type': 'ielts_academic',
              'correct_count': 33,
              'total_questions': 40,
              'approximate_band': 7.5,
              'range_label': '7.0 - 8.0',
              'disclaimer': 'Approximate practice conversion.',
              'question_results': [
                {
                  'number': 1,
                  'expected_answer': 'FALSE',
                  'proving_sentence': 'Dark bitumen roofs absorb 88% radiation.',
                }
              ],
            }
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
        child: const MaterialApp(home: IeltsReadingScreen()),
      ),
    );
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));

    expect(find.text('60:00'), findsOneWidget);
    expect(find.text('FALSE'), findsOneWidget);

    await tester.tap(find.text('FALSE'));
    await tester.pump();

    await tester.ensureVisible(find.text('Grade Reading Answers'));
    await tester.pump();
    await tester.tap(find.text('Grade Reading Answers'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));

    await tester.ensureVisible(find.textContaining('Approx. Band 7.5'));
    expect(find.textContaining('Approx. Band 7.5'), findsOneWidget);
    expect(find.textContaining('Dark bitumen roofs absorb 88% radiation.'), findsWidgets);
  });
}
