class QuestionBankItem {
  final String itemId;
  final String paperId;
  final String skill;
  final String examType;
  final String questionType;
  final String title;
  final String prompt;
  final String reviewStatus;

  const QuestionBankItem({
    required this.itemId,
    required this.paperId,
    required this.skill,
    required this.examType,
    required this.questionType,
    required this.title,
    required this.prompt,
    required this.reviewStatus,
  });

  factory QuestionBankItem.fromJson(Map<String, dynamic> json) {
    return QuestionBankItem(
      itemId: (json['item_id'] as String?) ?? '',
      paperId: (json['paper_id'] as String?) ?? '',
      skill: (json['skill'] as String?) ?? '',
      examType: (json['exam_type'] as String?) ?? '',
      questionType: (json['question_type'] as String?) ?? '',
      title: (json['title'] as String?) ?? '',
      prompt: (json['prompt'] as String?) ?? '',
      reviewStatus: (json['review_status'] as String?) ?? 'ai_checked',
    );
  }
}

class FullMockSet {
  final String id;
  final String examType;
  final String title;
  final String banglaTitle;
  final String listeningTestId;
  final String readingTestId;
  final String writingTask1Id;
  final String writingTask2Id;
  final String speakingSetId;
  final String reviewStatus;

  const FullMockSet({
    required this.id,
    required this.examType,
    required this.title,
    required this.banglaTitle,
    required this.listeningTestId,
    required this.readingTestId,
    required this.writingTask1Id,
    required this.writingTask2Id,
    required this.speakingSetId,
    required this.reviewStatus,
  });

  factory FullMockSet.fromJson(Map<String, dynamic> json) {
    return FullMockSet(
      id: (json['id'] as String?) ?? '',
      examType: (json['exam_type'] as String?) ?? '',
      title: (json['title'] as String?) ?? '',
      banglaTitle: (json['bangla_title'] as String?) ?? '',
      listeningTestId: (json['listening_test_id'] as String?) ?? '',
      readingTestId: (json['reading_test_id'] as String?) ?? '',
      writingTask1Id: (json['writing_task1_id'] as String?) ?? '',
      writingTask2Id: (json['writing_task2_id'] as String?) ?? '',
      speakingSetId: (json['speaking_set_id'] as String?) ?? '',
      reviewStatus: (json['review_status'] as String?) ?? 'ai_checked',
    );
  }
}

class MocksCatalogResponse {
  final List<FullMockSet> fullMocks;
  final Map<String, List<Map<String, dynamic>>> sectionMocks;

  const MocksCatalogResponse({
    required this.fullMocks,
    required this.sectionMocks,
  });

  factory MocksCatalogResponse.fromJson(Map<String, dynamic> json) {
    final full = (json['full_mocks'] as List<dynamic>? ?? const [])
        .map((e) => FullMockSet.fromJson(e as Map<String, dynamic>))
        .toList();
    final rawSec = (json['section_mocks'] as Map<String, dynamic>? ?? const {});
    final sec = <String, List<Map<String, dynamic>>>{};
    for (final entry in rawSec.entries) {
      sec[entry.key] = (entry.value as List<dynamic>? ?? const [])
          .map((e) => Map<String, dynamic>.from(e as Map))
          .toList();
    }
    return MocksCatalogResponse(fullMocks: full, sectionMocks: sec);
  }
}

class FullMockScoreResult {
  final String mockId;
  final bool isComplete;
  final List<String> missingSections;
  final double? rawAverage;
  final double? overallBand;
  final String? overallBandRange;
  final bool listeningIsApproximate;
  final bool readingIsApproximate;
  final bool pronunciationScored;
  final String honestNotice;

  const FullMockScoreResult({
    required this.mockId,
    required this.isComplete,
    required this.missingSections,
    required this.rawAverage,
    required this.overallBand,
    required this.overallBandRange,
    required this.listeningIsApproximate,
    required this.readingIsApproximate,
    required this.pronunciationScored,
    required this.honestNotice,
  });

  factory FullMockScoreResult.fromJson(Map<String, dynamic> json) {
    return FullMockScoreResult(
      mockId: (json['mock_id'] as String?) ?? '',
      isComplete: (json['is_complete'] as bool?) ?? false,
      missingSections:
          List<String>.from(json['missing_sections'] ?? const <String>[]),
      rawAverage: (json['raw_average'] as num?)?.toDouble(),
      overallBand: (json['overall_band'] as num?)?.toDouble(),
      overallBandRange: json['overall_band_range'] as String?,
      listeningIsApproximate:
          (json['listening_is_approximate'] as bool?) ?? true,
      readingIsApproximate: (json['reading_is_approximate'] as bool?) ?? true,
      pronunciationScored: (json['pronunciation_scored'] as bool?) ?? false,
      honestNotice: (json['honest_notice'] as String?) ?? '',
    );
  }
}

class QuestionBookmark {
  final String itemId;
  final String skill;
  final String examType;
  final String questionType;
  final String title;
  final String notes;

