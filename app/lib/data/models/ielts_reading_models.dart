/// Pure Dart models for IELTS Reading (Academic & General, 40 Qs, 60 min, highlights/notes & proving sentences).
library;

class ReadingSummary {
  final String id;
  final String examType;
  final String title;
  final String banglaTitle;
  final int durationMinutes;
  final int questionCount;

  const ReadingSummary({
    required this.id,
    required this.examType,
    required this.title,
    required this.banglaTitle,
    required this.durationMinutes,
    required this.questionCount,
  });

  factory ReadingSummary.fromJson(Map<String, dynamic> json) {
    return ReadingSummary(
      id: (json['id'] as String?) ?? '',
      examType: (json['exam_type'] as String?) ?? 'ielts_academic',
      title: (json['title'] as String?) ?? '',
      banglaTitle: (json['bangla_title'] as String?) ?? '',
      durationMinutes: (json['duration_minutes'] as int?) ?? 60,
      questionCount: (json['question_count'] as int?) ?? 40,
    );
  }
}

class ReadingQuestion {
  final String id;
  final int number;
  final String type;
  final String prompt;
  final List<String> options;

  const ReadingQuestion({
    required this.id,
    required this.number,
    required this.type,
    required this.prompt,
    required this.options,
  });

  factory ReadingQuestion.fromJson(Map<String, dynamic> json) {
    return ReadingQuestion(
      id: (json['id'] as String?) ?? '',
      number: (json['number'] as int?) ?? 1,
      type: (json['type'] as String?) ?? 'short_answer',
      prompt: (json['prompt'] as String?) ?? '',
      options: (json['options'] as List<dynamic>? ?? []).map((e) => e.toString()).toList(),
    );
  }
}

class ReadingPassage {
  final String id;
  final int passageNumber;
  final String title;
  final List<String> paragraphs;
  final List<ReadingQuestion> questions;

  const ReadingPassage({
    required this.id,
    required this.passageNumber,
    required this.title,
    required this.paragraphs,
    required this.questions,
  });

  factory ReadingPassage.fromJson(Map<String, dynamic> json) {
    return ReadingPassage(
      id: (json['id'] as String?) ?? '',
      passageNumber: (json['passage_number'] as int?) ?? 1,
      title: (json['title'] as String?) ?? '',
      paragraphs: (json['paragraphs'] as List<dynamic>? ?? []).map((e) => e.toString()).toList(),
      questions: (json['questions'] as List<dynamic>? ?? [])
          .map((q) => ReadingQuestion.fromJson(q as Map<String, dynamic>))
          .toList(),
    );
  }
}

class ReadingTestPaper {
  final String id;
  final String examType;
  final String title;
  final String banglaTitle;
  final int durationMinutes;
  final List<ReadingPassage> passages;

  const ReadingTestPaper({
    required this.id,
    required this.examType,
    required this.title,
    required this.banglaTitle,
    required this.durationMinutes,
    required this.passages,
  });

  factory ReadingTestPaper.fromJson(Map<String, dynamic> json) {
    return ReadingTestPaper(
      id: (json['id'] as String?) ?? '',
      examType: (json['exam_type'] as String?) ?? 'ielts_academic',
      title: (json['title'] as String?) ?? '',
      banglaTitle: (json['bangla_title'] as String?) ?? '',
      durationMinutes: (json['duration_minutes'] as int?) ?? 60,
      passages: (json['passages'] as List<dynamic>? ?? [])
          .map((p) => ReadingPassage.fromJson(p as Map<String, dynamic>))
          .toList(),
    );
  }
}

class ReadingGradeReport {
  final String testId;
  final String examType;
  final int correctCount;
  final int totalQuestions;
  final double approximateBand;
  final String rangeLabel;
  final String disclaimer;
  final List<Map<String, dynamic>> questionResults;

  const ReadingGradeReport({
    required this.testId,
    required this.examType,
    required this.correctCount,
    required this.totalQuestions,
    required this.approximateBand,
    required this.rangeLabel,
    required this.disclaimer,
    required this.questionResults,
  });

  factory ReadingGradeReport.fromJson(Map<String, dynamic> json) {
    return ReadingGradeReport(
      testId: (json['test_id'] as String?) ?? '',
      examType: (json['exam_type'] as String?) ?? 'ielts_academic',
      correctCount: (json['correct_count'] as int?) ?? 0,
      totalQuestions: (json['total_questions'] as int?) ?? 40,
      approximateBand: ((json['approximate_band'] as num?) ?? 4.0).toDouble(),
      rangeLabel: (json['range_label'] as String?) ?? '',
      disclaimer: (json['disclaimer'] as String?) ?? '',
      questionResults: (json['question_results'] as List<dynamic>? ?? []).cast<Map<String, dynamic>>(),
    );
  }
}
