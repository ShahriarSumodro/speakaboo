import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:speakaboo/core/state/auth_provider.dart';
import 'package:speakaboo/features/ielts/ielts_listening_screen.dart';
import 'package:speakaboo/core/api/api_service.dart';
import 'package:speakaboo/core/services/audio_service.dart';
import 'package:speakaboo/core/services/cache_service.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    await CacheService.clear();
  });

  testWidgets('IeltsListeningScreen enforces mock plays-once audio lock and displays approximate band',
      (tester) async {
    final mockClient = MockClient((req) async {
      final utf8Headers = {'content-type': 'application/json; charset=utf-8'};
      if (req.url.path.endsWith('/api/ielts-listening/tests')) {
        return http.Response.bytes(
          utf8.encode(jsonEncode({
            'tests': [
              {
                'id': 'listen_set_1',
                'title': 'Listening Test 1',
                'bangla_title': 'বাংলা',
                'parts_count': 4,
                'question_count': 40,
              }
            ]
          })),
          200,
          headers: utf8Headers,
        );
      }
      if (req.url.path.contains('/api/ielts-listening/tests/listen_set_1')) {
        final isMock = req.url.queryParameters['mode'] == 'mock';
        return http.Response.bytes(
          utf8.encode(jsonEncode({
            'id': 'listen_set_1',
            'title': 'Listening Test 1',
            'bangla_title': 'বাংলা',
            'mode': isMock ? 'mock' : 'learn',
            'plays_once_enforced': isMock,
            'parts': [
              {
                'part_number': 1,
                'title': 'Part 1: Cycle Club',
                'context': 'Registration call',
                'max_plays': isMock ? 1 : 99,
                'questions': [
                  {
                    'id': 'q1',
                    'number': 1,
                    'type': 'form_completion',
                    'prompt': 'Applicant surname: Tariq ____',
                    'options': [],
                  }
                ],
              }
            ],
          })),
          200,
          headers: utf8Headers,
        );
      }
      if (req.url.path.endsWith('/api/ielts-listening/part-audio')) {
        return http.Response.bytes([0x52, 0x49, 0x46, 0x46], 200, headers: {'content-type': 'audio/wav'});
      }
      if (req.url.path.endsWith('/api/ielts-listening/grade')) {
        return http.Response.bytes(
          utf8.encode(jsonEncode({
            'report': {
              'test_id': 'listen_set_1',
              'correct_count': 32,
              'total_questions': 40,
              'approximate_band': 7.5,
              'range_label': '7.0 - 8.0',
              'disclaimer': 'Approximate practice conversion.',
              'question_results': [
                {'number': 1, 'expected_answer': 'Hossain', 'explanation': 'Stated in call.'}
              ],
              'transcripts': [],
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
          ChangeNotifierProvider<AudioService>(create: (_) => AudioService()),
        ],
        child: const MaterialApp(home: IeltsListeningScreen()),
      ),
    );
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));

    await tester.tap(find.text('Mock Mode (Plays Once)'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));

    await tester.tap(find.text('Play Part 1 Audio'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));

    expect(find.text('Mock Audio Played (1/1 Limit)'), findsOneWidget);

    await tester.tap(find.text('Submit & View Transcripts'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));

    expect(find.textContaining('Approx. Band 7.5'), findsOneWidget);
  });
}
