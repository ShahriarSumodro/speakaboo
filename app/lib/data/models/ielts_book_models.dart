class VocabLoopWord {
  final String word;
  final String phonetic;
  final String meaningEn;
  final String meaningBn;
  final List<String> collocations;
  final String example;

  const VocabLoopWord({
    required this.word,
    required this.phonetic,
    required this.meaningEn,
    required this.meaningBn,
    required this.collocations,
    required this.example,
  });

  factory VocabLoopWord.fromJson(Map<String, dynamic> json) {
    return VocabLoopWord(
      word: (json['word'] as String?) ?? '',
      phonetic: (json['phonetic'] as String?) ?? '',
      meaningEn: (json['meaning_en'] as String?) ?? '',
      meaningBn: (json['meaning_bn'] as String?) ?? '',
      collocations: List<String>.from(json['collocations'] ?? const <String>[]),
      example: (json['example'] as String?) ?? '',
    );
  }
}

class VocabQuizQuestion {
  final String id;
  final String prompt;
  final List<String> options;
  final String answer;

  const VocabQuizQuestion({
    required this.id,
    required this.prompt,
    required this.options,
    required this.answer,
  });

  factory VocabQuizQuestion.fromJson(Map<String, dynamic> json) {
    return VocabQuizQuestion(
      id: (json['id'] as String?) ?? '',
      prompt: (json['prompt'] as String?) ?? '',
      options: List<String>.from(json['options'] ?? const <String>[]),
      answer: (json['answer'] as String?) ?? '',
    );
  }
}

class VocabLoopSet {
  final String id;
  final String title;
  final String banglaTitle;
  final List<VocabLoopWord> words;
  final String storyEn;
  final String storyBn;
  final List<VocabQuizQuestion> quiz;
  final String reusePrompt;

  const VocabLoopSet({
    required this.id,
    required this.title,
    required this.banglaTitle,
    required this.words,
    required this.storyEn,
    required this.storyBn,
    required this.quiz,
    required this.reusePrompt,
  });

  factory VocabLoopSet.fromJson(Map<String, dynamic> json) {
    return VocabLoopSet(
      id: (json['id'] as String?) ?? '',
      title: (json['title'] as String?) ?? '',
      banglaTitle: (json['bangla_title'] as String?) ?? '',
      words: (json['words'] as List<dynamic>? ?? const [])
          .map((e) => VocabLoopWord.fromJson(e as Map<String, dynamic>))
          .toList(),
      storyEn: (json['story_en'] as String?) ?? '',
      storyBn: (json['story_bn'] as String?) ?? '',
      quiz: (json['quiz'] as List<dynamic>? ?? const [])
          .map((e) => VocabQuizQuestion.fromJson(e as Map<String, dynamic>))
          .toList(),
      reusePrompt: (json['reuse_prompt'] as String?) ?? '',
    );
  }
}

class VocabReuseResult {
  final bool passed;
  final List<String> reusedWords;
  final String feedback;
  final int savedToSrsCount;

  const VocabReuseResult({
    required this.passed,
    required this.reusedWords,
    required this.feedback,
    required this.savedToSrsCount,
  });

  factory VocabReuseResult.fromJson(Map<String, dynamic> json) {
    return VocabReuseResult(
      passed: (json['passed'] as bool?) ?? false,
      reusedWords: List<String>.from(json['reused_words'] ?? const <String>[]),
      feedback: (json['feedback'] as String?) ?? '',
      savedToSrsCount: (json['saved_to_srs_count'] as num?)?.toInt() ?? 0,
    );
  }
}

class PronunciationLadderStep {
  final int stepNumber;
  final String stageKey;
  final String title;
  final String banglaTip;
  final List<Map<String, String>> practiceItems;
  final String honestNote;

  const PronunciationLadderStep({
    required this.stepNumber,
    required this.stageKey,
    required this.title,
    required this.banglaTip,
    required this.practiceItems,
    required this.honestNote,
  });

  factory PronunciationLadderStep.fromJson(Map<String, dynamic> json) {
    final rawItems = (json['practice_items'] as List<dynamic>? ?? const []);
    final items = rawItems.map((entry) {
      final map = entry as Map<String, dynamic>;
      return map.map((k, v) => MapEntry(k, v.toString()));
    }).toList();

    return PronunciationLadderStep(
      stepNumber: (json['step_number'] as num?)?.toInt() ?? 1,
      stageKey: (json['stage_key'] as String?) ?? '',
      title: (json['title'] as String?) ?? '',
      banglaTip: (json['bangla_tip'] as String?) ?? '',
      practiceItems: items,
      honestNote: (json['honest_note'] as String?) ?? '',
    );
  }
}

class BookCatalogResponse {
  final List<VocabLoopSet> vocabLoops;
  final List<PronunciationLadderStep> pronunciationLadder;

  const BookCatalogResponse({
    required this.vocabLoops,
    required this.pronunciationLadder,
  });

  factory BookCatalogResponse.fromJson(Map<String, dynamic> json) {
    return BookCatalogResponse(
      vocabLoops: (json['vocab_loops'] as List<dynamic>? ?? const [])
          .map((e) => VocabLoopSet.fromJson(e as Map<String, dynamic>))
          .toList(),
      pronunciationLadder:
          (json['pronunciation_ladder'] as List<dynamic>? ?? const [])
              .map((e) =>
                  PronunciationLadderStep.fromJson(e as Map<String, dynamic>))
              .toList(),
    );
  }
}

class GrammarSlip {
  final String original;
  final String better;
  final int count;

  const GrammarSlip({
    required this.original,
    required this.better,
    required this.count,
  });

  factory GrammarSlip.fromJson(Map<String, dynamic> json) {
    return GrammarSlip(
      original: (json['original'] as String?) ?? '',
      better: (json['better'] as String?) ?? '',
      count: (json['count'] as num?)?.toInt() ?? 1,
    );
  }
}

class GrammarModule {
  final String category;
  final String title;
  final String rule;
  final String banglaRule;
  final String fixExample;
  final int occurrences;
  final List<GrammarSlip> yourRecentSlips;

  const GrammarModule({
    required this.category,
    required this.title,
    required this.rule,
    required this.banglaRule,
    required this.fixExample,
    required this.occurrences,
    required this.yourRecentSlips,
  });

  factory GrammarModule.fromJson(Map<String, dynamic> json) {
    return GrammarModule(
      category: (json['category'] as String?) ?? '',
      title: (json['title'] as String?) ?? '',
      rule: (json['rule'] as String?) ?? '',
      banglaRule: (json['bangla_rule'] as String?) ?? '',
      fixExample: (json['fix_example'] as String?) ?? '',
      occurrences: (json['occurrences'] as num?)?.toInt() ?? 0,
      yourRecentSlips: (json['your_recent_slips'] as List<dynamic>? ?? const [])
          .map((e) => GrammarSlip.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }
}

class GrammarPathResponse {
  final bool personalized;
  final String note;
  final List<GrammarModule> modules;

  const GrammarPathResponse({
    required this.personalized,
    required this.note,
    required this.modules,
  });

  factory GrammarPathResponse.fromJson(Map<String, dynamic> json) {
    return GrammarPathResponse(
      personalized: (json['personalized'] as bool?) ?? false,
      note: (json['note'] as String?) ?? '',
      modules: (json['modules'] as List<dynamic>? ?? const [])
          .map((e) => GrammarModule.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }
}
