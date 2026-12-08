/// The IELTS journey: a 90-day course read like a book, one class per day.
///
/// Mirrors `GET /api/course/{id}/journey` (the book outline + progress + notebook) and the
/// `class_plan` part of `GET /api/course/{id}/topics/{topic_id}` (one day's class).
library;

/// The course that powers the journey. Days 1-14 (Part 1) are free.
const String kJourneyCourseId = 'ielts_journey_v1';

List<String> _strings(dynamic v) => ((v as List<dynamic>?) ?? const []).map((e) => e.toString()).toList();

class ClassWarmup {
  final String prompt;
  final List<String> options;
  final String reveal;

  const ClassWarmup({required this.prompt, required this.options, required this.reveal});

  factory ClassWarmup.fromJson(Map<String, dynamic> j) => ClassWarmup(
        prompt: j['prompt'] as String,
        options: _strings(j['options']),
        reveal: j['reveal'] as String,
      );
}

class WorkedExample {
  final String title;
  final String task;
  final String model;
  final List<String> notes;

  const WorkedExample({required this.title, required this.task, required this.model, required this.notes});

  factory WorkedExample.fromJson(Map<String, dynamic> j) => WorkedExample(
        title: j['title'] as String,
        task: j['task'] as String,
        model: j['model'] as String,
        notes: _strings(j['notes']),
      );
}

class GuidedStep {
  final String prompt;
  final String hint;
  final String answer;

  const GuidedStep({required this.prompt, required this.hint, required this.answer});

  factory GuidedStep.fromJson(Map<String, dynamic> j) =>
      GuidedStep(prompt: j['prompt'] as String, hint: j['hint'] as String, answer: j['answer'] as String);
}

class Flashcard {
  final String front;
  final String back;
  final String bn;

  const Flashcard({required this.front, required this.back, required this.bn});

  factory Flashcard.fromJson(Map<String, dynamic> j) =>
      Flashcard(front: j['front'] as String, back: j['back'] as String, bn: (j['bn'] as String?) ?? '');
}

/// "Your turn": speak or write. Only full Speaking answers can be AI-marked ([aiMark]).
class ProduceTask {
  final String mode; // speak | write
  final String part; // '' | part1 | part2 | part3
  final String prompt;
  final int prepSeconds;
  final int targetSeconds;
  final int minWords;
  final List<String> checklist;
  final String modelAnswer;
  final bool aiMark;

  const ProduceTask({
    required this.mode,
    required this.part,
    required this.prompt,
    required this.prepSeconds,
    required this.targetSeconds,
    required this.minWords,
    required this.checklist,
    required this.modelAnswer,
    required this.aiMark,
  });

  bool get isSpeaking => mode == 'speak';

  factory ProduceTask.fromJson(Map<String, dynamic> j) => ProduceTask(
        mode: j['mode'] as String,
        part: (j['part'] as String?) ?? '',
        prompt: j['prompt'] as String,
        prepSeconds: (j['prep_seconds'] as num?)?.toInt() ?? 0,
        targetSeconds: (j['target_seconds'] as num?)?.toInt() ?? 0,
        minWords: (j['min_words'] as num?)?.toInt() ?? 0,
        checklist: _strings(j['checklist']),
        modelAnswer: (j['model_answer'] as String?) ?? '',
        aiMark: (j['ai_mark'] as bool?) ?? false,
      );
}

class NotebookCard {
  final String rule;
  final String ruleBn;

  const NotebookCard({required this.rule, required this.ruleBn});

  factory NotebookCard.fromJson(Map<String, dynamic> j) =>
      NotebookCard(rule: j['rule'] as String, ruleBn: (j['rule_bn'] as String?) ?? '');
}

/// Everything that makes a lesson feel like a real class.
class ClassPlan {
  final List<String> canDo;
  final ClassWarmup? warmup;
  final WorkedExample? workedExample;
  final List<GuidedStep> guided;
  final List<Flashcard> flashcards;
  final ProduceTask? produce;
  final NotebookCard notebook;
  final String hook;

  const ClassPlan({
    required this.canDo,
    required this.warmup,
    required this.workedExample,
    required this.guided,
    required this.flashcards,
    required this.produce,
    required this.notebook,
    required this.hook,
  });

  factory ClassPlan.fromJson(Map<String, dynamic> j) => ClassPlan(
        canDo: _strings(j['can_do']),
        warmup: j['warmup'] is Map<String, dynamic> ? ClassWarmup.fromJson(j['warmup'] as Map<String, dynamic>) : null,
        workedExample: j['worked_example'] is Map<String, dynamic>
            ? WorkedExample.fromJson(j['worked_example'] as Map<String, dynamic>)
            : null,
        guided: ((j['guided'] as List<dynamic>?) ?? [])
            .map((g) => GuidedStep.fromJson(g as Map<String, dynamic>))
            .toList(),
        flashcards: ((j['flashcards'] as List<dynamic>?) ?? [])
            .map((f) => Flashcard.fromJson(f as Map<String, dynamic>))
            .toList(),
        produce: j['produce'] is Map<String, dynamic> ? ProduceTask.fromJson(j['produce'] as Map<String, dynamic>) : null,
        notebook: NotebookCard.fromJson(j['notebook'] as Map<String, dynamic>),
        hook: (j['hook'] as String?) ?? '',
      );
}