  const QuestionBookmark({
    required this.itemId,
    required this.skill,
    required this.examType,
    required this.questionType,
    required this.title,
    required this.notes,
  });

  factory QuestionBookmark.fromJson(Map<String, dynamic> json) {
    return QuestionBookmark(
      itemId: (json['item_id'] as String?) ?? '',
      skill: (json['skill'] as String?) ?? '',
      examType: (json['exam_type'] as String?) ?? '',
      questionType: (json['question_type'] as String?) ?? '',
      title: (json['title'] as String?) ?? '',
      notes: (json['notes'] as String?) ?? '',
    );
  }
}

class ExamMistakeItem {
  final String skill;
  final String questionId;
  final String paperId;
  final String questionType;
  final String prompt;
  final String userAnswer;
  final String correctAnswer;
  final String provingDetail;
  final bool resolved;

  const ExamMistakeItem({
    required this.skill,
    required this.questionId,
    required this.paperId,
    required this.questionType,
    required this.prompt,
    required this.userAnswer,
    required this.correctAnswer,
    required this.provingDetail,
    required this.resolved,
  });

  factory ExamMistakeItem.fromJson(Map<String, dynamic> json) {
    return ExamMistakeItem(
      skill: (json['skill'] as String?) ?? '',
      questionId: (json['question_id'] as String?) ?? '',
      paperId: (json['paper_id'] as String?) ?? '',
      questionType: (json['question_type'] as String?) ?? '',
      prompt: (json['prompt'] as String?) ?? '',
      userAnswer: (json['user_answer'] as String?) ?? '',
      correctAnswer: (json['correct_answer'] as String?) ?? '',
      provingDetail: (json['proving_detail'] as String?) ?? '',
      resolved: (json['resolved'] as bool?) ?? false,
    );
  }
}

class ExamProgressAnalytics {
  final String todayDhaka;
  final String examDate;
  final int? daysRemaining;
  final int xpTotal;
  final int streakDays;
  final String effortNote;
  final Map<String, Map<String, dynamic>> bySkill;
  final List<Map<String, dynamic>> byQuestionType;
  final List<Map<String, dynamic>> byErrorType;
  final List<Map<String, dynamic>> timeline;
  final List<Map<String, dynamic>> answerComparisons;
  final int fullMocksCount;
  final bool pronunciationScored;
  final String separationNotice;

  const ExamProgressAnalytics({
    required this.todayDhaka,
    required this.examDate,
    required this.daysRemaining,
    required this.xpTotal,
    required this.streakDays,
    required this.effortNote,
    required this.bySkill,
    required this.byQuestionType,
    required this.byErrorType,
    required this.timeline,
    required this.answerComparisons,
    required this.fullMocksCount,
    required this.pronunciationScored,
    required this.separationNotice,
  });

  factory ExamProgressAnalytics.fromJson(Map<String, dynamic> json) {
    final countdown =
        (json['exam_countdown'] as Map<String, dynamic>?) ?? const {};
    final effort =
        (json['effort_metrics'] as Map<String, dynamic>?) ?? const {};
    final bands =
        (json['band_estimates'] as Map<String, dynamic>?) ?? const {};

    final rawSkills = (bands['by_skill'] as Map<String, dynamic>?) ?? const {};
    final parsedSkills = <String, Map<String, dynamic>>{};
    for (final entry in rawSkills.entries) {
      parsedSkills[entry.key] = Map<String, dynamic>.from(entry.value as Map);
    }

    return ExamProgressAnalytics(
      todayDhaka: (countdown['today_dhaka'] as String?) ?? '',
      examDate: (countdown['exam_date'] as String?) ?? '',
      daysRemaining: (countdown['days_remaining'] as num?)?.toInt(),
      xpTotal: (effort['xp_total'] as num?)?.toInt() ?? 0,
      streakDays: (effort['streak_days'] as num?)?.toInt() ?? 0,
      effortNote: (effort['note'] as String?) ?? '',
      bySkill: parsedSkills,
      byQuestionType: (bands['by_question_type'] as List<dynamic>? ?? const [])
          .map((e) => Map<String, dynamic>.from(e as Map))
          .toList(),
      byErrorType: (bands['by_error_type'] as List<dynamic>? ?? const [])
          .map((e) => Map<String, dynamic>.from(e as Map))
          .toList(),
      timeline: (bands['timeline'] as List<dynamic>? ?? const [])
          .map((e) => Map<String, dynamic>.from(e as Map))
          .toList(),
      answerComparisons:
          (bands['answer_comparisons'] as List<dynamic>? ?? const [])
              .map((e) => Map<String, dynamic>.from(e as Map))
              .toList(),
      fullMocksCount: (bands['full_mocks_count'] as num?)?.toInt() ?? 0,
      pronunciationScored: (bands['pronunciation_scored'] as bool?) ?? false,
      separationNotice: (bands['separation_notice'] as String?) ?? '',
    );
  }
}
