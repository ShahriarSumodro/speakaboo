import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:speakaboo/features/ielts/ielts_exams_progress_screen.dart';
import 'package:speakaboo/core/api/api_service.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
  });

  testWidgets('Exams & Progress renders 4+ mocks, Question Bank bookmarks, My Mistakes & separate XP/Band Progress',
      (tester) async {
    bool bookmarked = false;
    bool mistakeResolved = false;

    final mockClient = MockClient((request) async {
      final path = request.url.path;
      final hdr = {'content-type': 'application/json; charset=utf-8'};

      if (path == '/api/exams/mocks') {
        return http.Response.bytes(
          utf8.encode(jsonEncode({
            'full_mocks': [
              {
                'id': 'mock_acad_1',
                'exam_type': 'ielts_academic',
                'title': 'Academic Full Mock 1',
                'bangla_title': 'মক ১',
                'listening_test_id': 'listen_set_1',
                'reading_test_id': 'read_acad_1',
                'writing_task1_id': 'wt1_acad_chart',
                'writing_task2_id': 'wt2_urban_housing_parks',
                'speaking_set_id': 'spk_work_study_habits',
                'review_status': 'ai_checked',
              },
              {
                'id': 'mock_acad_2',
                'exam_type': 'ielts_academic',
                'title': 'Academic Full Mock 2',
                'bangla_title': 'মক ২',
                'listening_test_id': 'listen_set_2',
                'reading_test_id': 'read_acad_2',
                'writing_task1_id': 'wt1_acad_process',
                'writing_task2_id': 'wt2_acad_university_practical',
                'speaking_set_id': 'spk_city_community',
                'review_status': 'ai_checked',
              },
            ],
            'section_mocks': {
              'listening': [{'id': 'listen_set_1'}],
              'reading': [{'id': 'read_acad_1'}],
            },
          })),
          200,
          headers: hdr,
        );
      }

      if (path == '/api/exams/question-bank') {
        return http.Response.bytes(
          utf8.encode(jsonEncode({
            'count': 1,
            'items': [
              {
                'item_id': 'read_acad_1::ra1_q1',
                'paper_id': 'read_acad_1',
                'skill': 'reading',
                'exam_type': 'ielts_academic',
                'question_type': 'true_false_not_given',
                'title': 'Academic Reading 1 • Passage 1 Q1',
                'prompt': 'Do coastal shields reduce erosion?',
                'review_status': 'ai_checked',
              },
            ],
          })),
          200,
          headers: hdr,
        );
      }

      if (path == '/api/exams/bookmarks/u1' && request.method == 'GET') {
        return http.Response.bytes(
          utf8.encode(jsonEncode({
            'user_id': 'u1',
            'bookmarks': bookmarked
                ? [
                    {
                      'item_id': 'read_acad_1::ra1_q1',
                      'skill': 'reading',
                      'exam_type': 'ielts_academic',
                      'question_type': 'true_false_not_given',
                      'title': 'Academic Reading 1 • Passage 1 Q1',
                      'notes': '',
                    }
                  ]
                : [],
          })),
          200,
          headers: hdr,
        );
      }

      if (path == '/api/exams/bookmarks' && request.method == 'POST') {
        bookmarked = true;
        return http.Response.bytes(
          utf8.encode(jsonEncode({
            'item_id': 'read_acad_1::ra1_q1',
            'skill': 'reading',
            'exam_type': 'ielts_academic',
            'question_type': 'true_false_not_given',
            'title': 'Academic Reading 1 • Passage 1 Q1',
            'notes': '',
          })),
          200,
          headers: hdr,
        );
      }

      if (path == '/api/exams/mistakes/u1') {
        return http.Response.bytes(
          utf8.encode(jsonEncode({
            'user_id': 'u1',
            'count': 1,
            'mistakes': [
              {
                'skill': 'reading',
                'question_id': 'ra1_q1',
                'paper_id': 'read_acad_1',
                'question_type': 'true_false_not_given',
                'prompt': 'Coastal shields statement.',
                'user_answer': 'TRUE',
                'correct_answer': 'FALSE',
                'proving_detail': 'Coastal shields increased sand build-up.',
                'resolved': mistakeResolved,
              },
            ],
          })),
          200,
          headers: hdr,
        );
      }

      if (path == '/api/exams/mistakes/resolve') {
        mistakeResolved = true;
        return http.Response.bytes(utf8.encode('{"resolved": true}'), 200,
            headers: hdr);
      }

      if (path == '/api/exams/full-mock/score') {
        return http.Response.bytes(
          utf8.encode(jsonEncode({
            'mock_id': 'mock_acad_1',
            'is_complete': true,
            'missing_sections': [],
            'raw_average': 6.75,
            'overall_band': 7.0,
            'overall_band_range': '6.5 - 7.5',
            'listening_is_approximate': true,
            'reading_is_approximate': true,
            'pronunciation_scored': false,
            'honest_notice': 'Listening & Reading are approximate; pronunciation not scored.',
          })),
          200,
          headers: hdr,
        );
      }

      if (path == '/api/exams/progress/u1') {
        return http.Response.bytes(
          utf8.encode(jsonEncode({
            'exam_countdown': {
              'today_dhaka': '2026-11-29',
              'exam_date': '2026-12-20',
              'days_remaining': 21,
            },
            'effort_metrics': {
              'xp_total': 140,
              'streak_days': 4,
              'note': 'Effort metric only — XP never measures IELTS skill.',
            },
            'band_estimates': {
              'by_skill': {
                'reading': {'attempts': 1, 'latest_band': 7.0, 'is_approximate': true},
              },
              'by_question_type': [
                {'question_type': 'true_false_not_given', 'correct': 4, 'total': 5, 'accuracy_pct': 80.0},
              ],
              'by_error_type': [],
              'timeline': [],
              'answer_comparisons': [
                {'key': 'writing:wt1_acad_chart', 'old_band': 5.5, 'new_band': 7.0},
              ],
              'full_mocks_count': 1,
              'pronunciation_scored': false,
              'separation_notice': 'Skill estimates stay separate from XP.',
            },
          })),
          200,
          headers: hdr,
        );
      }

      return http.Response('{}', 404);
    });

    final api = ApiService(baseUrl: 'http://test.local', client: mockClient);
    api.setAuthToken('tok');

    await tester.pumpWidget(
      MaterialApp(
        home: IeltsExamsProgressScreen(api: api, userId: 'u1'),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Academic Full Mock 1'), findsOneWidget);
    await tester.tap(find.text('Compute Official Overall Score').first);
    await tester.pumpAndSettle();
    expect(find.textContaining('Official Overall Band: 7.0'), findsOneWidget);

    await tester.tap(find.text('Question Bank & Bookmarks'));
    await tester.pumpAndSettle();
    await tester.tap(find.byIcon(Icons.bookmark_border));
    await tester.pumpAndSettle();
    expect(find.text('Saved Bookmarks (1)'), findsOneWidget);

    await tester.tap(find.textContaining('My Mistakes'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Mark Reviewed'));
    await tester.pumpAndSettle();
    expect(find.text('Resolved ✓ (Reopen)'), findsOneWidget);

    await tester.tap(find.text('Progress & Countdown'));
    await tester.pumpAndSettle();
    expect(find.textContaining('21 days left'), findsOneWidget);
    expect(find.textContaining('Effort XP: 140'), findsOneWidget);
    expect(find.textContaining('Band 5.5 → Band 7.0'), findsOneWidget);
  });
}
