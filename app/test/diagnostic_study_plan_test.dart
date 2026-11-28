import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:speakaboo/models/diagnostic_models.dart';
import 'package:speakaboo/providers/auth_provider.dart';
import 'package:speakaboo/screens/onboarding_screen.dart';
import 'package:speakaboo/services/api_service.dart';
import 'package:speakaboo/services/cache_service.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    await CacheService.clear();
  });

  test('DiagnosticEvaluation & StudyPlanResponse parse band range & adaptive tasks cleanly', () {
    final ev = DiagnosticEvaluation.fromJson({
      'persisted': false,
      'diagnostic': {
        'overall_range_label': '5.5 - 6.5',
        'overall_complete': true,
        'overall_note': 'Estimated range',
        'pronunciation_scored': false,
        'weak_skills': ['listening', 'writing', 'reading', 'speaking'],
        'skills': {
          'listening': {
            'skill': 'listening',
            'sufficient_evidence': true,
            'band_low': 5.0,
            'band_high': 6.0,
            'range_label': '5.0 - 6.0',
            'reason': 'Approximate score',
            'weak_areas': ['Form completion'],
          },
        },
      },
      'study_plan': {
        'user_id': 'guest_preview',
        'date': '2026-11-28',
        'exam_type': 'ielts_academic',
        'target_band': 8.0,
        'exam_date': '2026-12-20',
        'days_remaining': 22,
        'phase_label': 'Skill Sharpening & Error Reduction',
        'daily_minutes_goal': 45,
        'planned_minutes': 35,
        'bangla_help_enabled': true,
        'weak_skills': ['listening', 'writing'],
        'diagnostic_overall_range': '5.5 - 6.5',
        'completed_count': 0,
        'total_count': 1,
        'today_tasks': [
          {
            'id': 'today_listening_forms',
            'skill': 'listening',
            'title': 'Listening: Form & Map Detail Practice',
            'bangla_hint': 'মনোযোগ দিয়ে তথ্য ও সংখ্যা শুনে শূন্যস্থান পূরণ',
            'minutes': 10,
            'reason': 'Priority weak skill (diagnostic 5.0 - 6.0)',
            'route_hint': 'listening',
            'completed': false,
          }
        ],
      },
    });

    expect(ev.overallRangeLabel, '5.5 - 6.5');
    expect(ev.pronunciationScored, isFalse);
    expect(ev.skills['listening']?.bandLow, 5.0);
    expect(ev.studyPlan.daysRemaining, 22);
    expect(ev.studyPlan.todayTasks.first.skill, 'listening');
    expect(ev.studyPlan.todayTasks.first.banglaHint, isNotEmpty);
  });

  test('ApiService fetches tracks, diagnostic items, and try-before-signup preview', () async {
    final mockClient = MockClient((req) async {
      final utf8Headers = {'content-type': 'application/json; charset=utf-8'};
      if (req.url.path.endsWith('/api/diagnostic/tracks')) {
        return http.Response.bytes(
          utf8.encode(jsonEncode({
            'tracks': [
              {
                'id': 'ielts_academic',
                'name': 'IELTS Academic',
                'short_name': 'Academic',
                'target_default': 8.0,
                'status': 'active',
                'summary': 'Academic',
                'bangla_summary': 'বাংলা',
              }
            ]
          })),
          200,
          headers: utf8Headers,
        );
      }
      if (req.url.path.endsWith('/api/diagnostic/items')) {
        return http.Response.bytes(
          utf8.encode(jsonEncode({
            'exam_type': 'ielts_academic',
            'reading': {'title': 'Cool Cities', 'passage': 'Text', 'questions': []},
            'listening': {'title': 'Study Pod', 'script': 'Script', 'questions': []},
            'writing': {'prompt': 'Write opinion', 'bangla_prompt': 'লিখুন'},
            'speaking': {'prompt': 'Speak about skill', 'bangla_prompt': 'বলুন'},
          })),
          200,
          headers: utf8Headers,
        );
      }
      if (req.url.path.endsWith('/api/study-plan/preview')) {
        return http.Response.bytes(
          utf8.encode(jsonEncode({
            'user_id': 'guest_preview',
            'date': '2026-11-28',
            'exam_type': 'ielts_general',
            'target_band': 7.5,
            'exam_date': '',
            'daily_minutes_goal': 30,
            'planned_minutes': 20,
            'bangla_help_enabled': false,
            'weak_skills': ['speaking', 'writing'],
            'completed_count': 0,
            'total_count': 0,
            'today_tasks': [],
          })),
          200,
          headers: utf8Headers,
        );
      }
      return http.Response('Not found', 404);
    });

    final api = ApiService(baseUrl: 'http://localhost:8000', client: mockClient);
    final tracks = await api.getDiagnosticTracks();
    expect(tracks.length, 1);
    expect(tracks.first.id, 'ielts_academic');

    final pkg = await api.getDiagnosticItems(examType: 'ielts_academic');
    expect(pkg.readingTitle, 'Cool Cities');

    final preview = await api.previewStudyPlan(
      examType: 'ielts_general',
      targetBand: 7.5,
      banglaHelpEnabled: false,
    );
    expect(preview.examType, 'ielts_general');
    expect(preview.banglaHelpEnabled, isFalse);
  });

  testWidgets('OnboardingScreen supports IELTS target/Bangla/minutes + Try Before Sign-Up', (tester) async {
    final mockClient = MockClient((req) async {
      return http.Response(jsonEncode({'status': 'ok'}), 200);
    });
    final api = ApiService(baseUrl: 'http://localhost:8000', client: mockClient);
    final auth = AuthProvider(api: api);
    addTearDown(auth.dispose);

    bool finished = false;
    await tester.pumpWidget(
      MultiProvider(
        providers: [
          Provider<ApiService>.value(value: api),
          ChangeNotifierProvider<AuthProvider>.value(value: auth),
        ],
        child: MaterialApp(
          home: OnboardingScreen(onFinish: () => finished = true),
        ),
      ),
    );

    expect(find.text('IELTS General'), findsOneWidget);
    expect(find.text('8.0'), findsOneWidget);
    expect(find.text('30 min'), findsOneWidget);
    expect(find.text('4-Skill Diagnostic'), findsOneWidget);
    expect(find.text('Try Before Sign-Up'), findsOneWidget);

    await tester.ensureVisible(find.text('Try Before Sign-Up'));
    await tester.pump();
    await tester.tap(find.text('Try Before Sign-Up'));
    expect(finished, isTrue);
  });
}
