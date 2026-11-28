class BookWorkedExample {
  final String passageSnippet;
  final String statement;
  final String answer;
  final String explanation;

  const BookWorkedExample({
    required this.passageSnippet,
    required this.statement,
    required this.answer,
    required this.explanation,
  });

  factory BookWorkedExample.fromJson(Map<String, dynamic> json) {
    return BookWorkedExample(
      passageSnippet: (json['passage_snippet'] as String?) ?? '',
      statement: (json['statement'] as String?) ?? '',
      answer: (json['answer'] as String?) ?? '',
      explanation: (json['explanation'] as String?) ?? '',
    );
  }
}

class BookWeakVsStrong {
  final String weak;
  final String strong;
  final String whyBetter;

  const BookWeakVsStrong({
    required this.weak,
    required this.strong,
    required this.whyBetter,
  });

  factory BookWeakVsStrong.fromJson(Map<String, dynamic> json) {
    return BookWeakVsStrong(
      weak: (json['weak'] as String?) ?? '',
      strong: (json['strong'] as String?) ?? '',
      whyBetter: (json['why_better'] as String?) ?? '',
    );
  }
}

class BookGuidedPractice {
  final String passage;
  final String question;
  final List<String> options;
  final String answer;
  final String hint;
  final String explanation;

  const BookGuidedPractice({
    required this.passage,
    required this.question,
    required this.options,
    required this.answer,
    required this.hint,
    required this.explanation,
  });

  factory BookGuidedPractice.fromJson(Map<String, dynamic> json) {
    return BookGuidedPractice(
      passage: (json['passage'] as String?) ?? '',
      question: (json['question'] as String?) ?? '',
      options: List<String>.from(json['options'] ?? const <String>[]),
      answer: (json['answer'] as String?) ?? '',
      hint: (json['hint'] as String?) ?? '',
      explanation: (json['explanation'] as String?) ?? '',
    );
  }
}

class BookTimedQuestion {
  final String id;
  final String prompt;
  final List<String> options;
  final String answer;
  final String explanation;

  const BookTimedQuestion({
    required this.id,
    required this.prompt,
    required this.options,
    required this.answer,
    required this.explanation,
  });

  factory BookTimedQuestion.fromJson(Map<String, dynamic> json) {
    return BookTimedQuestion(
      id: (json['id'] as String?) ?? '',
      prompt: (json['prompt'] as String?) ?? '',
      options: List<String>.from(json['options'] ?? const <String>[]),
      answer: (json['answer'] as String?) ?? '',
      explanation: (json['explanation'] as String?) ?? '',
    );
  }
}

class BookTimedTest {
  final int timeLimitSeconds;
  final List<BookTimedQuestion> questions;

  const BookTimedTest({
    required this.timeLimitSeconds,
    required this.questions,
  });

  factory BookTimedTest.fromJson(Map<String, dynamic> json) {
    return BookTimedTest(
      timeLimitSeconds: (json['time_limit_seconds'] as num?)?.toInt() ?? 60,
      questions: (json['questions'] as List<dynamic>? ?? const [])
          .map((e) => BookTimedQuestion.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }
}

class BookLesson {
  final String id;
  final String skill;
  final String questionType;
  final String title;
  final String banglaSummary;
  final String reviewStatus;
  final String lesson;
  final List<String> strategy;
  final BookWorkedExample workedExample;
  final BookWeakVsStrong weakVsStrong;
  final BookGuidedPractice guidedPractice;
  final BookTimedTest timedTest;
  final List<String> reviewChecklist;

  const BookLesson({
    required this.id,
    required this.skill,
    required this.questionType,
    required this.title,
    required this.banglaSummary,
    required this.reviewStatus,
    required this.lesson,
    required this.strategy,
    required this.workedExample,
    required this.weakVsStrong,
    required this.guidedPractice,
    required this.timedTest,
    required this.reviewChecklist,
  });

  factory BookLesson.fromJson(Map<String, dynamic> json) {
    return BookLesson(
      id: (json['id'] as String?) ?? '',
      skill: (json['skill'] as String?) ?? '',
      questionType: (json['question_type'] as String?) ?? '',
      title: (json['title'] as String?) ?? '',
      banglaSummary: (json['bangla_summary'] as String?) ?? '',
      reviewStatus: (json['review_status'] as String?) ?? 'ai_checked',
      lesson: (json['lesson'] as String?) ?? '',
      strategy: List<String>.from(json['strategy'] ?? const <String>[]),
      workedExample: BookWorkedExample.fromJson(
        (json['worked_example'] as Map<String, dynamic>?) ?? const {},
      ),
      weakVsStrong: BookWeakVsStrong.fromJson(
        (json['weak_vs_strong'] as Map<String, dynamic>?) ?? const {},
      ),
      guidedPractice: BookGuidedPractice.fromJson(
        (json['guided_practice'] as Map<String, dynamic>?) ?? const {},
      ),
      timedTest: BookTimedTest.fromJson(
        (json['timed_test'] as Map<String, dynamic>?) ?? const {},
      ),
      reviewChecklist:
          List<String>.from(json['review_checklist'] ?? const <String>[]),
    );
  }
}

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
  final List<BookLesson> lessons;
  final List<VocabLoopSet> vocabLoops;
  final List<PronunciationLadderStep> pronunciationLadder;

  const BookCatalogResponse({
    required this.lessons,
    required this.vocabLoops,
    required this.pronunciationLadder,
  });

  factory BookCatalogResponse.fromJson(Map<String, dynamic> json) {
    return BookCatalogResponse(
      lessons: (json['lessons'] as List<dynamic>? ?? const [])
          .map((e) => BookLesson.fromJson(e as Map<String, dynamic>))
          .toList(),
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
