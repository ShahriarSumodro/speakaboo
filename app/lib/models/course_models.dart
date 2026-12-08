/// Models for a journey class (Topic > lesson styles > adaptive questions) and the band trend.
/// No Flutter UI imports here (layering rule).
library;

import 'journey_models.dart';

export 'journey_models.dart';

class TopicSummary {
  final String id;
  final String title;
  final String titleBn;
  final String skill;
  final int estimatedMinutes;
  final int questionCount;
  final String status; // new | learning | weak | mastered
  final int answered;
  final double? recentAccuracy;
  final String reviewStatus;

  const TopicSummary({
    required this.id,
    required this.title,
    required this.titleBn,
    required this.skill,
    required this.estimatedMinutes,
    required this.questionCount,
    required this.status,
    required this.answered,
    required this.recentAccuracy,
    required this.reviewStatus,
  });

  factory TopicSummary.fromJson(Map<String, dynamic> j) => TopicSummary(
    id: j['id'] as String,
    title: j['title'] as String,
    titleBn: (j['title_bn'] as String?) ?? '',
    skill: (j['skill'] as String?) ?? '',
    estimatedMinutes: (j['estimated_minutes'] as num?)?.toInt() ?? 10,
    questionCount: (j['question_count'] as num?)?.toInt() ?? 0,
    status: (j['status'] as String?) ?? 'new',
    answered: (j['answered'] as num?)?.toInt() ?? 0,
    recentAccuracy: (j['recent_accuracy'] as num?)?.toDouble(),
    reviewStatus: (j['review_status'] as String?) ?? 'draft',
  );
}

class LessonBlock {
  final String id;
  final String kind; // rule | example | tip | mistake | practice_note
  final String title;
  final String bodyMd;
  final String bodyBn;

  const LessonBlock({
    required this.id,
    required this.kind,
    required this.title,
    required this.bodyMd,
    required this.bodyBn,
  });

  factory LessonBlock.fromJson(Map<String, dynamic> j) => LessonBlock(
    id: j['id'] as String,
    kind: j['kind'] as String,
    title: j['title'] as String,
    bodyMd: j['body_md'] as String,
    bodyBn: (j['body_bn'] as String?) ?? '',
  );
}

/// One complete way of teaching the same topic (rule | scenario | contrast). Written offline, switched on-device.
class Explanation {
  final String style;
  final String title;
  final List<LessonBlock> blocks;

  const Explanation({
    required this.style,
    required this.title,
    required this.blocks,
  });

  factory Explanation.fromJson(Map<String, dynamic> j) => Explanation(
    style: j['style'] as String,
    title: (j['title'] as String?) ?? '',
    blocks: ((j['blocks'] as List<dynamic>?) ?? [])
        .map((b) => LessonBlock.fromJson(b as Map<String, dynamic>))
        .toList(),
  );

  /// Label shown on the lesson style chips.
  String get label => switch (style) {
    'scenario' => 'Real-life example',
    'contrast' => 'Wrong vs right',
    _ => 'Step by step',
  };
}

class QuestionVariant {
  final String id;
  final String stem;
  final String passage;
  final List<String> options;
  final String taskPrompt;

  /// Listening only: read aloud on the device; the text stays hidden until the learner has answered.
  final String audioScript;

  const QuestionVariant({
    required this.id,
    required this.stem,
    required this.passage,
    required this.options,
    required this.taskPrompt,
    this.audioScript = '',
  });

  bool get isListening => audioScript.isNotEmpty;

  factory QuestionVariant.fromJson(Map<String, dynamic> j) => QuestionVariant(
    id: j['id'] as String,
    stem: j['stem'] as String,
    passage: (j['passage'] as String?) ?? '',
    options: ((j['options'] as List<dynamic>?) ?? [])
        .map((o) => o as String)
        .toList(),
    taskPrompt: (j['task_prompt'] as String?) ?? '',
    audioScript: (j['audio_script'] as String?) ?? '',
  );
}

class CourseQuestion {
  final String groupId;
  final String type; // mcq | tfng | ynng | fill | speak | write
  final String skillTag;
  final QuestionVariant variant;

  const CourseQuestion({
    required this.groupId,
    required this.type,
    required this.skillTag,
    required this.variant,
  });

