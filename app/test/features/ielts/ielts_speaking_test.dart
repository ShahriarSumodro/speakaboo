import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:speakaboo/core/state/auth_provider.dart';
import 'package:speakaboo/features/ielts/ielts_speaking_screen.dart';
import 'package:speakaboo/core/api/api_service.dart';
import 'package:speakaboo/core/services/cache_service.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    await CacheService.clear();
  });

  testWidgets('IeltsSpeakingScreen supports Part 2 timer, Learn/Mock toggle, and honest Pronunciation not scored report',
      (tester) async {
    final mockClient = MockClient((req) async {
      final utf8Headers = {'content-type': 'application/json; charset=utf-8'};
      if (req.url.path.endsWith('/api/ielts-speaking/sets')) {
        return http.Response.bytes(
          utf8.encode(jsonEncode({
            'sets': [
              {
                'id': 'spk_work_study_habits',
                'title': 'Daily Focus & Study Habits',
                'theme': 'Work & Study',
                'bangla_summary': 'বাংলা সারাংশ',
                'part1': ['Do you prefer morning study?'],
                'part2': {
                  'topic': 'Describe a skill you improved.',
                  'bullets': ['what it was', 'how you practiced'],
                  'prep_seconds': 60,
                  'talk_max_seconds': 120,
                  'bangla_cue': 'বাংলা কিউ',
                },
                'part3': ['Why do adults struggle with new skills?'],
              }
            ],
            'read_aloud_scripts': [
              {
                'id': 'ra1',
                'title': 'Urban Trees',
                'focus': 'Stress',
                'text': 'Trees keep streets cool.',
                'stress_tips': ['Stress cool'],
                'bangla_tip': 'বাংলা',
              }
            ],
          })),
          200,
          headers: utf8Headers,
        );
      }
      if (req.url.path.endsWith('/api/ielts-speaking/evaluate')) {
        return http.Response.bytes(
          utf8.encode(jsonEncode({
            'attempt_id': 'a1',
            'report': {
              'sufficient_evidence': true,
              'word_count': 48,
              'range_label': '6.5 - 7.5',
              'reason': 'Pronunciation not scored — Fluency, Vocabulary, Grammar only.',
              'pronunciation_scored': false,
              'criteria': {
                'fluency_and_coherence': {
                  'scored': true,
                  'band': 7.0,
                  'range_label': '6.5 - 7.5',
                  'evidence': ['Initially I struggled with clear pacing'],
                  'note': 'Good linking words.',
                },
                'pronunciation': {
                  'scored': false,
                  'range_label': 'Not scored',
                  'evidence': [],
                  'note': 'Pronunciation not scored until a provider is connected.',
                },
              },
              'fixes': [
                {
                  'quote': 'clear pacing',
                  'issue': 'Expand explanation with an example',
                  'improved': 'steady, measured pacing across complex clauses',
                }
              ],
              'band8_sample': 'Initially I struggled with organizing my thoughts quickly.',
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
        child: const MaterialApp(home: IeltsSpeakingScreen()),
      ),
    );
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));

    expect(find.text('Start 1-Min Prep'), findsOneWidget);
    expect(find.text('Start 2-Min Talk'), findsOneWidget);
    expect(find.text('Stuck? Get Sentence Starters'), findsOneWidget);

    // Switching to Mock Mode hides Stuck button
    await tester.tap(find.text('Mock Mode (Exam Timing)'));
    await tester.pump();
    expect(find.text('Stuck? Get Sentence Starters'), findsNothing);

    await tester.enterText(find.byType(TextField).first, 'Initially I struggled with clear pacing every evening.');
    await tester.scrollUntilVisible(find.widgetWithText(FilledButton, 'Evaluate Speaking'), 200, scrollable: find.byType(Scrollable).first);
    await tester.pump();
    await tester.tap(find.text('Evaluate Speaking'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));

    await tester.ensureVisible(find.text('Estimated Band Range: 6.5 - 7.5'));
    await tester.pump();
    expect(find.text('Estimated Band Range: 6.5 - 7.5'), findsOneWidget);
    await tester.ensureVisible(find.text('PRONUNCIATION: Not scored'));
    await tester.pump();
    expect(find.text('PRONUNCIATION: Not scored'), findsOneWidget);
    await tester.ensureVisible(find.text('Try Again'));
    await tester.pump();
    expect(find.text('Try Again'), findsOneWidget);
  });
}
