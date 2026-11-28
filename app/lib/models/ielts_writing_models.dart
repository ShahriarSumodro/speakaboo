/// Pure Dart models for IELTS Writing (Academic Task 1 chart/process/map, General letter, Task 2 essay).
library;

class WritingTaskItem {
  final String id;
  final String examType;
  final int taskNumber;
  final String visualType;
  final String title;
  final int minWords;
  final int recommendedMinutes;
  final String prompt;
  final String banglaHint;
  final Map<String, dynamic> visualData;

  const WritingTaskItem({
    required this.id,
    required this.examType,
    required this.taskNumber,
    required this.visualType,
    required this.title,
    required this.minWords,
    required this.recommendedMinutes,
    required this.prompt,
    required this.banglaHint,
    required this.visualData,
  });

  factory WritingTaskItem.fromJson(Map<String, dynamic> json) {
    return WritingTaskItem(
      id: (json['id'] as String?) ?? '',
      examType: (json['exam_type'] as String?) ?? 'ielts_academic',
      taskNumber: (json['task_number'] as int?) ?? 1,
      visualType: (json['visual_type'] as String?) ?? 'essay',
      title: (json['title'] as String?) ?? '',
      minWords: (json['min_words'] as int?) ?? 150,
      recommendedMinutes: (json['recommended_minutes'] as int?) ?? 20,
      prompt: (json['prompt'] as String?) ?? '',
      banglaHint: (json['bangla_hint'] as String?) ?? '',
      visualData: (json['visual_data'] as Map<String, dynamic>? ?? {}),
    );
  }
}

class WritingLineFix {
  final int lineNumber;
  final String original;
  final String issue;
  final String improved;

  const WritingLineFix({
    required this.lineNumber,
    required this.original,
    required this.issue,
    required this.improved,
  });

  factory WritingLineFix.fromJson(Map<String, dynamic> json) {
    return WritingLineFix(
      lineNumber: (json['line_number'] as int?) ?? 1,
      original: (json['original'] as String?) ?? '',
      issue: (json['issue'] as String?) ?? '',
      improved: (json['improved'] as String?) ?? '',
    );
  }
}

class WritingEvaluationReport {
  final bool sufficientEvidence;
  final String taskId;
  final int taskNumber;
  final int wordCount;
  final int minWords;
  final bool belowMinWords;
  final String rangeLabel;
  final String reason;
  final Map<String, Map<String, dynamic>> criteria;
  final List<WritingLineFix> lineFixes;
  final String band8Sample;

  const WritingEvaluationReport({
    required this.sufficientEvidence,
    required this.taskId,
    required this.taskNumber,
    required this.wordCount,
    required this.minWords,
    required this.belowMinWords,
    required this.rangeLabel,
    required this.reason,
    required this.criteria,
    required this.lineFixes,
    required this.band8Sample,
  });

  factory WritingEvaluationReport.fromJson(Map<String, dynamic> json) {
    final rawCriteria = (json['criteria'] as Map<String, dynamic>? ?? {});
    final cMap = <String, Map<String, dynamic>>{};
    rawCriteria.forEach((k, v) {
      if (v is Map<String, dynamic>) cMap[k] = v;
    });

    return WritingEvaluationReport(
      sufficientEvidence: (json['sufficient_evidence'] as bool?) ?? false,
      taskId: (json['task_id'] as String?) ?? '',
      taskNumber: (json['task_number'] as int?) ?? 1,
      wordCount: (json['word_count'] as int?) ?? 0,
      minWords: (json['min_words'] as int?) ?? 150,
      belowMinWords: (json['below_min_words'] as bool?) ?? false,
      rangeLabel: (json['range_label'] as String?) ?? 'Too short to score',
      reason: (json['word_count_note'] as String?) ?? (json['reason'] as String?) ?? '',
      criteria: cMap,
      lineFixes: (json['line_fixes'] as List<dynamic>? ?? [])
          .map((e) => WritingLineFix.fromJson(e as Map<String, dynamic>))
          .toList(),
      band8Sample: (json['band8_sample'] as String?) ?? '',
    );
  }
}

class WritingEvalResponse {
  final String? attemptId;
  final WritingEvaluationReport report;
  final Map<String, dynamic>? comparison;

  const WritingEvalResponse({
    this.attemptId,
    required this.report,
    this.comparison,
  });

  factory WritingEvalResponse.fromJson(Map<String, dynamic> json) {
    return WritingEvalResponse(
      attemptId: json['attempt_id'] as String?,
      report: WritingEvaluationReport.fromJson((json['report'] as Map<String, dynamic>? ?? {})),
      comparison: json['comparison'] as Map<String, dynamic>?,
    );
  }
}