  bool get isAutoGraded => type != 'speak' && type != 'write';

  factory CourseQuestion.fromJson(Map<String, dynamic> j) => CourseQuestion(
    groupId: j['group_id'] as String,
    type: j['type'] as String,
    skillTag: (j['skill_tag'] as String?) ?? '',
    variant: QuestionVariant.fromJson(j['variant'] as Map<String, dynamic>),
  );
}

class TopicContent {
  final TopicSummary topic;
  final String style;
  final String styleReason;
  final bool quizFirst;
  final List<LessonBlock> blocks;
  final List<Explanation> explanations;
  final List<CourseQuestion> questions;

  /// Journey classes only: the day number, the kind of class and the full class plan.
  final int? day;
  final String kind; // lesson | mixed | checkpoint
  final ClassPlan? classPlan;

  const TopicContent({
    required this.topic,
    required this.style,
    required this.styleReason,
    required this.quizFirst,
    required this.blocks,
    required this.explanations,
    required this.questions,
    this.day,
    this.kind = 'lesson',
    this.classPlan,
  });

  /// Every teaching style for this topic. Falls back to the default blocks for older content.
  List<Explanation> get allExplanations => explanations.isNotEmpty
      ? explanations
      : [Explanation(style: 'rule', title: topic.title, blocks: blocks)];

  factory TopicContent.fromJson(Map<String, dynamic> j) => TopicContent(
    topic: TopicSummary.fromJson(j['topic'] as Map<String, dynamic>),
    style: (j['style'] as String?) ?? 'rule_first',
    styleReason: (j['style_reason'] as String?) ?? '',
    quizFirst: (j['quiz_first'] as bool?) ?? false,
    blocks: ((j['blocks'] as List<dynamic>?) ?? [])
        .map((b) => LessonBlock.fromJson(b as Map<String, dynamic>))
        .toList(),
    explanations: ((j['explanations'] as List<dynamic>?) ?? [])
        .map((e) => Explanation.fromJson(e as Map<String, dynamic>))
        .toList(),
    questions: ((j['questions'] as List<dynamic>?) ?? [])
        .map((q) => CourseQuestion.fromJson(q as Map<String, dynamic>))
        .toList(),
    day: (j['day'] as num?)?.toInt(),
    kind: (j['kind'] as String?) ?? 'lesson',
    classPlan: j['class_plan'] is Map<String, dynamic>
        ? ClassPlan.fromJson(j['class_plan'] as Map<String, dynamic>)
        : null,
  );
}

class AnswerResult {
  final bool correct;
  final String correctAnswer;
  final String explanation;

  const AnswerResult({
    required this.correct,
    required this.correctAnswer,
    required this.explanation,
  });

  factory AnswerResult.fromJson(Map<String, dynamic> j) => AnswerResult(
    correct: j['correct'] as bool,
    correctAnswer: (j['correct_answer'] as String?) ?? '',
    explanation: (j['explanation'] as String?) ?? '',
  );
}

/// Band estimates over time for one skill.
class SkillTrend {
  final List<double> bands; // oldest first
  final double? latest;
  final double? change; // first -> latest, null until there are two marks

  const SkillTrend({
    required this.bands,
    required this.latest,
    required this.change,
  });

  factory SkillTrend.fromJson(Map<String, dynamic> j) => SkillTrend(
    bands: ((j['points'] as List<dynamic>?) ?? [])
        .map((p) => ((p as Map<String, dynamic>)['band'] as num).toDouble())
        .toList(),
    latest: (j['latest'] as num?)?.toDouble(),
    change: (j['change'] as num?)?.toDouble(),
  );
}

class BandTrend {
  final SkillTrend speaking;
  final SkillTrend writing;

  const BandTrend({required this.speaking, required this.writing});

  factory BandTrend.fromJson(Map<String, dynamic> j) {
    final skills = (j['skills'] as Map<String, dynamic>?) ?? {};
    return BandTrend(
      speaking: SkillTrend.fromJson(
        (skills['speaking'] as Map<String, dynamic>?) ?? {},
      ),
      writing: SkillTrend.fromJson(
        (skills['writing'] as Map<String, dynamic>?) ?? {},
      ),
    );
  }
}
