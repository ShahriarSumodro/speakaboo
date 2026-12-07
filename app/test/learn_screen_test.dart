import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:provider/provider.dart';
import 'package:speakaboo/models/course_models.dart';
import 'package:speakaboo/providers/auth_provider.dart';
import 'package:speakaboo/screens/learn_screen.dart';
import 'package:speakaboo/screens/topic_screen.dart';
import 'package:speakaboo/services/api_service.dart';
import 'package:speakaboo/theme/speakaboo_theme.dart';
import 'package:speakaboo/widgets/simple_markdown.dart';

Map<String, dynamic> _topicJson({String status = 'new'}) => {
      'id': 'tfng',
      'chapter_id': 'ch1',
      'order': 1,
      'skill': 'reading',
      'title': 'True / False / Not Given',
      'title_bn': '',
      'estimated_minutes': 12,
      'review_status': 'draft',
      'question_count': 3,
      'status': status,
      'answered': 0,
      'recent_accuracy': null,
    };

http.Response _json(Object body, [int code = 200]) =>
    http.Response(jsonEncode(body), code, headers: {'content-type': 'application/json; charset=utf-8'});

MockClient _client({bool wrongAnswer = true}) => MockClient((request) async {
      final path = request.url.path;
      if (path == '/api/course/list') {
        return _json({
          'courses': [
            {'id': 'c1', 'title': 'Sample Course'}
          ]
        });
      }
      if (path == '/api/course/c1') {
        return _json({
          'id': 'c1',
          'title': 'Sample Course',
          'description': '',
          'topic_count': 1,
          'mastered_count': 0,
          'chapters': [
            {
              'id': 'ch1',
              'title': 'Chapter 1: Reading',
              'title_bn': '',
              'topics': [_topicJson()]
            }
          ],
        });
      }
      if (path == '/api/course/c1/next-up') {
        return _json({
          'reason_code': 'new',
          'reason': 'Next topic in the course.',
          'topic': _topicJson(),
        });
      }
      if (path == '/api/course/c1/topics/tfng') {
        return _json({
          'topic': _topicJson(),
          'style': 'rule_first',
          'style_reason': 'Trying a new way of teaching to see what suits you.',
          'quiz_first': false,
          'blocks': [
            {'id': 'rule', 'kind': 'rule', 'title': 'The three-way test', 'body_md': '**TRUE** means the same.', 'body_bn': ''}
          ],
          'questions': [
            {
              'group_id': 'g1',
              'type': 'tfng',
              'skill_tag': 'x',
              'variant': {
                'id': 'a',
                'stem': 'The ferry runs all night.',
                'passage': 'The ferry stops at 7 p.m.',
                'options': ['TRUE', 'FALSE', 'NOT GIVEN'],
                'task_prompt': ''
              },
            }
          ],
        });
      }
      if (path == '/api/course/answer') {
        return _json({
          'correct': !wrongAnswer,
          'correct_answer': 'FALSE',
          'explanation': 'It stops at 7 p.m.',
        });
      }
      return _json({'detail': 'unexpected ${request.url}'}, 404);
    });

Widget _app(MockClient client, Widget home) {
  final api = ApiService(baseUrl: 'http://localhost:8000', client: client, authToken: 'test-token');
  final auth = AuthProvider(api: api);
  return MultiProvider(
    providers: [
      Provider<ApiService>.value(value: api),
      ChangeNotifierProvider<AuthProvider>.value(value: auth),
    ],
    child: MaterialApp(theme: SpeakabooTheme.theme, home: home),
  );
}

Future<void> _settle(WidgetTester tester) async {
  for (var i = 0; i < 6; i++) {
    await tester.pump(const Duration(milliseconds: 100));
  }
}

void main() {
  test('CourseDetail / TopicContent parse server JSON', () {
    final next = NextUp.fromJson({'reason_code': 'weak', 'reason': 'r', 'topic': _topicJson(status: 'weak')});
    expect(next.topic.status, 'weak');
    expect(next.reasonCode, 'weak');
  });

  test('SimpleMarkdown turns **bold** and *italic* into styled spans', () {
    final spans = SimpleMarkdown.spansFor('a **b** *c*', const TextStyle());
    final texts = spans.whereType<TextSpan>().map((s) => s.text).toList();
    expect(texts, ['a ', 'b', ' ', 'c']);
    expect((spans[1] as TextSpan).style!.fontWeight, FontWeight.w800);
    expect((spans[3] as TextSpan).style!.fontStyle, FontStyle.italic);
  });

  testWidgets('LearnScreen lists chapters and topics from the server', (tester) async {
    await tester.pumpWidget(_app(_client(), const LearnScreen()));
    await _settle(tester);
    expect(find.text('Sample Course'), findsOneWidget);
    expect(find.text('Chapter 1: Reading'), findsOneWidget);
    expect(find.text('True / False / Not Given'), findsWidgets);
    expect(find.text('NEW'), findsOneWidget);
  });

  testWidgets('LearnScreen shows a readable error when the server fails', (tester) async {
    final failing = MockClient((_) async => _json({'detail': 'Server is down'}, 503));
    await tester.pumpWidget(_app(failing, const LearnScreen()));
    await _settle(tester);
    expect(find.textContaining('busy right now'), findsOneWidget);
    expect(find.textContaining('Server is down'), findsNothing);
    expect(find.text('Refresh'), findsOneWidget);
  });

  testWidgets('TopicScreen shows lesson, grades an answer and reveals the explanation', (tester) async {
    await tester.pumpWidget(_app(_client(), const TopicScreen(courseId: 'c1', topicId: 'tfng')));
    await _settle(tester);
    expect(find.text('The three-way test'), findsOneWidget);
    expect(find.text('The ferry runs all night.'), findsOneWidget);

    await tester.tap(find.text('TRUE'));
    await _settle(tester);
    expect(find.textContaining('Not quite. Answer: FALSE'), findsOneWidget);
    expect(find.text('It stops at 7 p.m.'), findsOneWidget);
    expect(find.text('Explain simpler'), findsOneWidget);
  });
}
