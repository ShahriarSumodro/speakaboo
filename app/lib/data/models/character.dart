/// Character model matching backend /api/characters.
library;

class Character {
  final String id;
  final String name;
  final String role;
  final String tagline;
  final String voiceId;
  final String personalityPrompt;
  final String speakingStyle;
  final String teachingStyle;
  final String vocabularyFocus;
  final bool isFree;
  final int priceBdt;
  final String avatarUrl;
  final List<String> personalityTraits;
  final List<String> sampleLines;
  final List<String> rules;
  final List<String> missions;
  final List<String> faceStates;
  final String bestFor;
  final String banglaGreeting;
  final String aiDisclaimer;

  Character({
    required this.id,
    required this.name,
    this.role = 'coach',
    required this.tagline,
    required this.voiceId,
    required this.personalityPrompt,
    required this.speakingStyle,
    this.teachingStyle = '',
    required this.vocabularyFocus,
    required this.isFree,
    required this.priceBdt,
    required this.avatarUrl,
    required this.personalityTraits,
    required this.sampleLines,
    this.rules = const [],
    this.missions = const [],
    this.faceStates = const ['idle', 'listening', 'thinking', 'speaking', 'celebrating', 'encouraging'],
    required this.bestFor,
    this.banglaGreeting = '',
    this.aiDisclaimer = 'AI character — can make mistakes. Practice estimate only.',
  });

  factory Character.fromJson(Map<String, dynamic> json) {
    final locked = json['locked'];
    final isFreeVal = json['is_free'] ?? (locked is bool ? !locked : false);
    return Character(
      id: json['id'] ?? '',
      name: json['name'] ?? '',
      role: json['role'] ?? 'coach',
      tagline: json['tagline'] ?? '',
      voiceId: json['voice_id'] ?? '',
      personalityPrompt: json['personality_prompt'] ?? '',
      speakingStyle: json['speaking_style'] ?? '',
      teachingStyle: json['teaching_style'] ?? '',
      vocabularyFocus: json['vocabulary_focus'] ?? '',
      isFree: isFreeVal,
      priceBdt: json['price_bdt'] ?? 0,
      avatarUrl: json['avatar_url'] ?? '',
      personalityTraits: List<String>.from(json['personality_traits'] ?? []),
      sampleLines: List<String>.from(json['sample_lines'] ?? []),
      rules: List<String>.from(json['rules'] ?? []),
      missions: List<String>.from(json['missions'] ?? []),
      faceStates: List<String>.from(
        json['face_states'] ?? ['idle', 'listening', 'thinking', 'speaking', 'celebrating', 'encouraging'],
      ),
      bestFor: json['best_for'] ?? 'All learners',
      banglaGreeting: json['bangla_greeting'] ?? '',
      aiDisclaimer: json['ai_disclaimer'] ?? 'AI character — can make mistakes. Practice estimate only.',
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'name': name,
      'role': role,
      'tagline': tagline,
      'voice_id': voiceId,
      'personality_prompt': personalityPrompt,
      'speaking_style': speakingStyle,
      'teaching_style': teachingStyle,
      'vocabulary_focus': vocabularyFocus,
      'is_free': isFree,
      'price_bdt': priceBdt,
      'avatar_url': avatarUrl,
      'personality_traits': personalityTraits,
      'sample_lines': sampleLines,
      'rules': rules,
      'missions': missions,
      'face_states': faceStates,
      'best_for': bestFor,
      'bangla_greeting': banglaGreeting,
      'ai_disclaimer': aiDisclaimer,
    };
  }
}
