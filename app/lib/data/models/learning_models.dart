/// Learning models: Missions, Streak, Progress, Scenarios, Topics, Shadowing, Vocabulary.
library;

class LearningProgress {
  final String userId;
  final String level;
  final int xp;
  final int totalWordsSpoken;
  final int streakDays;
  final double weeklyMinutes;
  final double accuracyScore;

  LearningProgress({
    required this.userId,
    required this.level,
    required this.xp,
    required this.totalWordsSpoken,
    required this.streakDays,
    required this.weeklyMinutes,
    required this.accuracyScore,
  });

  factory LearningProgress.fromJson(Map<String, dynamic> json) {
    final rawLevel = json['level'];
    final levelStr = rawLevel is int
        ? 'Level $rawLevel'
        : (rawLevel?.toString() ?? 'beginner');
    return LearningProgress(
      userId: json['user_id'] ?? '',
      level: levelStr,
      xp: json['xp'] ?? 0,
      totalWordsSpoken: json['total_words_spoken'] ?? 0,
      streakDays: json['streak_days'] ?? json['current_streak'] ?? 0,
      weeklyMinutes: (json['weekly_minutes'] ?? 0).toDouble(),
      accuracyScore: (json['accuracy_score'] ?? 0).toDouble(),
    );
  }
}

class ShadowingItem {
  final String id;
  final String title;
  final String difficulty;
  final String targetText;
  final String referenceAudioUrl;
  final List<double> speedOptions;

  ShadowingItem({
    required this.id,
    required this.title,
    required this.difficulty,
    required this.targetText,
    required this.referenceAudioUrl,
    required this.speedOptions,
  });

  factory ShadowingItem.fromJson(Map<String, dynamic> json) {
    return ShadowingItem(
      id: json['id'] ?? '',
      title: json['title'] ?? '',
      difficulty: json['difficulty'] ?? 'beginner',
      targetText: json['target_text'] ?? '',
      referenceAudioUrl: json['reference_audio_url'] ?? '',
      speedOptions: (json['speed_options'] as List<dynamic>?)
              ?.map((s) => (s as num).toDouble())
              .toList() ??
          [0.8, 1.0, 1.2],
    );
  }
}

class VocabCard {
  final String id;
  final String word;
  final String definition;
  final String example;
  final int box;
  final String nextReview;
  final bool mastered;
  final double easeFactor;
  final int repetitions;

  VocabCard({
    required this.id,
    required this.word,
    required this.definition,
    required this.example,
    required this.box,
    required this.nextReview,
    required this.mastered,
    required this.easeFactor,
    required this.repetitions,
  });

  factory VocabCard.fromJson(Map<String, dynamic> json) {
    return VocabCard(
      id: json['id'] ?? '',
      word: json['word'] ?? json['word_or_phrase'] ?? '',
      definition: json['definition'] ?? json['correction_notes'] ?? '',
      example: json['example'] ?? json['context_sentence'] ?? '',
      box: json['box'] ?? 1,
      nextReview: json['next_review'] ?? json['next_review_date'] ?? '',
      mastered: json['mastered'] ?? false,
      easeFactor: (json['ease_factor'] ?? 2.5).toDouble(),
      repetitions: json['repetitions'] ?? json['times_reviewed'] ?? 0,
    );
  }
}

class ConversationHint {
  final String conversationId;
  final String sentenceStarter;
  final String modelAnswer;
  final List<String> vocabularyHints;

  ConversationHint({
    required this.conversationId,
    required this.sentenceStarter,
    required this.modelAnswer,
    required this.vocabularyHints,
  });

  factory ConversationHint.fromJson(Map<String, dynamic> json) {
    return ConversationHint(
      conversationId: json['conversation_id'] ?? '',
      sentenceStarter: json['sentence_starter'] ?? '',
      modelAnswer: json['model_answer'] ?? '',
      vocabularyHints: List<String>.from(json['vocabulary_hints'] ?? []),
    );
  }
}

class SessionSummary {
  final String conversationId;
  final int turnCount;
  final double learnerTalkTimeSeconds;
  final double botTalkTimeSeconds;
  final double talkTimeRatio;
  final double wpm;
  final double averageTurnLengthWords;
  final int clarityScore;
  final String clarityLabel;
  final String clarityNote;
  final List<String> strengths;
  final List<String> patternsToWorkOn;
  final String concreteNextStep;
  final List<Map<String, dynamic>> sayThisBetter;
  final String tomorrowHook;

  SessionSummary({
    required this.conversationId,
    required this.turnCount,
    required this.learnerTalkTimeSeconds,
    required this.botTalkTimeSeconds,
    required this.talkTimeRatio,
    required this.wpm,
    required this.averageTurnLengthWords,
    required this.clarityScore,
    required this.clarityLabel,
    required this.clarityNote,
    required this.strengths,
    required this.patternsToWorkOn,
    required this.concreteNextStep,
    required this.sayThisBetter,
    required this.tomorrowHook,
  });

  factory SessionSummary.fromJson(Map<String, dynamic> json) {
    final clarity = json['clarity_indicator'] as Map<String, dynamic>? ?? {};
    return SessionSummary(
      conversationId: json['conversation_id'] ?? '',
      turnCount: json['turn_count'] ?? 0,
      learnerTalkTimeSeconds: (json['learner_talk_time_seconds'] ?? 0).toDouble(),
      botTalkTimeSeconds: (json['bot_talk_time_seconds'] ?? 0).toDouble(),
      talkTimeRatio: (json['talk_time_ratio'] ?? 0).toDouble(),
      wpm: (json['wpm'] ?? 0).toDouble(),
      averageTurnLengthWords: (json['average_turn_length_words'] ?? 0).toDouble(),
      clarityScore: clarity['score'] ?? 80,
      clarityLabel: clarity['label'] ?? 'Approximate Clarity',
      clarityNote: clarity['note'] ?? 'Approximate estimate based on speech-to-text confidence and phrasing cadence.',
      strengths: List<String>.from(json['strengths'] ?? []),
      patternsToWorkOn: List<String>.from(json['patterns_to_work_on'] ?? []),
      concreteNextStep: json['concrete_next_step'] ?? '',
      sayThisBetter: (json['say_this_better'] as List<dynamic>?)
              ?.map((c) => Map<String, dynamic>.from(c as Map))
              .toList() ??
          [],
      tomorrowHook: json['tomorrow_hook'] ?? '',
    );
  }
}

class ReferralInfo {
  final String referralCode;
  final int referralCount;
  final int xpEarned;
  final int freezesEarned;

  ReferralInfo({
    required this.referralCode,
    required this.referralCount,
    required this.xpEarned,
    required this.freezesEarned,
  });

  factory ReferralInfo.fromJson(Map<String, dynamic> json) {
    return ReferralInfo(
      referralCode: json['referral_code'] ?? '',
      referralCount: json['referral_count'] ?? 0,
      xpEarned: json['xp_earned'] ?? 0,
      freezesEarned: json['freezes_earned'] ?? 0,
    );
  }
}
