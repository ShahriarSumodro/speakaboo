/// Data models for Speakaboo 4-skill diagnostic and adaptive IELTS Study Plan.
/// Strictly UI-independent (never import package:flutter/material.dart).
library;

class ExamTrack {
  final String id;
  final String name;
  final String shortName;
  final double targetDefault;
  final String status;
  final String summary;
  final String banglaSummary;

  const ExamTrack({
    required this.id,
    required this.name,
    required this.shortName,
    required this.targetDefault,
    required this.status,
    required this.summary,
    required this.banglaSummary,
  });

  factory ExamTrack.fromJson(Map<String, dynamic> json) {
    return ExamTrack(
      id: (json['id'] as String?) ?? 'ielts_academic',
      name: (json['name'] as String?) ?? 'IELTS Academic',
      shortName: (json['short_name'] as String?) ?? 'Academic',
      targetDefault: ((json['target_default'] as num?) ?? 8.0).toDouble(),
      status: (json['status'] as String?) ?? 'active',
      summary: (json['summary'] as String?) ?? '',
      banglaSummary: (json['bangla_summary'] as String?) ?? '',
    );
  }
}

class DiagnosticQuestion {
  final String id;
  final String type;
  final String prompt;
  final List<String> options;

  const DiagnosticQuestion({
    required this.id,
    required this.type,
    required this.prompt,
    required this.options,
  });

  factory DiagnosticQuestion.fromJson(Map<String, dynamic> json) {
    return DiagnosticQuestion(
      id: (json['id'] as String?) ?? '',
      type: (json['type'] as String?) ?? 'short_answer',
      prompt: (json['prompt'] as String?) ?? '',
      options: (json['options'] as List<dynamic>? ?? [])
          .map((e) => e.toString())
          .toList(),
    );
  }
}

class DiagnosticPackage {
  final String examType;
  final String readingTitle;
  final String readingPassage;
  final List<DiagnosticQuestion> readingQuestions;
  final String listeningTitle;
  final String listeningScript;
  final List<DiagnosticQuestion> listeningQuestions;
  final String writingPrompt;
  final String writingBanglaPrompt;
  final String speakingPrompt;
  final String speakingBanglaPrompt;

  const DiagnosticPackage({
    required this.examType,
    required this.readingTitle,
    required this.readingPassage,
    required this.readingQuestions,
    required this.listeningTitle,
    required this.listeningScript,
    required this.listeningQuestions,
    required this.writingPrompt,
    required this.writingBanglaPrompt,
    required this.speakingPrompt,
    required this.speakingBanglaPrompt,
  });

  factory DiagnosticPackage.fromJson(Map<String, dynamic> json) {
    final reading = (json['reading'] as Map<String, dynamic>? ?? {});
    final listening = (json['listening'] as Map<String, dynamic>? ?? {});
    final writing = (json['writing'] as Map<String, dynamic>? ?? {});
    final speaking = (json['speaking'] as Map<String, dynamic>? ?? {});
    return DiagnosticPackage(
      examType: (json['exam_type'] as String?) ?? 'ielts_academic',
      readingTitle: (reading['title'] as String?) ?? 'Reading Check',
      readingPassage: (reading['passage'] as String?) ?? '',
      readingQuestions: (reading['questions'] as List<dynamic>? ?? [])
          .map((q) => DiagnosticQuestion.fromJson(q as Map<String, dynamic>))
          .toList(),
      listeningTitle: (listening['title'] as String?) ?? 'Listening Check',
      listeningScript: (listening['script'] as String?) ?? '',
      listeningQuestions: (listening['questions'] as List<dynamic>? ?? [])
          .map((q) => DiagnosticQuestion.fromJson(q as Map<String, dynamic>))
          .toList(),
      writingPrompt: (writing['prompt'] as String?) ?? '',
      writingBanglaPrompt: (writing['bangla_prompt'] as String?) ?? '',
      speakingPrompt: (speaking['prompt'] as String?) ?? '',
      speakingBanglaPrompt: (speaking['bangla_prompt'] as String?) ?? '',
    );
  }
}

class SkillDiagnosticResult {
  final String skill;
  final bool sufficientEvidence;
  final double? bandLow;
  final double? bandHigh;
  final String rangeLabel;
  final String reason;
  final List<String> weakAreas;
  final bool pronunciationScored;

  const SkillDiagnosticResult({
    required this.skill,
    required this.sufficientEvidence,
    this.bandLow,
    this.bandHigh,
    required this.rangeLabel,
    required this.reason,
    required this.weakAreas,
    this.pronunciationScored = false,
  });

  factory SkillDiagnosticResult.fromJson(Map<String, dynamic> json) {
    return SkillDiagnosticResult(
      skill: (json['skill'] as String?) ?? '',
      sufficientEvidence: (json['sufficient_evidence'] as bool?) ?? false,
      bandLow: (json['band_low'] as num?)?.toDouble(),
      bandHigh: (json['band_high'] as num?)?.toDouble(),
      rangeLabel: (json['range_label'] as String?) ?? 'Not assessed',
      reason: (json['reason'] as String?) ?? '',
      weakAreas: (json['weak_areas'] as List<dynamic>? ?? [])
          .map((e) => e.toString())
          .toList(),
      pronunciationScored: (json['pronunciation_scored'] as bool?) ?? false,
    );
  }
}

