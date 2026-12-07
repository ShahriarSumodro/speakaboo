/// Models for the Learn tab (Course > Chapter > Topic > adaptive questions).
/// No Flutter UI imports here (layering rule).
library;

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

class ChapterInfo {
  final String id;
  final String title;
  final String titleBn;
  final List<TopicSummary> topics;

  const ChapterInfo({required this.id, required this.title, required this.titleBn, required this.topics});

  factory ChapterInfo.fromJson(Map<String, dynamic> j) => ChapterInfo(
        id: j['id'] as String,
        title: j['title'] as String,
        titleBn: (j['title_bn'] as String?) ?? '',
        topics: ((j['topics'] as List<dynamic>?) ?? [])
            .map((t) => TopicSummary.fromJson(t as Map<String, dynamic>))
            .toList(),
      );
}

class CourseDetail {
  final String id;
  final String title;
  final String description;
  final int topicCount;
  final int masteredCount;
  final List<ChapterInfo> chapters;

  const CourseDetail({
    required this.id,
    required this.title,
    required this.description,
    required this.topicCount,
    required this.masteredCount,
    required this.chapters,
  });

  factory CourseDetail.fromJson(Map<String, dynamic> j) => CourseDetail(
        id: j['id'] as String,
        title: j['title'] as String,
        description: (j['description'] as String?) ?? '',
        topicCount: (j['topic_count'] as num?)?.toInt() ?? 0,
        masteredCount: (j['mastered_count'] as num?)?.toInt() ?? 0,
        chapters: ((j['chapters'] as List<dynamic>?) ?? [])
            .map((c) => ChapterInfo.fromJson(c as Map<String, dynamic>))
            .toList(),
      );
}

class NextUp {
  final String reasonCode;
  final String reason;
  final TopicSummary topic;

  const NextUp({required this.reasonCode, required this.reason, required this.topic});

  factory NextUp.fromJson(Map<String, dynamic> j) => NextUp(
        reasonCode: (j['reason_code'] as String?) ?? '',
        reason: (j['reason'] as String?) ?? '',
        topic: TopicSummary.fromJson(j['topic'] as Map<String, dynamic>),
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

class QuestionVariant {
  final String id;
  final String stem;
  final String passage;
  final List<String> options;
  final String taskPrompt;

  const QuestionVariant({
    required this.id,
    required this.stem,
    required this.passage,
    required this.options,
    required this.taskPrompt,
  });

  factory QuestionVariant.fromJson(Map<String, dynamic> j) => QuestionVariant(
        id: j['id'] as String,
        stem: j['stem'] as String,
        passage: (j['passage'] as String?) ?? '',
        options: ((j['options'] as List<dynamic>?) ?? []).map((o) => o as String).toList(),
        taskPrompt: (j['task_prompt'] as String?) ?? '',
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
  final List<CourseQuestion> questions;

  const TopicContent({
    required this.topic,
    required this.style,
    required this.styleReason,
    required this.quizFirst,
    required this.blocks,
    required this.questions,
  });

  factory TopicContent.fromJson(Map<String, dynamic> j) => TopicContent(
        topic: TopicSummary.fromJson(j['topic'] as Map<String, dynamic>),
        style: (j['style'] as String?) ?? 'rule_first',
        styleReason: (j['style_reason'] as String?) ?? '',
        quizFirst: (j['quiz_first'] as bool?) ?? false,
        blocks: ((j['blocks'] as List<dynamic>?) ?? [])
            .map((b) => LessonBlock.fromJson(b as Map<String, dynamic>))
            .toList(),
        questions: ((j['questions'] as List<dynamic>?) ?? [])
            .map((q) => CourseQuestion.fromJson(q as Map<String, dynamic>))
            .toList(),
      );
}

class AnswerResult {
  final bool correct;
  final String correctAnswer;
  final String explanation;

  const AnswerResult({required this.correct, required this.correctAnswer, required this.explanation});

  factory AnswerResult.fromJson(Map<String, dynamic> j) => AnswerResult(
        correct: j['correct'] as bool,
        correctAnswer: (j['correct_answer'] as String?) ?? '',
        explanation: (j['explanation'] as String?) ?? '',
      );
}

/// One step of today's lesson loop (Recall, Learn, Practise, Speak/Write, Fix it, Reflect).
class DailyStep {
  final String id;
  final String title;
  final String detail;
  final String target; // vocabulary | topic:<id> | learn | speaking | writing | reflect
  final bool done;
  final bool locked;

  const DailyStep({
    required this.id,
    required this.title,
    required this.detail,
    required this.target,
    required this.done,
    required this.locked,
  });

  factory DailyStep.fromJson(Map<String, dynamic> j) => DailyStep(
        id: (j['id'] as String?) ?? '',
        title: (j['title'] as String?) ?? '',
        detail: (j['detail'] as String?) ?? '',
        target: (j['target'] as String?) ?? '',
        done: (j['done'] as bool?) ?? false,
        locked: (j['locked'] as bool?) ?? false,
      );
}

class DailyPlan {
  final String date;
  final List<DailyStep> steps;
  final int doneCount;
  final int total;
  final bool allDone;
  final String reason;
  final String topicId;
  final int dueVocabCount;

  const DailyPlan({
    required this.date,
    required this.steps,
    required this.doneCount,
    required this.total,
    required this.allDone,
    required this.reason,
    required this.topicId,
    this.dueVocabCount = 0,
  });

  factory DailyPlan.fromJson(Map<String, dynamic> j) => DailyPlan(
        date: (j['date'] as String?) ?? '',
        steps: ((j['steps'] as List<dynamic>?) ?? [])
            .map((s) => DailyStep.fromJson(s as Map<String, dynamic>))
            .toList(),
        doneCount: (j['done_count'] as num?)?.toInt() ?? 0,
        total: (j['total'] as num?)?.toInt() ?? 0,
        allDone: (j['all_done'] as bool?) ?? false,
        reason: (j['reason'] as String?) ?? '',
        topicId: (j['topic_id'] as String?) ?? '',
        dueVocabCount: (j['due_vocab_count'] as num?)?.toInt() ?? 0,
      );
}

/// Band estimates over time for one skill.
class SkillTrend {
  final List<double> bands; // oldest first
  final double? latest;
  final double? change; // first -> latest, null until there are two marks

  const SkillTrend({required this.bands, required this.latest, required this.change});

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
      speaking: SkillTrend.fromJson((skills['speaking'] as Map<String, dynamic>?) ?? {}),
      writing: SkillTrend.fromJson((skills['writing'] as Map<String, dynamic>?) ?? {}),
    );
  }
}
