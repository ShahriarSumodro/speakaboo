/// Pure Dart models for IELTS Listening (4 parts, 40 questions, mock plays-once, transcripts & explanations).
library;

class ListeningSummary {
  final String id;
  final String title;
  final String banglaTitle;
  final int partsCount;
  final int questionCount;

  const ListeningSummary({
    required this.id,
    required this.title,
    required this.banglaTitle,
    required this.partsCount,
    required this.questionCount,
  });

  factory ListeningSummary.fromJson(Map<String, dynamic> json) {
    return ListeningSummary(
      id: (json['id'] as String?) ?? '',
      title: (json['title'] as String?) ?? '',
      banglaTitle: (json['bangla_title'] as String?) ?? '',
      partsCount: (json['parts_count'] as int?) ?? 4,
      questionCount: (json['question_count'] as int?) ?? 40,
    );
  }
}

class ListeningQuestion {
  final String id;
  final int number;
  final String type;
  final String prompt;
  final List<String> options;

  const ListeningQuestion({
    required this.id,
    required this.number,
    required this.type,
    required this.prompt,
    required this.options,
  });

  factory ListeningQuestion.fromJson(Map<String, dynamic> json) {
    return ListeningQuestion(
      id: (json['id'] as String?) ?? '',
      number: (json['number'] as int?) ?? 1,
      type: (json['type'] as String?) ?? 'short_answer',
      prompt: (json['prompt'] as String?) ?? '',
      options: (json['options'] as List<dynamic>? ?? []).map((e) => e.toString()).toList(),
    );
  }
}

class ListeningPart {
  final int partNumber;
  final String title;
  final String context;
  final int maxPlays;
  final List<ListeningQuestion> questions;
  final List<Map<String, dynamic>> segments;

  const ListeningPart({
    required this.partNumber,
    required this.title,
    required this.context,
    required this.maxPlays,
    required this.questions,
    required this.segments,
  });

  factory ListeningPart.fromJson(Map<String, dynamic> json) {
    return ListeningPart(
      partNumber: (json['part_number'] as int?) ?? 1,
      title: (json['title'] as String?) ?? '',
      context: (json['context'] as String?) ?? '',
      maxPlays: (json['max_plays'] as int?) ?? 99,
      questions: (json['questions'] as List<dynamic>? ?? [])
          .map((e) => ListeningQuestion.fromJson(e as Map<String, dynamic>))
          .toList(),
      segments: (json['segments'] as List<dynamic>? ?? []).cast<Map<String, dynamic>>(),
    );
  }
}

class ListeningTestPaper {
  final String id;
  final String title;
  final String banglaTitle;
  final String mode;
  final bool playsOnceEnforced;
  final List<ListeningPart> parts;

  const ListeningTestPaper({
    required this.id,
    required this.title,
    required this.banglaTitle,
    required this.mode,
    required this.playsOnceEnforced,
    required this.parts,
  });

  factory ListeningTestPaper.fromJson(Map<String, dynamic> json) {
    return ListeningTestPaper(
      id: (json['id'] as String?) ?? '',
      title: (json['title'] as String?) ?? '',
      banglaTitle: (json['bangla_title'] as String?) ?? '',
      mode: (json['mode'] as String?) ?? 'learn',
      playsOnceEnforced: (json['plays_once_enforced'] as bool?) ?? false,
      parts: (json['parts'] as List<dynamic>? ?? [])
          .map((e) => ListeningPart.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }
}

class ListeningGradeReport {
  final String testId;
  final int correctCount;
  final int totalQuestions;
  final double approximateBand;
  final String rangeLabel;
  final String disclaimer;
  final List<Map<String, dynamic>> questionResults;
  final List<Map<String, dynamic>> transcripts;

  const ListeningGradeReport({
    required this.testId,
    required this.correctCount,
    required this.totalQuestions,
    required this.approximateBand,
    required this.rangeLabel,
    required this.disclaimer,
    required this.questionResults,
    required this.transcripts,
  });

  factory ListeningGradeReport.fromJson(Map<String, dynamic> json) {
    return ListeningGradeReport(
      testId: (json['test_id'] as String?) ?? '',
      correctCount: (json['correct_count'] as int?) ?? 0,
      totalQuestions: (json['total_questions'] as int?) ?? 40,
      approximateBand: ((json['approximate_band'] as num?) ?? 4.0).toDouble(),
      rangeLabel: (json['range_label'] as String?) ?? '',
      disclaimer: (json['disclaimer'] as String?) ?? '',
      questionResults: (json['question_results'] as List<dynamic>? ?? []).cast<Map<String, dynamic>>(),
      transcripts: (json['transcripts'] as List<dynamic>? ?? []).cast<Map<String, dynamic>>(),
    );
  }
}