class TodayStudyTask {
  final String id;
  final String skill;
  final String title;
  final String banglaHint;
  final int minutes;
  final String reason;
  final String routeHint;
  final bool completed;

  const TodayStudyTask({
    required this.id,
    required this.skill,
    required this.title,
    required this.banglaHint,
    required this.minutes,
    required this.reason,
    required this.routeHint,
    required this.completed,
  });

  factory TodayStudyTask.fromJson(Map<String, dynamic> json) {
    return TodayStudyTask(
      id: (json['id'] as String?) ?? '',
      skill: (json['skill'] as String?) ?? 'speaking',
      title: (json['title'] as String?) ?? '',
      banglaHint: (json['bangla_hint'] as String?) ?? '',
      minutes: (json['minutes'] as int?) ?? 10,
      reason: (json['reason'] as String?) ?? '',
      routeHint: (json['route_hint'] as String?) ?? 'talk',
      completed: (json['completed'] as bool?) ?? false,
    );
  }
}

class StudyPlanResponse {
  final String userId;
  final String date;
  final String examType;
  final double targetBand;
  final String examDate;
  final int? daysRemaining;
  final String phaseLabel;
  final int dailyMinutesGoal;
  final int plannedMinutes;
  final bool banglaHelpEnabled;
  final List<String> weakSkills;
  final String? diagnosticOverallRange;
  final int completedCount;
  final int totalCount;
  final List<TodayStudyTask> todayTasks;

  const StudyPlanResponse({
    required this.userId,
    required this.date,
    required this.examType,
    required this.targetBand,
    required this.examDate,
    this.daysRemaining,
    required this.phaseLabel,
    required this.dailyMinutesGoal,
    required this.plannedMinutes,
    required this.banglaHelpEnabled,
    required this.weakSkills,
    this.diagnosticOverallRange,
    required this.completedCount,
    required this.totalCount,
    required this.todayTasks,
  });

  factory StudyPlanResponse.fromJson(Map<String, dynamic> json) {
    return StudyPlanResponse(
      userId: (json['user_id'] as String?) ?? '',
      date: (json['date'] as String?) ?? '',
      examType: (json['exam_type'] as String?) ?? 'ielts_academic',
      targetBand: ((json['target_band'] as num?) ?? 8.0).toDouble(),
      examDate: (json['exam_date'] as String?) ?? '',
      daysRemaining: json['days_remaining'] as int?,
      phaseLabel: (json['phase_label'] as String?) ?? 'Steady Daily Mastery',
      dailyMinutesGoal: (json['daily_minutes_goal'] as int?) ?? 30,
      plannedMinutes: (json['planned_minutes'] as int?) ?? 30,
      banglaHelpEnabled: (json['bangla_help_enabled'] as bool?) ?? true,
      weakSkills: (json['weak_skills'] as List<dynamic>? ?? [])
          .map((e) => e.toString())
          .toList(),
      diagnosticOverallRange: json['diagnostic_overall_range'] as String?,
      completedCount: (json['completed_count'] as int?) ?? 0,
      totalCount: (json['total_count'] as int?) ?? 0,
      todayTasks: (json['today_tasks'] as List<dynamic>? ?? [])
          .map((t) => TodayStudyTask.fromJson(t as Map<String, dynamic>))
          .toList(),
    );
  }
}

class DiagnosticEvaluation {
  final bool persisted;
  final String overallRangeLabel;
  final bool overallComplete;
  final String overallNote;
  final bool pronunciationScored;
  final List<String> weakSkills;
  final Map<String, SkillDiagnosticResult> skills;
  final StudyPlanResponse studyPlan;

  const DiagnosticEvaluation({
    required this.persisted,
    required this.overallRangeLabel,
    required this.overallComplete,
    required this.overallNote,
    required this.pronunciationScored,
    required this.weakSkills,
    required this.skills,
    required this.studyPlan,
  });

  factory DiagnosticEvaluation.fromJson(Map<String, dynamic> json) {
    final diag = (json['diagnostic'] as Map<String, dynamic>? ?? {});
    final rawSkills = (diag['skills'] as Map<String, dynamic>? ?? {});
    final parsedSkills = <String, SkillDiagnosticResult>{};
    rawSkills.forEach((key, val) {
      if (val is Map<String, dynamic>) {
        parsedSkills[key] = SkillDiagnosticResult.fromJson(val);
      }
    });

    return DiagnosticEvaluation(
      persisted: (json['persisted'] as bool?) ?? false,
      overallRangeLabel: (diag['overall_range_label'] as String?) ?? 'Insufficient evidence',
      overallComplete: (diag['overall_complete'] as bool?) ?? false,
      overallNote: (diag['overall_note'] as String?) ?? '',
      pronunciationScored: (diag['pronunciation_scored'] as bool?) ?? false,
      weakSkills: (diag['weak_skills'] as List<dynamic>? ?? [])
          .map((e) => e.toString())
          .toList(),
      skills: parsedSkills,
      studyPlan: StudyPlanResponse.fromJson(
        (json['study_plan'] as Map<String, dynamic>? ?? {}),
      ),
    );
  }
}