class JourneyChapter {
  final String id;
  final String title;
  final int firstDay;
  final int lastDay;

  const JourneyChapter({required this.id, required this.title, required this.firstDay, required this.lastDay});

  factory JourneyChapter.fromJson(Map<String, dynamic> j) => JourneyChapter(
        id: j['id'] as String,
        title: j['title'] as String,
        firstDay: (j['first_day'] as num).toInt(),
        lastDay: (j['last_day'] as num).toInt(),
      );
}

class JourneyPart {
  final int number;
  final String title;
  final List<JourneyChapter> chapters;

  const JourneyPart({required this.number, required this.title, required this.chapters});

  factory JourneyPart.fromJson(Map<String, dynamic> j) => JourneyPart(
        number: (j['number'] as num).toInt(),
        title: j['title'] as String,
        chapters: ((j['chapters'] as List<dynamic>?) ?? [])
            .map((c) => JourneyChapter.fromJson(c as Map<String, dynamic>))
            .toList(),
      );
}

/// One written day (class) of the journey, with the learner's progress.
class JourneyDay {
  final int day;
  final String topicId;
  final String title;
  final String titleBn;
  final String kind; // lesson | mixed | checkpoint
  final String skill;
  final int minutes;
  final String chapterId;
  final String chapterTitle;
  final bool done;
  final bool locked;
  final NotebookCard? notebook; // only once the class is done

  const JourneyDay({
    required this.day,
    required this.topicId,
    required this.title,
    required this.titleBn,
    required this.kind,
    required this.skill,
    required this.minutes,
    required this.chapterId,
    required this.chapterTitle,
    required this.done,
    required this.locked,
    required this.notebook,
  });

  factory JourneyDay.fromJson(Map<String, dynamic> j) => JourneyDay(
        day: (j['day'] as num).toInt(),
        topicId: j['topic_id'] as String,
        title: j['title'] as String,
        titleBn: (j['title_bn'] as String?) ?? '',
        kind: (j['kind'] as String?) ?? 'lesson',
        skill: (j['skill'] as String?) ?? '',
        minutes: (j['minutes'] as num?)?.toInt() ?? 0,
        chapterId: (j['chapter_id'] as String?) ?? '',
        chapterTitle: (j['chapter_title'] as String?) ?? '',
        done: (j['done'] as bool?) ?? false,
        locked: (j['locked'] as bool?) ?? false,
        notebook: j['notebook'] is Map<String, dynamic> ? NotebookCard.fromJson(j['notebook'] as Map<String, dynamic>) : null,
      );
}

class JourneyOverview {
  final String courseId;
  final String title;
  final int totalDays;
  final int freeDays;
  final bool hasPass;
  final List<JourneyPart> parts;
  final List<JourneyDay> days;
  final int doneCount;
  final int? nextDay;
  final String? nextTopicId;

  const JourneyOverview({
    required this.courseId,
    required this.title,
    required this.totalDays,
    required this.freeDays,
    required this.hasPass,
    required this.parts,
    required this.days,
    required this.doneCount,
    required this.nextDay,
    required this.nextTopicId,
  });

  factory JourneyOverview.fromJson(Map<String, dynamic> j) => JourneyOverview(
        courseId: j['course_id'] as String,
        title: j['title'] as String,
        totalDays: (j['total_days'] as num).toInt(),
        freeDays: (j['free_days'] as num?)?.toInt() ?? 0,
        hasPass: (j['has_pass'] as bool?) ?? false,
        parts: ((j['parts'] as List<dynamic>?) ?? [])
            .map((p) => JourneyPart.fromJson(p as Map<String, dynamic>))
            .toList(),
        days: ((j['days'] as List<dynamic>?) ?? [])
            .map((d) => JourneyDay.fromJson(d as Map<String, dynamic>))
            .toList(),
        doneCount: (j['done_count'] as num?)?.toInt() ?? 0,
        nextDay: (j['next_day'] as num?)?.toInt(),
        nextTopicId: j['next_topic_id'] as String?,
      );

  /// The written class for [day], or null if that day is not written yet.
  JourneyDay? dayFor(int day) {
    for (final d in days) {
      if (d.day == day) return d;
    }
    return null;
  }

  /// The class the learner should take next (null when it is not written yet).
  JourneyDay? get nextClass => nextDay == null ? null : dayFor(nextDay!);

  bool get notStarted => doneCount == 0;

  /// Part 1 is complete once every free day is done (the moment the IELTS Pass is offered).
  bool get freePartComplete => freeDays > 0 && days.where((d) => d.day <= freeDays).every((d) => d.done) && days.any((d) => d.day == freeDays);

  /// Notebook cards earned so far, in day order.
  List<(int, NotebookCard)> get notebook => [
        for (final d in days)
          if (d.notebook != null) (d.day, d.notebook!),
      ];

  JourneyPart? partForDay(int day) {
    for (final p in parts) {
      for (final c in p.chapters) {
        if (day >= c.firstDay && day <= c.lastDay) return p;
      }
    }
    return null;
  }

  JourneyChapter? chapterForDay(int day) {
    for (final p in parts) {
      for (final c in p.chapters) {
        if (day >= c.firstDay && day <= c.lastDay) return c;
      }
    }
    return null;
  }
}
