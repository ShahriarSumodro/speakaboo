/// User profile model matching backend /api/auth/profile.
library;

class UserProfile {
  final String userId;
  final String displayName;
  final String ageBand; // 'teen' (16-18), 'adult' (18+)
  final String goal;
  final String level; // 'beginner', 'intermediate', 'advanced'
  final int dailyGoalMinutes;
  final String reminderTime; // 'HH:MM'
  final String theme; // 'system', 'light', 'dark'
  final bool hasParentPin;
  final String examType; // 'ielts_academic', 'ielts_general', 'fluency', etc.
  final double targetBand;
  final String examDate; // YYYY-MM-DD or ''
  final bool banglaHelpEnabled;
  final bool onboardingCompleted;
  final String language; // 'en' or 'bn' (interface language)
  final String createdAt;
  final String updatedAt;

  UserProfile({
    required this.userId,
    required this.displayName,
    required this.ageBand,
    required this.goal,
    required this.level,
    required this.dailyGoalMinutes,
    required this.reminderTime,
    required this.theme,
    required this.hasParentPin,
    this.examType = 'ielts_academic',
    this.targetBand = 7.5,
    this.examDate = '',
    this.banglaHelpEnabled = true,
    this.onboardingCompleted = false,
    this.language = 'en',
    required this.createdAt,
    required this.updatedAt,
  });

  factory UserProfile.fromJson(Map<String, dynamic> json) {
    return UserProfile(
      userId: json['user_id'] ?? '',
      displayName: json['display_name'] ?? 'Learner',
      ageBand: json['age_band'] ?? 'adult',
      goal: json['goal'] ?? 'ielts_academic',
      level: json['level'] ?? 'intermediate',
      dailyGoalMinutes: json['daily_goal_minutes'] ?? 15,
      reminderTime: json['reminder_time'] ?? '20:00',
      theme: json['theme'] ?? 'system',
      hasParentPin: json['has_parent_pin'] ?? false,
      examType: json['exam_type'] ?? 'ielts_academic',
      targetBand: (json['target_band'] is num) ? (json['target_band'] as num).toDouble() : 7.5,
      examDate: json['exam_date'] ?? '',
      banglaHelpEnabled: json['bangla_help_enabled'] ?? true,
      onboardingCompleted: json['onboarding_completed'] ?? false,
      language: json['language'] == 'bn' ? 'bn' : 'en',
      createdAt: json['created_at'] ?? '',
      updatedAt: json['updated_at'] ?? '',
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'user_id': userId,
      'display_name': displayName,
      'age_band': ageBand,
      'goal': goal,
      'level': level,
      'daily_goal_minutes': dailyGoalMinutes,
      'reminder_time': reminderTime,
      'theme': theme,
      'has_parent_pin': hasParentPin,
      'exam_type': examType,
      'target_band': targetBand,
      'exam_date': examDate,
      'bangla_help_enabled': banglaHelpEnabled,
      'onboarding_completed': onboardingCompleted,
      'language': language,
      'created_at': createdAt,
      'updated_at': updatedAt,
    };
  }

  UserProfile copyWith({
    String? displayName,
    String? ageBand,
    String? goal,
    String? level,
    int? dailyGoalMinutes,
    String? reminderTime,
    String? theme,
    bool? hasParentPin,
    String? examType,
    double? targetBand,
    String? examDate,
    bool? banglaHelpEnabled,
    bool? onboardingCompleted,
    String? language,
  }) {
    return UserProfile(
      userId: userId,
      displayName: displayName ?? this.displayName,
      ageBand: ageBand ?? this.ageBand,
      goal: goal ?? this.goal,
      level: level ?? this.level,
      dailyGoalMinutes: dailyGoalMinutes ?? this.dailyGoalMinutes,
      reminderTime: reminderTime ?? this.reminderTime,
      theme: theme ?? this.theme,
      hasParentPin: hasParentPin ?? this.hasParentPin,
      examType: examType ?? this.examType,
      targetBand: targetBand ?? this.targetBand,
      examDate: examDate ?? this.examDate,
      banglaHelpEnabled: banglaHelpEnabled ?? this.banglaHelpEnabled,
      onboardingCompleted: onboardingCompleted ?? this.onboardingCompleted,
      language: language ?? this.language,
      createdAt: createdAt,
      updatedAt: updatedAt,
    );
  }
}
