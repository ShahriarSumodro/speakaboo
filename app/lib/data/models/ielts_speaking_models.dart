/// Pure Dart models for IELTS Speaking (Parts 1, 2, 3, Learn/Mock, Criteria & Comparison).
library;

class Part2CueCard {
  final String topic;
  final List<String> bullets;
  final int prepSeconds;
  final int talkMaxSeconds;
  final String banglaCue;

  const Part2CueCard({
    required this.topic,
    required this.bullets,
    required this.prepSeconds,
    required this.talkMaxSeconds,
    required this.banglaCue,
  });

  factory Part2CueCard.fromJson(Map<String, dynamic> json) {
    return Part2CueCard(
      topic: (json['topic'] as String?) ?? '',
      bullets: (json['bullets'] as List<dynamic>? ?? []).map((e) => e.toString()).toList(),
      prepSeconds: (json['prep_seconds'] as int?) ?? 60,
      talkMaxSeconds: (json['talk_max_seconds'] as int?) ?? 120,
      banglaCue: (json['bangla_cue'] as String?) ?? '',
    );
  }
}

class IeltsSpeakingSet {
  final String id;
  final String title;
  final String theme;
  final String banglaSummary;
  final List<String> part1;
  final Part2CueCard part2;
  final List<String> part3;

  const IeltsSpeakingSet({
    required this.id,
    required this.title,
    required this.theme,
    required this.banglaSummary,
    required this.part1,
    required this.part2,
    required this.part3,
  });

  factory IeltsSpeakingSet.fromJson(Map<String, dynamic> json) {
    return IeltsSpeakingSet(
      id: (json['id'] as String?) ?? '',
      title: (json['title'] as String?) ?? '',
      theme: (json['theme'] as String?) ?? '',
      banglaSummary: (json['bangla_summary'] as String?) ?? '',
      part1: (json['part1'] as List<dynamic>? ?? []).map((e) => e.toString()).toList(),
      part2: Part2CueCard.fromJson((json['part2'] as Map<String, dynamic>? ?? {})),
      part3: (json['part3'] as List<dynamic>? ?? []).map((e) => e.toString()).toList(),
    );
  }
}

class ReadAloudScript {
  final String id;
  final String title;
  final String focus;
  final String text;
  final List<String> stressTips;
  final String banglaTip;

  const ReadAloudScript({
    required this.id,
    required this.title,
    required this.focus,
    required this.text,
    required this.stressTips,
    required this.banglaTip,
  });

  factory ReadAloudScript.fromJson(Map<String, dynamic> json) {
    return ReadAloudScript(
      id: (json['id'] as String?) ?? '',
      title: (json['title'] as String?) ?? '',
      focus: (json['focus'] as String?) ?? '',
      text: (json['text'] as String?) ?? '',
      stressTips: (json['stress_tips'] as List<dynamic>? ?? []).map((e) => e.toString()).toList(),
      banglaTip: (json['bangla_tip'] as String?) ?? '',
    );
  }
}

class SpeakingCriterion {
  final String name;
  final bool scored;
  final double? band;
  final String rangeLabel;
  final List<String> evidence;
  final String note;

  const SpeakingCriterion({
    required this.name,
    required this.scored,
    this.band,
    required this.rangeLabel,
    required this.evidence,
    required this.note,
  });

  factory SpeakingCriterion.fromJson(String name, Map<String, dynamic> json) {
    return SpeakingCriterion(
      name: name,
      scored: (json['scored'] as bool?) ?? false,
      band: (json['band'] as num?)?.toDouble(),
      rangeLabel: (json['range_label'] as String?) ?? '',
      evidence: (json['evidence'] as List<dynamic>? ?? []).map((e) => e.toString()).toList(),
      note: (json['note'] as String?) ?? '',
    );
  }
}

class SpeakingFix {
  final String quote;
  final String issue;
  final String improved;

  const SpeakingFix({
    required this.quote,
    required this.issue,
    required this.improved,
  });

  factory SpeakingFix.fromJson(Map<String, dynamic> json) {
    return SpeakingFix(
      quote: (json['quote'] as String?) ?? '',
      issue: (json['issue'] as String?) ?? '',
      improved: (json['improved'] as String?) ?? '',
    );
  }
}

class SpeakingAttemptComparison {
  final String previousRange;
  final String currentRange;
  final double bandDelta;
  final int wordCountDelta;
  final String summary;

  const SpeakingAttemptComparison({
    required this.previousRange,
    required this.currentRange,
    required this.bandDelta,
    required this.wordCountDelta,
    required this.summary,
  });

  factory SpeakingAttemptComparison.fromJson(Map<String, dynamic> json) {
    return SpeakingAttemptComparison(
      previousRange: (json['previous_range'] as String?) ?? '',
      currentRange: (json['current_range'] as String?) ?? '',
      bandDelta: ((json['band_delta'] as num?) ?? 0.0).toDouble(),
      wordCountDelta: (json['word_count_delta'] as int?) ?? 0,
      summary: (json['summary'] as String?) ?? '',
    );
  }
}

class SpeakingEvaluationReport {
  final bool sufficientEvidence;
  final int wordCount;
  final String rangeLabel;
  final String reason;
  final bool pronunciationScored;
  final Map<String, SpeakingCriterion> criteria;
  final List<SpeakingFix> fixes;
  final String band8Sample;

  const SpeakingEvaluationReport({
    required this.sufficientEvidence,
    required this.wordCount,
    required this.rangeLabel,
    required this.reason,
    required this.pronunciationScored,
    required this.criteria,
    required this.fixes,
    required this.band8Sample,
  });

  factory SpeakingEvaluationReport.fromJson(Map<String, dynamic> json) {
    final rawCriteria = (json['criteria'] as Map<String, dynamic>? ?? {});
    final criteriaMap = <String, SpeakingCriterion>{};
    rawCriteria.forEach((k, v) {
      if (v is Map<String, dynamic>) {
        criteriaMap[k] = SpeakingCriterion.fromJson(k, v);
      }
    });

    return SpeakingEvaluationReport(
      sufficientEvidence: (json['sufficient_evidence'] as bool?) ?? false,
      wordCount: (json['word_count'] as int?) ?? 0,
      rangeLabel: (json['range_label'] as String?) ?? 'Too short to score',
      reason: (json['reason'] as String?) ?? '',
      pronunciationScored: (json['pronunciation_scored'] as bool?) ?? false,
      criteria: criteriaMap,
      fixes: (json['fixes'] as List<dynamic>? ?? [])
          .map((f) => SpeakingFix.fromJson(f as Map<String, dynamic>))
          .toList(),
      band8Sample: (json['band8_sample'] as String?) ?? '',
    );
  }
}

class SpeakingEvalResult {
  final String? attemptId;
  final SpeakingEvaluationReport report;
  final SpeakingAttemptComparison? comparison;

  const SpeakingEvalResult({
    this.attemptId,
    required this.report,
    this.comparison,
  });

  factory SpeakingEvalResult.fromJson(Map<String, dynamic> json) {
    final cmp = json['comparison'];
    return SpeakingEvalResult(
      attemptId: json['attempt_id'] as String?,
      report: SpeakingEvaluationReport.fromJson((json['report'] as Map<String, dynamic>? ?? {})),
      comparison: cmp is Map<String, dynamic> ? SpeakingAttemptComparison.fromJson(cmp) : null,
    );
  }
}
