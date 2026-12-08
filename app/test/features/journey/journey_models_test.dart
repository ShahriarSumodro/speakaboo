import 'package:flutter_test/flutter_test.dart';
import 'package:speakaboo/data/models/course_models.dart';

Map<String, dynamic> _overview() => {
      'course_id': 'ielts_journey_v1',
      'title': 'Your IELTS Journey',
      'total_days': 90,
      'free_days': 2,
      'has_pass': false,
      'parts': [
        {
          'number': 1,
          'title': 'Foundations',
          'chapters': [
            {'id': 'ch01', 'title': 'Know the exam', 'first_day': 1, 'last_day': 7},
          ],
        },
      ],
      'days': [
        {'day': 1, 'topic_id': 'd1', 'title': 'One', 'kind': 'lesson', 'skill': 'strategy', 'minutes': 35, 'done': true, 'locked': false, 'notebook': {'rule': 'R1', 'rule_bn': 'বি১'}},
        {'day': 2, 'topic_id': 'd2', 'title': 'Two', 'kind': 'lesson', 'skill': 'strategy', 'minutes': 40, 'done': true, 'locked': false, 'notebook': {'rule': 'R2'}},
        {'day': 3, 'topic_id': 'd3', 'title': 'Three', 'kind': 'lesson', 'skill': 'vocabulary', 'minutes': 40, 'done': false, 'locked': true, 'notebook': null},
      ],
      'done_count': 2,
      'next_day': 3,
      'next_topic_id': 'd3',
    };

void main() {
  test('JourneyOverview parses days, progress and helpers', () {
    final j = JourneyOverview.fromJson(_overview());
    expect(j.totalDays, 90);
    expect(j.nextClass?.title, 'Three');
    expect(j.nextClass?.locked, isTrue);
    expect(j.notebook.map((e) => e.$1), [1, 2]);
    expect(j.notebook.first.$2.ruleBn, 'বি১');
    expect(j.freePartComplete, isTrue);
    expect(j.partForDay(5)?.title, 'Foundations');
    expect(j.chapterForDay(3)?.title, 'Know the exam');
    expect(j.dayFor(40), isNull);
  });

  test('TopicContent parses a class plan and listening scripts', () {
    final t = TopicContent.fromJson({
      'topic': {'id': 'd4', 'title': 'Listening', 'skill': 'listening', 'estimated_minutes': 40},
      'blocks': [
        {'id': 'b1', 'kind': 'rule', 'title': 'Predict', 'body_md': 'Predict the answer type.'},
      ],
      'explanations': [],
      'questions': [
        {
          'group_id': 'g1',
          'type': 'fill',
          'variant': {'id': 'a', 'stem': 'Day: ____', 'audio_script': 'It is now on Thursday.'},
        },
      ],
      'day': 4,
      'kind': 'lesson',
      'class_plan': {
        'can_do': ['Predict the answer type'],
        'warmup': {'prompt': 'Guess the type', 'options': ['A time'], 'reveal': 'A time.'},
        'guided': [
          {'prompt': 'p', 'hint': 'h', 'answer': 'a'},
        ],
        'flashcards': [
          {'front': 'predict', 'back': 'guess before'},
        ],
        'produce': {
          'mode': 'speak',
          'part': 'part1',
          'prompt': 'Leave a voicemail.',
          'target_seconds': 30,
          'checklist': ['one', 'two'],
          'model_answer': 'Hi, it is Rafi.',
          'ai_mark': false,
        },
        'notebook': {'rule': 'Predict, listen, wait.', 'rule_bn': 'অনুমান করুন'},
        'hook': 'Tomorrow: reading.',
      },
    });
    expect(t.day, 4);
    expect(t.questions.first.variant.isListening, isTrue);
    expect(t.classPlan?.warmup?.reveal, 'A time.');
    expect(t.classPlan?.produce?.isSpeaking, isTrue);
    expect(t.classPlan?.notebook.ruleBn, 'অনুমান করুন');
    expect(t.allExplanations.single.style, 'rule');
  });
}
