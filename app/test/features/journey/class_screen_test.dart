import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:provider/provider.dart';
import 'package:speakaboo/features/journey/class_screen.dart';
import 'package:speakaboo/core/api/api_service.dart';
import 'package:speakaboo/core/theme/speakaboo_theme.dart';

Map<String, dynamic> _block(String id, String kind, String title) =>
    {'id': id, 'kind': kind, 'title': title, 'body_md': '$title body text.', 'body_bn': 'বাংলা $title'};

final _topic = {
  'topic': {'id': 'day-03', 'title': 'Paraphrasing: the master skill', 'skill': 'vocabulary', 'estimated_minutes': 40, 'review_status': 'ai_checked'},
  'style': 'rule_first',
  'blocks': [_block('r1', 'rule', 'Same meaning, new words')],
  'explanations': [
    {'style': 'rule', 'title': 'Rule', 'blocks': [_block('r1', 'rule', 'Same meaning, new words')]},
    {'style': 'scenario', 'title': 'Directions to Farmgate', 'blocks': [_block('s1', 'example', 'Rafi explains the route')]},
    {'style': 'contrast', 'title': 'Bad vs good', 'blocks': [_block('c1', 'mistake', 'Wrong: the meaning changed')]},
  ],
  'questions': [
    {
      'group_id': 'g1',
      'type': 'mcq',
      'skill_tag': 'paraphrase',
      'variant': {'id': 'a', 'stem': 'Pick the paraphrase', 'options': ['One', 'Two', 'Three']},
    },
  ],
  'day': 3,
  'kind': 'lesson',
  'class_plan': {
    'can_do': ['Paraphrase a sentence'],
    'warmup': {'prompt': 'Say it differently', 'options': [], 'reveal': 'Traffic in Dhaka is heavy.'},
    'worked_example': {'title': 'Step by step', 'task': 'Paraphrase this', 'model': 'A model', 'notes': ['Note one']},
    'guided': [
      {'prompt': 'Try this one', 'hint': 'Use a noun', 'answer': 'There was a sharp increase.'},
    ],
    'flashcards': [
      {'front': 'synonym', 'back': 'A word with the same meaning', 'bn': 'সমার্থক'},
    ],
    'produce': {
      'mode': 'write',
      'prompt': 'Paraphrase both questions.',
      'min_words': 25,
      'checklist': ['Same meaning', 'Two tools'],
      'model_answer': 'A model paraphrase.',
      'ai_mark': false,
    },
    'notebook': {'rule': 'Paraphrase = same meaning, new words.', 'rule_bn': 'অর্থ একই'},
    'hook': 'Tomorrow in Listening.',
  },
};

Widget _app() {
  final client = MockClient((request) async {
    if (request.url.path == '/api/course/ielts_journey_v1/topics/day-03') {
      return http.Response.bytes(utf8.encode(jsonEncode(_topic)), 200, headers: {'content-type': 'application/json; charset=utf-8'});
    }
    return http.Response(jsonEncode({'detail': 'nope'}), 404);
  });
  final api = ApiService(baseUrl: 'http://localhost:8000', client: client, authToken: 'test-token');
  return Provider<ApiService>.value(
    value: api,
    child: MaterialApp(
      theme: SpeakabooTheme.theme,
      home: const ClassScreen(courseId: 'ielts_journey_v1', topicId: 'day-03'),
    ),
  );
}

Future<void> _settle(WidgetTester tester) async {
  for (var i = 0; i < 8; i++) {
    await tester.pump(const Duration(milliseconds: 100));
  }
}

void main() {
  testWidgets('A class walks through every step, with three ways to explain the lesson', (tester) async {
    tester.view.physicalSize = const Size(1080, 2400);
    tester.view.devicePixelRatio = 2.0;
    addTearDown(tester.view.reset);

    await tester.pumpWidget(_app());
    await _settle(tester);

    expect(find.text('Day 3'), findsOneWidget);
    expect(find.text('Paraphrasing: the master skill'), findsOneWidget);
    expect(find.text('Step 1 of 9'), findsOneWidget);

    Future<void> next() async {
      await tester.tap(find.text('Next'));
      await _settle(tester);
    }

    await next();
    expect(find.text('Say it differently'), findsOneWidget);
    await tester.tap(find.text('Show the answer'));
    await tester.pump();
    expect(find.text('Traffic in Dhaka is heavy.'), findsOneWidget);

    await next();
    expect(find.text('Same meaning, new words'), findsOneWidget);
    await tester.tap(find.text('Real-life story'));
    await tester.pump();
    expect(find.text('Rafi explains the route'), findsOneWidget);
    await tester.tap(find.text('Wrong vs right'));
    await tester.pump();
    expect(find.text('Wrong: the meaning changed'), findsOneWidget);

    await next();
    expect(find.text('Why it works'), findsOneWidget);
    await next();
    await tester.tap(find.text('Show hint'));
    await tester.pump();
    expect(find.text('Hint: Use a noun'), findsOneWidget);
    await next();
    await tester.tap(find.text('synonym'));
    await tester.pump(const Duration(milliseconds: 300));
    expect(find.text('A word with the same meaning'), findsOneWidget);
    await next();
    expect(find.text('Answered 0 of 1'), findsOneWidget);
    await next();
    expect(find.text('Paraphrase both questions.'), findsOneWidget);
    await next();
    expect(find.text('Almost there'), findsOneWidget);
    expect(find.text('Paraphrase = same meaning, new words.'), findsOneWidget);
    expect(find.text('Finish class'), findsOneWidget);
  });
}
