import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:speakaboo/screens/ielts_book_screen.dart';
import 'package:speakaboo/services/api_service.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
  });

  testWidgets('IELTS Book loads 7-step lessons, personalized grammar, 5-word vocab reuse & 6-step pronunciation',
      (tester) async {
    final mockClient = MockClient((request) async {
      if (request.url.path == '/api/book/catalog') {
        return http.Response.bytes(
          utf8.encode(jsonEncode({
            'lessons': [
              {
                'id': 'book_read_tfng',
                'skill': 'reading',
                'question_type': 'True / False / Not Given',
                'title': 'Distinguishing FALSE vs. NOT GIVEN',
                'bangla_summary': 'তথ্য বিপরীত হলে FALSE',
                'review_status': 'ai_checked',
                'lesson': 'TRUE matches passage; FALSE contradicts; NOT GIVEN lacks info.',
                'strategy': ['Check qualifying words carefully.'],
                'worked_example': {
                  'passage_snippet': 'Buses start at 7 AM on Sunday.',
                  'statement': 'Same as weekdays.',
                  'answer': 'FALSE',
                  'explanation': 'Weekdays start earlier.',
                },
                'weak_vs_strong': {
                  'weak': 'Guessing NOT GIVEN blindly.',
                  'strong': 'Locating direct contradiction.',
                  'why_better': 'Avoids synonym traps.',
                },
                'guided_practice': {
                  'passage': 'Attendance stayed unchanged.',
                  'question': 'Attendance doubled.',
                  'options': ['TRUE', 'FALSE', 'NOT GIVEN'],
                  'answer': 'FALSE',
                  'hint': 'Look at unchanged.',
                  'explanation': 'Unchanged contradicts doubled.',
                },
                'timed_test': {
                  'time_limit_seconds': 60,
                  'questions': [
                    {
                      'id': 'tf_1',
                      'prompt': 'Concerts need separate wristbands.',
                      'options': ['TRUE', 'FALSE', 'NOT GIVEN'],
                      'answer': 'FALSE',
                      'explanation': 'Separate wristband required.',
                    },
                  ],
                },
                'review_checklist': ['Checked quantifiers?'],
              },
            ],
            'vocab_loops': [
              {
                'id': 'vloop_urban_resilience',
                'title': 'Set 1: Resilient Cities',
                'bangla_title': 'সেট ১',
                'words': [
                  {
                    'word': 'mitigate',
                    'phonetic': '/m/',
                    'meaning_en': 'make less severe',
                    'meaning_bn': 'কমানো',
                    'collocations': ['mitigate risk'],
                    'example': 'Shade helps mitigate heat.',
                  },
                  {
                    'word': 'feasible',
                    'phonetic': '/f/',
                    'meaning_en': 'practical',
                    'meaning_bn': 'বাস্তবায়নযোগ্য',
                    'collocations': ['economically feasible'],
                    'example': 'Plan is feasible.',
                  },
                ],
                'story_en': 'Pragmatic drainage proves feasible to mitigate floods.',
                'story_bn': 'বাংলা গল্প।',
                'quiz': [
                  {
                    'id': 'vq1',
                    'prompt': 'Means practical?',
                    'options': ['feasible', 'mitigate'],
                    'answer': 'feasible',
                  },
                ],
                'reuse_prompt': 'Write 2 sentences reusing mitigate and feasible.',
              },
            ],
            'pronunciation_ladder': [
              {
                'step_number': 1,
                'stage_key': 'hear_difference',
                'title': '1. Hear the Difference',
                'bangla_tip': 'ধ্বনির পার্থক্য শুনুন',
                'practice_items': [
                  {'pair': 'vest / west', 'cue': 'Upper teeth vs rounded lips'},
                ],
                'honest_note': 'Pronunciation scoring not yet connected.',
              },
            ],
          })),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }

      if (request.url.path == '/api/book/grammar/u1') {
        return http.Response.bytes(
          utf8.encode(jsonEncode({
            'personalized': true,
            'note': 'Built from 1 logged personal error.',
            'modules': [
              {
                'category': 'article_usage',
                'title': 'Precision with Articles',
                'rule': 'Drop articles before uncountable general concepts.',
                'bangla_rule': 'নিয়ম',
                'fix_example': 'Education improves society.',
                'occurrences': 2,
                'your_recent_slips': [
                  {'original': 'The society needs', 'better': 'Society needs', 'count': 2},
                ],
              },
            ],
          })),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }

      if (request.url.path == '/api/book/vocab-loop/reuse') {
        return http.Response.bytes(
          utf8.encode(jsonEncode({
            'passed': true,
            'reused_words': ['mitigate', 'feasible'],
            'feedback': 'Great active reuse! Added to your Leitner SRS deck.',
            'saved_to_srs_count': 2,
          })),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }

      return http.Response('{}', 404);
    });

    final api = ApiService(baseUrl: 'http://test.local', client: mockClient);
    api.setAuthToken('test-token');

    await tester.pumpWidget(
      MaterialApp(
        home: IeltsBookScreen(
          api: api,
          userId: 'u1',
          banglaHelpOverride: true,
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Distinguishing FALSE vs. NOT GIVEN'), findsOneWidget);
    expect(find.text('1. Lesson Core'), findsOneWidget);
    expect(find.text('7. Self-Review Checklist'), findsOneWidget);

    await tester.tap(find.text('Grammar Path'));
    await tester.pumpAndSettle();
    expect(find.text('Personalized From Your Real Mistakes'), findsOneWidget);
    expect(find.textContaining('"The society needs"'), findsOneWidget);

    await tester.tap(find.text('Vocab Loop'));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.byType(TextField));
    await tester.enterText(
      find.byType(TextField),
      'Community drainage is feasible and can mitigate floods during monsoon season.',
    );
    await tester.ensureVisible(find.text('Verify Reuse & Save to SRS'));
    await tester.tap(find.text('Verify Reuse & Save to SRS'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Added to your Leitner SRS deck'), findsOneWidget);

    await tester.tap(find.text('Pronunciation Ladder'));
    await tester.pumpAndSettle();
    expect(find.text('6-Step Pronunciation Ladder'), findsOneWidget);
    expect(find.text('1. Hear the Difference'), findsOneWidget);
  });
}
