/// Complete typed API service for Speakaboo backend communication.
library;

import 'dart:async';
import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:flutter/foundation.dart';
import '../config/app_config.dart';
import '../models/user_profile.dart';
import '../models/character.dart';
import '../models/learning_models.dart';
import '../models/usage_info.dart';
import '../models/payment_models.dart';
import '../models/course_models.dart';
import '../models/diagnostic_models.dart';
import '../models/ielts_speaking_models.dart';
import '../models/ielts_writing_models.dart';
import '../models/ielts_listening_models.dart';
import '../models/ielts_reading_models.dart';
import '../models/ielts_book_models.dart';
import '../models/ielts_exams_models.dart';
import 'auth_storage.dart';

/// Result of a conversation turn from the backend.
class TurnResult {
  final String conversationId;
  final String turnId;
  final String userTranscript;
  final String reply;
  final CorrectionData? correction;
  final List<String> newWords;
  final List<Uint8List> audioChunks;
  final String level;
  final double latencyMs;
  final bool safetyBlocked;
  final bool isTrial;
  final int? trialSecondsRemaining;
  final String? ttsError;
  final bool audioUnavailable;

  TurnResult({
    required this.conversationId,
    required this.turnId,
    required this.userTranscript,
    required this.reply,
    this.correction,
    this.newWords = const [],
    this.audioChunks = const [],
    required this.level,
    required this.latencyMs,
    this.safetyBlocked = false,
    this.isTrial = false,
    this.trialSecondsRemaining,
    this.ttsError,
    this.audioUnavailable = false,
  });

  factory TurnResult.fromJson(Map<String, dynamic> json) {
    return TurnResult(
      conversationId: json['conversation_id'] ?? '',
      turnId: json['turn_id'] ?? '',
      userTranscript: json['user_transcript'] ?? '',
      reply: json['reply'] ?? '',
      correction: json['correction'] != null
          ? CorrectionData.fromJson(json['correction'])
          : null,
      newWords: List<String>.from(json['new_words'] ?? []),
      audioChunks: (json['audio_base64'] as List<dynamic>?)
              ?.map((b64) => base64Decode(b64 as String))
              .toList() ??
          [],
      level: json['level'] ?? 'beginner',
      latencyMs: (json['latency_ms'] ?? 0).toDouble(),
      safetyBlocked: json['safety_blocked'] ?? false,
      isTrial: json['is_trial'] ?? false,
      trialSecondsRemaining: json['trial_seconds_remaining'] as int?,
      ttsError: json['tts_error'] as String?,
      audioUnavailable: json['audio_unavailable'] ?? false,
    );
  }
}

/// Correction data from the AI.
class CorrectionData {
  final String original;
  final String better;
  final String reasonShort;

  CorrectionData({
    required this.original,
    required this.better,
    required this.reasonShort,
  });

  factory CorrectionData.fromJson(Map<String, dynamic> json) {
    return CorrectionData(
      original: json['original'] ?? '',
      better: json['better'] ?? '',
      reasonShort: json['reason_short'] ?? '',
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'original': original,
      'better': better,
      'reason_short': reasonShort,
    };
  }
}

/// Start conversation response.
class StartConversationResult {
  final String conversationId;
  final String characterName;
  final String greeting;
  final bool isTrial;
  final int? trialSecondsRemaining;

  StartConversationResult({
    required this.conversationId,
    required this.characterName,
    required this.greeting,
    this.isTrial = false,
    this.trialSecondsRemaining,
  });

  factory StartConversationResult.fromJson(Map<String, dynamic> json) {
    return StartConversationResult(
      conversationId: json['conversation_id'] ?? '',
      characterName: json['character_name'] ?? '',
      greeting: json['greeting'] ?? '',
      isTrial: json['is_trial'] ?? false,
      trialSecondsRemaining: json['trial_seconds_remaining'] as int?,
    );
  }
}

/// Complete API client for the Speakaboo backend.
class ApiService {
  final String? _customBaseUrl;
  final http.Client _client;
  String? _authToken;

  ApiService({String? baseUrl, http.Client? client, String? authToken})
      : _customBaseUrl = baseUrl,
        _client = client ?? http.Client(),
        _authToken = authToken;

  String get baseUrl => _customBaseUrl ?? AppConfig.backendUrl;

  void setAuthToken(String? token) {
    _authToken = token;
  }

  String? get authToken => _authToken;

  Map<String, String> _headers([Map<String, String>? extra]) {
    final map = <String, String>{
      'Content-Type': 'application/json',
      'Accept': 'application/json',
    };
    if (_authToken != null && _authToken!.isNotEmpty) {
      map['Authorization'] = 'Bearer $_authToken';
    }
    if (extra != null) {
      map.addAll(extra);
    }
    return map;
  }

  // ================= HEALTH =================

  /// Check backend health.
  Future<Map<String, dynamic>> healthCheck() async {
    final response = await _client
        .get(Uri.parse('$baseUrl/health'))
        .timeout(AppConfig.requestTimeout);

    if (response.statusCode != 200) {
      throw ApiException('Health check failed', response.statusCode);
    }
    return jsonDecode(response.body);
  }

  // ================= AUTH & PROFILE =================

  /// Ensure we have an active auth token, loading from storage or re-registering device.
  Future<void> _ensureAuthToken() async {
    if (_authToken != null && _authToken!.isNotEmpty) return;
    try {
      final token = await AuthStorage.getAuthToken();
      if (token != null && token.isNotEmpty) {
        _authToken = token;
        return;
      }
      await _refreshDeviceAuth();
    } catch (e) {
      debugPrint('[ApiService] _ensureAuthToken error: $e');
    }
  }

  /// Re-authenticate device with backend and persist token.
  Future<bool> _refreshDeviceAuth() async {
    try {
      final deviceId = await AuthStorage.getDeviceId();
      final res = await deviceAuth(deviceId: deviceId);
      final newToken = (res['auth_token'] ?? res['token']) as String?;
      final userId = res['user_id'] as String?;
      if (newToken != null && newToken.isNotEmpty) {
        setAuthToken(newToken);
        if (userId != null) {
          await AuthStorage.saveAuth(userId: userId, authToken: newToken);
        }
        return true;
      }
    } catch (e) {
      debugPrint('[ApiService] _refreshDeviceAuth failed: $e');
    }
    return false;
  }

  /// Execute an HTTP request with automatic token check and retry on 401 Unauthorized.
  Future<http.Response> _sendWithAuthRetry(
    Future<http.Response> Function() requestFn, {
    bool requireAuth = true,
  }) async {
    if (requireAuth) {
      await _ensureAuthToken();
    }

    var response = await requestFn().timeout(AppConfig.requestTimeout);

    if (requireAuth && response.statusCode == 401) {
      debugPrint('[ApiService] 401 Unauthorized received, refreshing device token...');
      final refreshed = await _refreshDeviceAuth();
      if (refreshed) {
        response = await requestFn().timeout(AppConfig.requestTimeout);
      }
    }

    return response;
  }

  /// Authenticate device and obtain signed JWT/HMAC token.
  Future<Map<String, dynamic>> deviceAuth({
    required String deviceId,
    String? displayName,
  }) async {
    final response = await _client
        .post(
          Uri.parse('$baseUrl/api/auth/device'),
          headers: {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
          },
          body: jsonEncode({
            'device_id': deviceId,
            if (displayName != null) 'display_name': displayName,
          }),
        )
        .timeout(AppConfig.requestTimeout);

    if (response.statusCode != 200) {
      throw ApiException('Device authentication failed', response.statusCode);
    }
    final data = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    final token = (data['auth_token'] ?? data['token']) as String?;
    if (token != null && token.isNotEmpty) {
      setAuthToken(token);
    }
    return data;
  }

  /// Get current user profile.
  Future<UserProfile> getProfile() async {
    final response = await _sendWithAuthRetry(
      () => _client.get(
        Uri.parse('$baseUrl/api/auth/profile'),
        headers: _headers(),
      ),
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to load profile', response.statusCode);
    }
    return UserProfile.fromJson(jsonDecode(response.body));
  }

  /// Update current user profile.
  Future<UserProfile> updateProfile(Map<String, dynamic> updates) async {
    final response = await _sendWithAuthRetry(
      () => _client.put(
        Uri.parse('$baseUrl/api/auth/profile'),
        headers: _headers(),
        body: jsonEncode(updates),
      ),
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to update profile', response.statusCode);
    }
    return UserProfile.fromJson(jsonDecode(response.body));
  }

  // ================= CHARACTERS =================

  /// Get all speaking characters.
  Future<List<Character>> getCharacters() async {
    final response = await _client
        .get(Uri.parse('$baseUrl/api/characters/'), headers: _headers())
        .timeout(AppConfig.requestTimeout);

    if (response.statusCode != 200) {
      throw ApiException('Failed to load characters', response.statusCode);
    }
    final list = jsonDecode(response.body) as List<dynamic>;
    return list.map((item) => Character.fromJson(item as Map<String, dynamic>)).toList();
  }

  /// Get single character details.
  Future<Character> getCharacter(String id) async {
    final response = await _client
        .get(Uri.parse('$baseUrl/api/characters/$id'), headers: _headers())
        .timeout(AppConfig.requestTimeout);

    if (response.statusCode != 200) {
      throw ApiException('Character not found', response.statusCode);
    }
    return Character.fromJson(jsonDecode(response.body));
  }

  /// Get cached voice preview audio.
  Future<Uint8List> getPreviewAudio(String characterId) async {
    final response = await _client
        .get(
          Uri.parse('$baseUrl/api/characters/$characterId/preview-audio'),
          headers: _headers({'Accept': 'audio/wav'}),
        )
        .timeout(AppConfig.requestTimeout);

    if (response.statusCode != 200) {
      throw ApiException('Preview audio not available', response.statusCode);
    }
    return response.bodyBytes;
  }

  // ================= CONVERSATION =================

  /// Start a conversation with a character.
  Future<StartConversationResult> startConversation({
    required String userId,
    required String characterId,
    String? scenarioId,
    String? topicId,
    String? practiceMode,
    String? coachMode,
    String? ageBand,
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/conversation/start'),
        headers: _headers(),
        body: jsonEncode({
          'user_id': userId,
          'character_id': characterId,
          if (scenarioId != null) 'scenario_id': scenarioId,
          if (topicId != null) 'topic_id': topicId,
          if (practiceMode != null) 'practice_mode': practiceMode,
          if (coachMode != null) 'coach_mode': coachMode,
          if (ageBand != null) 'age_band': ageBand,
        }),
      ),
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to start conversation', response.statusCode);
    }
    return StartConversationResult.fromJson(jsonDecode(response.body));
  }

  /// Get sentence starter, model answer, and vocabulary hint for active conversation.
  Future<ConversationHint> getConversationHint(String conversationId) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/conversation/hint'),
        headers: _headers(),
        body: jsonEncode({'conversation_id': conversationId}),
      ),
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to load hint', response.statusCode);
    }
    return ConversationHint.fromJson(jsonDecode(response.body));
  }

  /// Get end-of-session summary, talk-time ratio, clarity indicator, and tomorrow hook.
  Future<SessionSummary> getConversationSummary(String conversationId) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/conversation/summary'),
        headers: _headers(),
        body: jsonEncode({'conversation_id': conversationId}),
      ),
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to load session summary', response.statusCode);
    }
    return SessionSummary.fromJson(jsonDecode(response.body));
  }

  /// Submit spoken placement test diagnostic and update user level.
  Future<PlacementResult> submitPlacementTest({
    required String userId,
    required String spokenText,
    double durationSeconds = 30.0,
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/conversation/placement'),
        headers: _headers(),
        body: jsonEncode({
          'user_id': userId,
          'spoken_text': spokenText,
          'duration_seconds': durationSeconds,
        }),
      ),
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to submit placement test', response.statusCode);
    }
    return PlacementResult.fromJson(jsonDecode(response.body));
  }

  /// Get mistake logs and recurring error categories for learner.
  Future<List<MistakeLogItem>> getMistakeLogs(String userId) async {
    final response = await _sendWithAuthRetry(
      () => _client.get(
        Uri.parse('$baseUrl/api/conversation/mistakes/$userId'),
        headers: _headers(),
      ),
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to load mistake logs', response.statusCode);
    }
    final list = jsonDecode(response.body) as List<dynamic>;
    return list.map((m) => MistakeLogItem.fromJson(m as Map<String, dynamic>)).toList();
  }

  /// Send an audio turn and get the AI response (blocking fallback).
  Future<TurnResult> sendTurn({
    required String conversationId,
    required Uint8List audio,
    String audioFormat = 'wav',
  }) async {
    await _ensureAuthToken();
    final request = http.MultipartRequest(
      'POST',
      Uri.parse('$baseUrl/api/conversation/turn'),
    );

    if (_authToken != null) {
      request.headers['Authorization'] = 'Bearer $_authToken';
    }

    request.fields['conversation_id'] = conversationId;
    request.fields['audio_format'] = audioFormat;
    request.files.add(http.MultipartFile.fromBytes(
      'audio',
      audio,
      filename: 'recording.$audioFormat',
    ));

    final streamedResponse =
        await _client.send(request).timeout(AppConfig.requestTimeout);
    final response = await http.Response.fromStream(streamedResponse);

    if (response.statusCode == 429) {
      throw ApiException(
        'Our AI is busy. Please try again in a moment.',
        429,
        retryable: true,
      );
    }

    if (response.statusCode != 200) {
      String detailMsg = 'Failed to process turn';
      try {
        final body = jsonDecode(response.body);
        if (body is Map && body['detail'] is Map && (body['detail'] as Map)['message'] is String) {
          detailMsg = (body['detail'] as Map)['message'] as String;
        } else if (body is Map && body['detail'] != null) {
          detailMsg = body['detail'].toString();
        }
      } catch (e) {
        debugPrint('[api_service] ignored error: $e');
      }
      throw ApiException(
        detailMsg,
        response.statusCode,
      );
    }

    return TurnResult.fromJson(jsonDecode(response.body));
  }

  /// Stream a conversation turn with early transcript and sentence-by-sentence audio (SSE).
  Stream<Map<String, dynamic>> streamTurn({
    required String conversationId,
    required Uint8List audio,
    String audioFormat = 'wav',
  }) async* {
    await _ensureAuthToken();
    final request = http.MultipartRequest(
      'POST',
      Uri.parse('$baseUrl/api/conversation/stream-turn'),
    );

    if (_authToken != null) {
      request.headers['Authorization'] = 'Bearer $_authToken';
    }

    request.fields['conversation_id'] = conversationId;
    request.fields['audio_format'] = audioFormat;
    request.files.add(http.MultipartFile.fromBytes(
      'audio',
      audio,
      filename: 'recording.$audioFormat',
    ));

    final streamedResponse =
        await _client.send(request).timeout(AppConfig.requestTimeout);

    if (streamedResponse.statusCode != 200) {
      final res = await http.Response.fromStream(streamedResponse);
      throw ApiException('Stream turn failed: ${res.body}', streamedResponse.statusCode);
    }

    // Parse SSE lines
    final lineStream = streamedResponse.stream
        .transform(utf8.decoder)
        .transform(const LineSplitter());

    String? currentEvent;
    await for (final line in lineStream) {
      if (line.startsWith('event: ')) {
        currentEvent = line.substring(7).trim();
      } else if (line.startsWith('data: ')) {
        final jsonStr = line.substring(6).trim();
        if (jsonStr.isNotEmpty) {
          try {
            final data = jsonDecode(jsonStr);
            if (data is Map<String, dynamic>) {
              if (currentEvent != null && !data.containsKey('type')) {
                data['type'] = currentEvent;
              }
              yield data;
            }
          } catch (e) {
            debugPrint('Failed to parse SSE data JSON: $e');
          }
        }
      }
    }
  }

  // ================= LEARNING & GAMIFICATION =================

  /// Get streak status.
  Future<Map<String, dynamic>> getStreak(String userId) async {
    final response = await _sendWithAuthRetry(
      () => _client.get(Uri.parse('$baseUrl/api/learning/progress/$userId'), headers: _headers()),
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to load streak', response.statusCode);
    }
    return jsonDecode(response.body);
  }

  /// Use streak freeze.
  Future<Map<String, dynamic>> freezeStreak([String? userId]) async {
    final effectiveUserId = userId ?? await AuthStorage.getUserId() ?? 'anonymous';
    final response = await _sendWithAuthRetry(
      () => _client.post(Uri.parse('$baseUrl/api/learning/freeze/$effectiveUserId'), headers: _headers()),
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to freeze streak', response.statusCode);
    }
    return jsonDecode(response.body);
  }

  /// Repair broken streak after a recovery activity.
  Future<Map<String, dynamic>> repairStreak(String userId) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/learning/streak/repair'),
        headers: _headers(),
        body: jsonEncode({'user_id': userId}),
      ),
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to repair streak', response.statusCode);
    }
    return jsonDecode(response.body);
  }

  /// Get daily word of the day with pronunciation and Bengali meaning.
  Future<WordOfTheDay> getWordOfTheDay() async {
    final response = await _sendWithAuthRetry(
      () => _client.get(Uri.parse('$baseUrl/api/learning/word-of-the-day'), headers: _headers()),
      requireAuth: false,
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to load word of the day', response.statusCode);
    }
    return WordOfTheDay.fromJson(jsonDecode(response.body));
  }

  /// Get 7-day speaking minutes, words learned, streak, and milestones.
  Future<WeeklyRecap> getWeeklyRecap(String userId) async {
    final response = await _sendWithAuthRetry(
      () => _client.get(Uri.parse('$baseUrl/api/learning/weekly-recap/$userId'), headers: _headers()),
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to load weekly recap', response.statusCode);
    }
    return WeeklyRecap.fromJson(jsonDecode(response.body));
  }

  /// Get user referral code and reward stats.
  Future<ReferralInfo> getReferralInfo(String userId) async {
    final response = await _sendWithAuthRetry(
      () => _client.get(Uri.parse('$baseUrl/api/learning/referral/$userId'), headers: _headers()),
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to load referral info', response.statusCode);
    }
    return ReferralInfo.fromJson(jsonDecode(response.body));
  }

  /// Claim a friend's referral code.
  Future<Map<String, dynamic>> claimReferral({
    required String refereeUserId,
    required String referralCode,
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/learning/referral/claim'),
        headers: _headers(),
        body: jsonEncode({
          'referee_user_id': refereeUserId,
          'referral_code': referralCode,
        }),
      ),
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to claim referral', response.statusCode);
    }
    return jsonDecode(response.body);
  }

  /// Get daily missions.
  Future<MissionsResponse> getMissions(String userId) async {
    final response = await _sendWithAuthRetry(
      () => _client.get(Uri.parse('$baseUrl/api/learning/missions/$userId'), headers: _headers()),
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to load missions', response.statusCode);
    }
    final decoded = jsonDecode(utf8.decode(response.bodyBytes));
    if (decoded is List) {
      return MissionsResponse(
        date: '',
        missions: decoded
            .map((m) => Mission.fromJson(m as Map<String, dynamic>))
            .toList(),
        streak: 0,
        freezes: 0,
      );
    }
    return MissionsResponse.fromJson(decoded as Map<String, dynamic>);
  }

  /// Claim a completed mission reward.
  Future<Map<String, dynamic>> claimMission({
    required String userId,
    required String missionId,
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/learning/missions/$userId/claim/$missionId'),
        headers: _headers(),
      ),
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to claim mission', response.statusCode);
    }
    return jsonDecode(response.body);
  }

  /// Get overall progress stats.
  Future<LearningProgress> getProgress(String userId) async {
    final response = await _sendWithAuthRetry(
      () => _client.get(Uri.parse('$baseUrl/api/learning/progress/$userId'), headers: _headers()),
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to load progress', response.statusCode);
    }
    return LearningProgress.fromJson(jsonDecode(response.body));
  }

  /// Get roleplay scenarios.
  Future<List<ScenarioItem>> getScenarios() async {
    final response = await _sendWithAuthRetry(
      () => _client.get(Uri.parse('$baseUrl/api/learning/scenarios'), headers: _headers()),
      requireAuth: false,
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to load scenarios', response.statusCode);
    }
    final data = jsonDecode(response.body);
    final List<dynamic> list = data is List
        ? data
        : (data is Map && data['scenarios'] is List ? data['scenarios'] as List<dynamic> : []);
    return list.map((item) => ScenarioItem.fromJson(item as Map<String, dynamic>)).toList();
  }

  /// Get conversation topics.
  Future<List<TopicItem>> getTopics() async {
    final response = await _sendWithAuthRetry(
      () => _client.get(Uri.parse('$baseUrl/api/learning/topics'), headers: _headers()),
      requireAuth: false,
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to load topics', response.statusCode);
    }
    final data = jsonDecode(response.body);
    final List<dynamic> list = data is List
        ? data
        : (data is Map && data['topics'] is List ? data['topics'] as List<dynamic> : []);
    return list.map((item) => TopicItem.fromJson(item as Map<String, dynamic>)).toList();
  }

  /// Get shadowing scripts.
  Future<List<ShadowingItem>> getShadowing() async {
    final response = await _sendWithAuthRetry(
      () => _client.get(Uri.parse('$baseUrl/api/learning/shadowing/scripts'), headers: _headers()),
      requireAuth: false,
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to load shadowing items', response.statusCode);
    }
    final data = jsonDecode(response.body);
    final List<dynamic> list = data is List
        ? data
        : (data is Map && data['items'] is List ? data['items'] as List<dynamic> : []);
    return list.map((item) => ShadowingItem.fromJson(item as Map<String, dynamic>)).toList();
  }

  /// Evaluate a learner's shadowing attempt.
  Future<Map<String, dynamic>> evaluateShadowing({
    required String itemId,
    required String transcript,
    required double durationSec,
    String? userId,
  }) async {
    final effectiveUserId = userId ?? await AuthStorage.getUserId() ?? 'anonymous';
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/learning/shadowing/evaluate'),
        headers: _headers(),
        body: jsonEncode({
          'user_id': effectiveUserId,
          'script_id': itemId,
          'item_id': itemId,
          'transcript': transcript,
          'duration_seconds': durationSec,
          'duration_sec': durationSec,
        }),
      ),
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to evaluate shadowing', response.statusCode);
    }
    return jsonDecode(response.body);
  }

  /// Evaluate a learner's recorded shadowing audio via backend STT + scoring.
  Future<Map<String, dynamic>> evaluateShadowingAudio({
    required String itemId,
    required Uint8List audioBytes,
    required double durationSec,
    String audioFormat = 'wav',
    String? userId,
  }) async {
    await _ensureAuthToken();
    final effectiveUserId = userId ?? await AuthStorage.getUserId() ?? 'anonymous';
    final request = http.MultipartRequest(
      'POST',
      Uri.parse('$baseUrl/api/learning/shadowing/evaluate-audio'),
    );
    if (_authToken != null) {
      request.headers['Authorization'] = 'Bearer $_authToken';
    }
    request.fields['script_id'] = itemId;
    request.fields['duration_seconds'] = durationSec.toStringAsFixed(2);
    request.fields['user_id'] = effectiveUserId;
    request.fields['audio_format'] = audioFormat;
    request.files.add(http.MultipartFile.fromBytes(
      'audio',
      audioBytes,
      filename: 'shadowing.$audioFormat',
    ));

    final streamedResponse = await _client.send(request).timeout(AppConfig.requestTimeout);
    final response = await http.Response.fromStream(streamedResponse);
    if (response.statusCode != 200) {
      throw ApiException('Failed to evaluate shadowing audio: ${response.body}', response.statusCode);
    }
    return jsonDecode(response.body) as Map<String, dynamic>;
  }

  /// Get vocabulary notebook cards.
  Future<List<VocabCard>> getVocabulary(String userId) async {
    final response = await _sendWithAuthRetry(
      () => _client.get(Uri.parse('$baseUrl/api/learning/vocabulary/$userId'), headers: _headers()),
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to load vocabulary', response.statusCode);
    }
    final data = jsonDecode(response.body);
    final List<dynamic> list = data is List
        ? data
        : (data is Map && data['cards'] is List ? data['cards'] as List<dynamic> : []);
    return list.map((c) => VocabCard.fromJson(c as Map<String, dynamic>)).toList();
  }

  /// Get due vocabulary cards for review.
  Future<List<VocabCard>> getDueVocabulary(String userId) async {
    final response = await _sendWithAuthRetry(
      () => _client.get(Uri.parse('$baseUrl/api/learning/vocabulary/$userId/due'), headers: _headers()),
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to load due vocabulary', response.statusCode);
    }
    final data = jsonDecode(response.body);
    final List<dynamic> list = data is List
        ? data
        : (data is Map && data['cards'] is List ? data['cards'] as List<dynamic> : []);
    return list.map((c) => VocabCard.fromJson(c as Map<String, dynamic>)).toList();
  }

  /// Add a word to vocabulary notebook.
  Future<Map<String, dynamic>> addVocabulary({
    required String userId,
    required String word,
    required String definition,
    String example = '',
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/learning/vocabulary/$userId'),
        headers: _headers(),
        body: jsonEncode({
          'word_or_phrase': word,
          'context_sentence': example,
          'correction_notes': definition,
        }),
      ),
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to add word', response.statusCode);
    }
    return jsonDecode(response.body);
  }

  /// Submit review rating for a vocabulary card (again, hard, good, easy).
  Future<Map<String, dynamic>> reviewVocabulary({
    required String cardId,
    required String rating,
    String? userId,
  }) async {
    final effectiveUserId = userId ?? await AuthStorage.getUserId() ?? 'anonymous';
    final remembered = rating != 'again';
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/learning/vocabulary/$effectiveUserId/review/$cardId'),
        headers: _headers(),
        body: jsonEncode({
          'remembered': remembered,
        }),
      ),
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to submit review', response.statusCode);
    }
    return jsonDecode(response.body);
  }

  // ================= USAGE =================

  /// Get daily usage stats and cap status.
  Future<UsageInfo> getUsage(String userId) async {
    final response = await _sendWithAuthRetry(
      () => _client.get(Uri.parse('$baseUrl/api/usage/$userId/daily'), headers: _headers()),
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to load usage', response.statusCode);
    }
    return UsageInfo.fromJson(jsonDecode(response.body));
  }

  // ================= PRIVACY =================

  /// Get privacy policy.
  Future<Map<String, dynamic>> getPrivacyPolicy() async {
    final response = await _client
        .get(Uri.parse('$baseUrl/api/privacy/policy'), headers: _headers())
        .timeout(AppConfig.requestTimeout);

    if (response.statusCode != 200) {
      throw ApiException('Failed to load privacy policy', response.statusCode);
    }
    return jsonDecode(response.body);
  }

  /// Delete all user data (Right to be forgotten).
  Future<bool> deleteUserData(String userId) async {
    final response = await _sendWithAuthRetry(
      () => _client.delete(Uri.parse('$baseUrl/api/privacy/user/$userId'), headers: _headers()),
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to delete user data', response.statusCode);
    }
    final data = jsonDecode(response.body);
    return data['success'] == true;
  }

  /// Export full user learning and privacy archive (GDPR/COPPA data portability).
  Future<Map<String, dynamic>> exportUserData(String userId) async {
    final response = await _sendWithAuthRetry(
      () => _client.get(Uri.parse('$baseUrl/api/privacy/export/$userId'), headers: _headers()),
    );

    if (response.statusCode != 200) {
      throw ApiException('Failed to export user data', response.statusCode);
    }
    return jsonDecode(response.body);
  }

  // ================= PAYMENT =================

  /// Get subscription and character unlock pricing plans.
  Future<Map<String, dynamic>> getPricing() async {
    final response = await _client
        .get(Uri.parse('$baseUrl/api/payment/plans'), headers: _headers())
        .timeout(AppConfig.requestTimeout);
    if (response.statusCode != 200) {
      throw ApiException('Failed to load pricing', response.statusCode);
    }
    return jsonDecode(response.body);
  }

  /// Create checkout session for bKash or Nagad.
  Future<Map<String, dynamic>> createCheckout({
    required String userId,
    required String gateway,
    required String purpose,
    String targetId = '',
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/payment/checkout'),
        headers: _headers(),
        body: jsonEncode({
          'user_id': userId,
          'gateway': gateway,
          'purpose': purpose,
          'target_id': targetId,
        }),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Checkout failed', response.statusCode);
    }
    return jsonDecode(response.body);
  }

  /// Verify payment and activate entitlement.
  Future<Map<String, dynamic>> verifyPayment({
    required String paymentId,
    required String gateway,
    String verificationToken = '',
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/payment/verify'),
        headers: _headers(),
        body: jsonEncode({
          'payment_id': paymentId,
          'gateway': gateway,
          'verification_token': verificationToken,
        }),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Payment verification failed', response.statusCode);
    }
    return jsonDecode(response.body);
  }

  /// Submit a bKash/Nagad Transaction ID for owner review (does not unlock anything by itself).
  Future<Map<String, dynamic>> submitManualTrxId({
    required String trxId,
    required String gateway,
    required String purpose,
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/payment/manual-trxid'),
        headers: _headers(),
        body: jsonEncode({'trx_id': trxId, 'gateway': gateway, 'purpose': purpose}),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException(_serverDetail(response, 'Could not submit the Transaction ID'), response.statusCode);
    }
    return jsonDecode(response.body) as Map<String, dynamic>;
  }

  /// Restore purchases for a user.
  Future<List<dynamic>> restorePurchases(String userId) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(Uri.parse('$baseUrl/api/payment/restore/$userId'), headers: _headers()),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to restore purchases', response.statusCode);
    }
    return jsonDecode(response.body);
  }

  /// Get active entitlements for a user.
  Future<List<Entitlement>> getEntitlements(String userId) async {
    final response = await _sendWithAuthRetry(
      () => _client.get(Uri.parse('$baseUrl/api/payment/entitlements/$userId'), headers: _headers()),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to fetch entitlements', response.statusCode);
    }
    final list = jsonDecode(response.body) as List<dynamic>;
    return list.map((e) => Entitlement.fromJson(e as Map<String, dynamic>)).toList();
  }

  /// Run backend diagnostic probe for a pipeline stage (`stt`, `llm`, or `tts`).
  Future<Map<String, dynamic>> runDiagnosticProbe(String stage) async {
    final path = switch (stage) {
      'stt' => '$baseUrl/api/debug/diagnostics/stt',
      'llm' => '$baseUrl/api/debug/diagnostics/llm',
      'tts' => '$baseUrl/api/debug/diagnostics/tts',
      _ => throw ArgumentError('Unknown diagnostic stage: $stage'),
    };
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse(path),
        headers: _headers(),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Diagnostic probe ($stage) failed', response.statusCode);
    }
    return jsonDecode(response.body) as Map<String, dynamic>;
  }

  // ================= RELIABILITY & ERROR REPORTING =================

  /// Report a non-fatal or fatal client error for server diagnostics.
  Future<void> reportError({
    required String errorType,
    required String message,
    String stackTrace = '',
    String context = '',
  }) async {
    try {
      await _sendWithAuthRetry(
        () => _client.post(
          Uri.parse('$baseUrl/api/reliability/error-report'),
          headers: _headers(),
          body: jsonEncode({
            'error_type': errorType,
            'message': message,
            'stack_trace': stackTrace,
            'context': context,
          }),
        ),
      );
    } catch (e) {
      debugPrint('[ApiService] reportError failed: $e');
    }
  }

  /// Send queued product events (names are allow-listed on the server). Returns true when accepted.
  Future<bool> sendProductEvents(List<Map<String, dynamic>> events) async {
    try {
      final response = await _sendWithAuthRetry(
        () => _client.post(
          Uri.parse('$baseUrl/api/reliability/events'),
          headers: _headers(),
          body: jsonEncode({'events': events}),
        ),
      );
      return response.statusCode == 200;
    } catch (e) {
      debugPrint('[ApiService] sendProductEvents failed: $e');
      return false;
    }
  }

  /// Persist session checkpoint for dropped-connection resume.
  Future<Map<String, dynamic>> saveCheckpoint({
    required String userId,
    required String sessionKind,
    required String sessionKey,
    required Map<String, dynamic> payload,
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.put(
        Uri.parse('$baseUrl/api/reliability/checkpoint/$userId'),
        headers: _headers(),
        body: jsonEncode({
          'session_kind': sessionKind,
          'session_key': sessionKey,
          'payload': payload,
        }),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to save checkpoint', response.statusCode);
    }
    return jsonDecode(response.body) as Map<String, dynamic>;
  }

  /// Load session checkpoint if available.
  Future<Map<String, dynamic>?> loadCheckpoint({
    required String userId,
    required String sessionKey,
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.get(
        Uri.parse('$baseUrl/api/reliability/checkpoint/$userId/$sessionKey'),
        headers: _headers(),
      ),
    );
    if (response.statusCode == 404) return null;
    if (response.statusCode != 200) {
      throw ApiException('Failed to load checkpoint', response.statusCode);
    }
    return jsonDecode(response.body) as Map<String, dynamic>;
  }

  /// Clear session checkpoint.
  Future<void> clearCheckpoint({
    required String userId,
    required String sessionKey,
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.delete(
        Uri.parse('$baseUrl/api/reliability/checkpoint/$userId/$sessionKey'),
        headers: _headers(),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to clear checkpoint', response.statusCode);
    }
  }

  /// Fetch data-driven exam tracks (IELTS Academic, IELTS General, etc.) for onboarding.
  Future<List<ExamTrack>> getDiagnosticTracks() async {
    final response = await _client.get(
      Uri.parse('$baseUrl/api/diagnostic/tracks'),
      headers: _headers(),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to fetch exam tracks', response.statusCode);
    }
    final data = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    final tracks = data['tracks'] as List<dynamic>? ?? [];
    return tracks.map((t) => ExamTrack.fromJson(t as Map<String, dynamic>)).toList();
  }

  /// Fetch 4-skill diagnostic items (try-before-signup supported).
  Future<DiagnosticPackage> getDiagnosticItems({String examType = 'ielts_academic'}) async {
    final response = await _client.get(
      Uri.parse('$baseUrl/api/diagnostic/items?exam_type=$examType'),
      headers: _headers(),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to fetch diagnostic items', response.statusCode);
    }
    return DiagnosticPackage.fromJson(jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>);
  }

  /// Evaluate 4-skill diagnostic (works both for guests before sign-up and signed-in learners).
  Future<DiagnosticEvaluation> evaluateDiagnostic({
    String? userId,
    String examType = 'ielts_academic',
    double targetBand = 8.0,
    String examDate = '',
    int dailyMinutes = 30,
    bool banglaHelpEnabled = true,
    Map<String, String> readingAnswers = const {},
    Map<String, String> listeningAnswers = const {},
    String writingText = '',
    String speakingTranscript = '',
    double speakingDurationSeconds = 25.0,
  }) async {
    final response = await _client.post(
      Uri.parse('$baseUrl/api/diagnostic/evaluate'),
      headers: _headers(),
      body: jsonEncode({
        'user_id': userId,
        'exam_type': examType,
        'target_band': targetBand,
        'exam_date': examDate,
        'daily_minutes': dailyMinutes,
        'bangla_help_enabled': banglaHelpEnabled,
        'reading_answers': readingAnswers,
        'listening_answers': listeningAnswers,
        'writing_text': writingText,
        'speaking_transcript': speakingTranscript,
        'speaking_duration_seconds': speakingDurationSeconds,
      }),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to evaluate diagnostic', response.statusCode);
    }
    return DiagnosticEvaluation.fromJson(jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>);
  }

  /// Preview adaptive study plan without requiring account registration.
  Future<StudyPlanResponse> previewStudyPlan({
    String examType = 'ielts_academic',
    double targetBand = 8.0,
    String examDate = '',
    int dailyMinutes = 30,
    bool banglaHelpEnabled = true,
  }) async {
    final uri = Uri.parse('$baseUrl/api/study-plan/preview').replace(queryParameters: {
      'exam_type': examType,
      'target_band': targetBand.toString(),
      'exam_date': examDate,
      'daily_minutes': dailyMinutes.toString(),
      'bangla_help_enabled': banglaHelpEnabled.toString(),
    });
    final response = await _client.get(uri, headers: _headers());
    if (response.statusCode != 200) {
      throw ApiException('Failed to preview study plan', response.statusCode);
    }
    return StudyPlanResponse.fromJson(jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>);
  }

  /// Fetch today's adaptive study plan for authenticated learner.
  Future<StudyPlanResponse> getTodayStudyPlan(String userId) async {
    final response = await _sendWithAuthRetry(
      () => _client.get(
        Uri.parse('$baseUrl/api/study-plan/today/$userId'),
        headers: _headers(),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to fetch Today study plan', response.statusCode);
    }
    return StudyPlanResponse.fromJson(jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>);
  }

  /// Mark a Today study plan task completed and get updated plan.
  Future<StudyPlanResponse> completeStudyTask({
    required String userId,
    required String taskId,
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/study-plan/today/$userId/complete'),
        headers: _headers(),
        body: jsonEncode({'task_id': taskId}),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to complete study task', response.statusCode);
    }
    return StudyPlanResponse.fromJson(jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>);
  }

  /// Fetch 3-part IELTS Speaking sets and Read-Aloud scripts.
  Future<({List<IeltsSpeakingSet> sets, List<ReadAloudScript> readAloud})> getIeltsSpeakingSets() async {
    final response = await _client.get(
      Uri.parse('$baseUrl/api/ielts-speaking/sets'),
      headers: _headers(),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to load IELTS speaking sets', response.statusCode);
    }
    final data = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    final sets = (data['sets'] as List<dynamic>? ?? [])
        .map((e) => IeltsSpeakingSet.fromJson(e as Map<String, dynamic>))
        .toList();
    final readAloud = (data['read_aloud_scripts'] as List<dynamic>? ?? [])
        .map((e) => ReadAloudScript.fromJson(e as Map<String, dynamic>))
        .toList();
    return (sets: sets, readAloud: readAloud);
  }

  /// Fetch 'Stuck?' scaffolding hint in Learn mode (400 in Mock mode).
  Future<Map<String, dynamic>> getSpeakingHint({
    required String setId,
    required String part,
    required String mode,
    bool banglaHelpEnabled = true,
  }) async {
    final response = await _client.post(
      Uri.parse('$baseUrl/api/ielts-speaking/hint'),
      headers: _headers(),
      body: jsonEncode({
        'set_id': setId,
        'part': part,
        'mode': mode,
        'bangla_help_enabled': banglaHelpEnabled,
      }),
    );
    if (response.statusCode != 200) {
      throw ApiException('Hints are unavailable in Mock mode', response.statusCode);
    }
    return jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
  }

  /// Evaluate IELTS Speaking response with 4-criteria honest report & comparison.
  Future<SpeakingEvalResult> evaluateIeltsSpeaking({
    String? userId,
    required String setId,
    required String part,
    required String mode,
    required String prompt,
    required String transcript,
    double durationSeconds = 60.0,
  }) async {
    final response = await _client.post(
      Uri.parse('$baseUrl/api/ielts-speaking/evaluate'),
      headers: _headers(),
      body: jsonEncode({
        'user_id': userId,
        'set_id': setId,
        'part': part,
        'mode': mode,
        'prompt': prompt,
        'transcript': transcript,
        'duration_seconds': durationSeconds,
      }),
    );
    if (response.statusCode != 200) {
      throw ApiException(_serverDetail(response, 'Failed to evaluate IELTS speaking attempt'), response.statusCode);
    }
    return SpeakingEvalResult.fromJson(jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>);
  }

  // ---------------------------------------------------------------- Course (Learn tab)

  Future<Map<String, dynamic>> _getJson(Uri uri, String failure) async {
    final response = await _sendWithAuthRetry(
      () => _client.get(uri, headers: _headers()),
    );
    if (response.statusCode != 200) {
      throw ApiException(_serverDetail(response, failure), response.statusCode);
    }
    return jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
  }

  Future<List<Map<String, dynamic>>> listCourses() async {
    final body = await _getJson(Uri.parse('$baseUrl/api/course/list'), 'Could not load courses');
    return (body['courses'] as List<dynamic>).cast<Map<String, dynamic>>();
  }

  Future<CourseDetail> getCourse(String courseId) async =>
      CourseDetail.fromJson(await _getJson(Uri.parse('$baseUrl/api/course/$courseId'), 'Could not load the course'));

  Future<NextUp> getCourseNextUp(String courseId) async =>
      NextUp.fromJson(await _getJson(Uri.parse('$baseUrl/api/course/$courseId/next-up'), 'Could not pick your next lesson'));

  Future<DailyPlan> getDailyPlan(String courseId) async =>
      DailyPlan.fromJson(await _getJson(Uri.parse('$baseUrl/api/course/$courseId/daily-plan'), 'Could not load your plan for today'));

  Future<BandTrend> getBandTrend() async =>
      BandTrend.fromJson(await _getJson(Uri.parse('$baseUrl/api/progress/band-trend'), 'Could not load your progress'));

  Future<TopicContent> getCourseTopic(String courseId, String topicId) async => TopicContent.fromJson(
      await _getJson(Uri.parse('$baseUrl/api/course/$courseId/topics/$topicId'), 'Could not load this lesson'));

  Future<AnswerResult> submitCourseAnswer({
    required String courseId,
    required String topicId,
    required String groupId,
    required String variantId,
    required String answer,
    required String style,
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/course/answer'),
        headers: _headers(),
        body: jsonEncode({
          'course_id': courseId,
          'topic_id': topicId,
          'group_id': groupId,
          'variant_id': variantId,
          'answer': answer,
          'style': style,
        }),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException(_serverDetail(response, 'Could not check your answer'), response.statusCode);
    }
    return AnswerResult.fromJson(jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>);
  }

  /// AI re-explains a topic. mode: simpler | example | why_wrong. Capped per day by the server.
  Future<String> explainCourseTopic({
    required String courseId,
    required String topicId,
    required String mode,
    String? groupId,
    String? variantId,
    String learnerAnswer = '',
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/course/explain'),
        headers: _headers(),
        body: jsonEncode({
          'course_id': courseId,
          'topic_id': topicId,
          'mode': mode,
          'group_id': groupId,
          'variant_id': variantId,
          'learner_answer': learnerAnswer,
        }),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException(_serverDetail(response, 'Could not get an explanation'), response.statusCode);
    }
    return (jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>)['explanation'] as String;
  }

  /// Transcribe a recorded IELTS Speaking answer with real STT.
  Future<({String transcript, double durationSeconds})> transcribeIeltsSpeaking({
    required Uint8List audioBytes,
    String audioFormat = 'wav',
  }) async {
    final request = http.MultipartRequest(
      'POST',
      Uri.parse('$baseUrl/api/ielts-speaking/transcribe'),
    );
    request.fields['audio_format'] = audioFormat;
    request.files.add(http.MultipartFile.fromBytes('audio', audioBytes, filename: 'answer.$audioFormat'));
    final streamed = await _client.send(request).timeout(AppConfig.requestTimeout);
    final response = await http.Response.fromStream(streamed);
    if (response.statusCode != 200) {
      throw ApiException(_serverDetail(response, 'Could not transcribe your recording'), response.statusCode);
    }
    final body = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return (
      transcript: (body['transcript'] as String?) ?? '',
      durationSeconds: (body['duration_seconds'] as num?)?.toDouble() ?? 0.0,
    );
  }

  /// Fetch user's past IELTS Speaking attempts for Compare view.
  Future<List<Map<String, dynamic>>> getSpeakingAttempts(String userId) async {
    final response = await _sendWithAuthRetry(
      () => _client.get(
        Uri.parse('$baseUrl/api/ielts-speaking/attempts/$userId'),
        headers: _headers(),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to load speaking attempts', response.statusCode);
    }
    final data = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return (data['attempts'] as List<dynamic>? ?? []).cast<Map<String, dynamic>>();
  }

  /// Generate custom practice prompts for the learner's own real-life situation.
  Future<Map<String, dynamic>> createRealSituationPractice({
    required String situation,
    String goal = '',
    bool banglaHelpEnabled = true,
  }) async {
    final response = await _client.post(
      Uri.parse('$baseUrl/api/ielts-speaking/real-situation'),
      headers: _headers(),
      body: jsonEncode({
        'situation': situation,
        'goal': goal,
        'bangla_help_enabled': banglaHelpEnabled,
      }),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to prepare real situation practice', response.statusCode);
    }
    return jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
  }

  /// Check mic volume / noise level before a Mock or Part 2 talk.
  Future<Map<String, dynamic>> checkMicrophoneLevel({
    String pcm16Base64 = '',
    double? clientRmsDb,
  }) async {
    final response = await _client.post(
      Uri.parse('$baseUrl/api/ielts-speaking/mic-check'),
      headers: _headers(),
      body: jsonEncode({
        'pcm16_base64': pcm16Base64,
        'client_rms_db': clientRmsDb,
      }),
    );
    if (response.statusCode != 200) {
      throw ApiException('Mic check failed', response.statusCode);
    }
    return jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
  }

  /// Fetch IELTS Writing tasks (Academic chart/process/map, General letters, Task 2 essays).
  Future<List<WritingTaskItem>> getWritingTasks({String? examType}) async {
    final uri = examType == null
        ? Uri.parse('$baseUrl/api/ielts-writing/tasks')
        : Uri.parse('$baseUrl/api/ielts-writing/tasks?exam_type=$examType');
    final response = await _client.get(uri, headers: _headers());
    if (response.statusCode != 200) {
      throw ApiException('Failed to load writing tasks', response.statusCode);
    }
    final data = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return (data['tasks'] as List<dynamic>? ?? [])
        .map((e) => WritingTaskItem.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  /// Evaluate Task 1 or Task 2 writing with 4 criteria, line-by-line fixes, Band 8 sample & rewrite diff.
  Future<WritingEvalResponse> evaluateWriting({
    String? userId,
    required String taskId,
    required String essayText,
  }) async {
    final response = await _client.post(
      Uri.parse('$baseUrl/api/ielts-writing/evaluate'),
      headers: _headers(),
      body: jsonEncode({
        'user_id': userId,
        'task_id': taskId,
        'essay_text': essayText,
      }),
    );
    if (response.statusCode != 200) {
      throw ApiException(_serverDetail(response, 'Failed to evaluate writing'), response.statusCode);
    }
    return WritingEvalResponse.fromJson(jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>);
  }

  /// Evaluate paired Task 1 + Task 2 with exact 2x Task 2 weighting.
  Future<Map<String, dynamic>> evaluateCombinedWriting({
    required String task1Id,
    required String task1Text,
    required String task2Id,
    required String task2Text,
  }) async {
    final response = await _client.post(
      Uri.parse('$baseUrl/api/ielts-writing/evaluate-combined'),
      headers: _headers(),
      body: jsonEncode({
        'task1_id': task1Id,
        'task1_text': task1Text,
        'task2_id': task2Id,
        'task2_text': task2Text,
      }),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to evaluate combined writing', response.statusCode);
    }
    return jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
  }

  /// Fetch past Writing attempts for rewrite comparison.
  Future<List<Map<String, dynamic>>> getWritingAttempts(String userId) async {
    final response = await _sendWithAuthRetry(
      () => _client.get(
        Uri.parse('$baseUrl/api/ielts-writing/attempts/$userId'),
        headers: _headers(),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to load writing attempts', response.statusCode);
    }
    final data = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return (data['attempts'] as List<dynamic>? ?? []).cast<Map<String, dynamic>>();
  }

  /// List 40-question IELTS Listening tests.
  Future<List<ListeningSummary>> getListeningTests() async {
    final response = await _client.get(
      Uri.parse('$baseUrl/api/ielts-listening/tests'),
      headers: _headers(),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to fetch listening tests', response.statusCode);
    }
    final data = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return (data['tests'] as List<dynamic>? ?? [])
        .map((e) => ListeningSummary.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  /// Fetch a 4-part, 40-question Listening paper in 'learn' or 'mock' mode.
  Future<ListeningTestPaper> getListeningTest(String testId, {String mode = 'learn'}) async {
    final response = await _client.get(
      Uri.parse('$baseUrl/api/ielts-listening/tests/$testId?mode=$mode'),
      headers: _headers(),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to fetch listening test', response.statusCode);
    }
    return ListeningTestPaper.fromJson(jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>);
  }

  /// Fetch multi-voice part audio (enforces plays-once in Mock mode).
  Future<Uint8List> getListeningPartAudio({
    String? userId,
    required String testId,
    required int partNumber,
    String mode = 'learn',
  }) async {
    final response = await _client.post(
      Uri.parse('$baseUrl/api/ielts-listening/part-audio'),
      headers: _headers(),
      body: jsonEncode({
        'user_id': userId,
        'test_id': testId,
        'part_number': partNumber,
        'mode': mode,
      }),
    );
    if (response.statusCode == 409) {
      throw ApiException('Plays once only in Mock mode.', 409);
    }
    if (response.statusCode != 200) {
      throw ApiException(_serverDetail(response, 'Failed to load part audio'), response.statusCode);
    }
    return response.bodyBytes;
  }

  /// Grade Listening answers and return approximate band, transcripts, and explanations.
  Future<ListeningGradeReport> gradeListeningTest({
    String? userId,
    required String testId,
    required String mode,
    required Map<String, String> answers,
  }) async {
    final response = await _client.post(
      Uri.parse('$baseUrl/api/ielts-listening/grade'),
      headers: _headers(),
      body: jsonEncode({
        'user_id': userId,
        'test_id': testId,
        'mode': mode,
        'answers': answers,
      }),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to grade listening test', response.statusCode);
    }
    final data = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return ListeningGradeReport.fromJson((data['report'] as Map<String, dynamic>? ?? {}));
  }

  /// Fetch past Listening attempts.
  Future<List<Map<String, dynamic>>> getListeningAttempts(String userId) async {
    final response = await _sendWithAuthRetry(
      () => _client.get(
        Uri.parse('$baseUrl/api/ielts-listening/attempts/$userId'),
        headers: _headers(),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to load listening attempts', response.statusCode);
    }
    final data = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return (data['attempts'] as List<dynamic>? ?? []).cast<Map<String, dynamic>>();
  }

  /// List Academic or General 40-question Reading papers.
  Future<List<ReadingSummary>> getReadingTests({String? examType}) async {
    final uri = examType == null
        ? Uri.parse('$baseUrl/api/ielts-reading/tests')
        : Uri.parse('$baseUrl/api/ielts-reading/tests?exam_type=$examType');
    final response = await _client.get(uri, headers: _headers());
    if (response.statusCode != 200) {
      throw ApiException('Failed to fetch reading tests', response.statusCode);
    }
    final data = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return (data['tests'] as List<dynamic>? ?? [])
        .map((e) => ReadingSummary.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  /// Fetch full 3-passage 40-question Reading paper.
  Future<ReadingTestPaper> getReadingTest(String testId) async {
    final response = await _client.get(
      Uri.parse('$baseUrl/api/ielts-reading/tests/$testId'),
      headers: _headers(),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to fetch reading test', response.statusCode);
    }
    return ReadingTestPaper.fromJson(jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>);
  }

  /// Grade Reading answers and return approximate band + proving sentences.
  Future<ReadingGradeReport> gradeReadingTest({
    String? userId,
    required String testId,
    String mode = 'learn',
    required Map<String, String> answers,
  }) async {
    final response = await _client.post(
      Uri.parse('$baseUrl/api/ielts-reading/grade'),
      headers: _headers(),
      body: jsonEncode({
        'user_id': userId,
        'test_id': testId,
        'mode': mode,
        'answers': answers,
      }),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to grade reading test', response.statusCode);
    }
    final data = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return ReadingGradeReport.fromJson((data['report'] as Map<String, dynamic>? ?? {}));
  }

  /// Fetch past Reading attempts.
  Future<List<Map<String, dynamic>>> getReadingAttempts(String userId) async {
    final response = await _sendWithAuthRetry(
      () => _client.get(
        Uri.parse('$baseUrl/api/ielts-reading/attempts/$userId'),
        headers: _headers(),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to load reading attempts', response.statusCode);
    }
    final data = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return (data['attempts'] as List<dynamic>? ?? []).cast<Map<String, dynamic>>();
  }

  /// Save passage highlight/note.
  Future<Map<String, dynamic>> saveReadingAnnotation({
    required String userId,
    required String testId,
    required String passageId,
    required String quoteText,
    String noteText = '',
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/ielts-reading/annotations'),
        headers: _headers(),
        body: jsonEncode({
          'user_id': userId,
          'test_id': testId,
          'passage_id': passageId,
          'quote_text': quoteText,
          'note_text': noteText,
        }),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to save highlight', response.statusCode);
    }
    return jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
  }

  /// Fetch highlights & notes for a Reading test.
  Future<List<Map<String, dynamic>>> getReadingAnnotations(String userId, String testId) async {
    final response = await _sendWithAuthRetry(
      () => _client.get(
        Uri.parse('$baseUrl/api/ielts-reading/annotations/$userId/$testId'),
        headers: _headers(),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to load highlights', response.statusCode);
    }
    final data = jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return (data['annotations'] as List<dynamic>? ?? []).cast<Map<String, dynamic>>();
  }

  /// Delete a saved Reading highlight/note.
  Future<void> deleteReadingAnnotation(String annotationId, String userId) async {
    final response = await _sendWithAuthRetry(
      () => _client.delete(
        Uri.parse('$baseUrl/api/ielts-reading/annotations/$annotationId?user_id=$userId'),
        headers: _headers(),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to delete highlight', response.statusCode);
    }
  }

  /// Fetch Book lessons, 5-word Vocabulary Loops, and 6-step Pronunciation Ladder.
  Future<BookCatalogResponse> getBookCatalog({
    String? skill,
    bool banglaHelpEnabled = true,
  }) async {
    final query = <String, String>{
      'bangla_help_enabled': banglaHelpEnabled.toString(),
      if (skill != null && skill.isNotEmpty) 'skill': skill,
    };
    final uri = Uri.parse('$baseUrl/api/book/catalog').replace(queryParameters: query);
    final response = await _sendWithAuthRetry(
      () => _client.get(uri, headers: _headers()),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to load IELTS Book catalog', response.statusCode);
    }
    return BookCatalogResponse.fromJson(
      jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>,
    );
  }

  /// Fetch Grammar Path personalized from the learner's real logged mistake patterns.
  Future<GrammarPathResponse> getPersonalizedGrammarPath(
    String userId, {
    bool banglaHelpEnabled = true,
  }) async {
    final uri = Uri.parse('$baseUrl/api/book/grammar/$userId').replace(
      queryParameters: {'bangla_help_enabled': banglaHelpEnabled.toString()},
    );
    final response = await _sendWithAuthRetry(
      () => _client.get(uri, headers: _headers()),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to load grammar path', response.statusCode);
    }
    return GrammarPathResponse.fromJson(
      jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>,
    );
  }

  /// Check active reuse of target vocabulary in contextual sentences and enroll into SRS.
  Future<VocabReuseResult> submitVocabLoopReuse({
    String? userId,
    required String loopId,
    required String responseText,
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/book/vocab-loop/reuse'),
        headers: _headers(),
        body: jsonEncode({
          if (userId != null && userId.isNotEmpty) 'user_id': userId,
          'loop_id': loopId,
          'response_text': responseText,
        }),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to verify vocabulary reuse', response.statusCode);
    }
    return VocabReuseResult.fromJson(
      jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>,
    );
  }

  /// Filterable Question Bank across Listening, Reading, Writing, Speaking & Content Studio.
  Future<List<QuestionBankItem>> getQuestionBank({
    String? skill,
    String? examType,
    String? questionType,
    String? query,
  }) async {
    final qp = <String, String>{
      if (skill != null && skill.isNotEmpty) 'skill': skill,
      if (examType != null && examType.isNotEmpty) 'exam_type': examType,
      if (questionType != null && questionType.isNotEmpty)
        'question_type': questionType,
      if (query != null && query.isNotEmpty) 'query': query,
    };
    final uri = Uri.parse('$baseUrl/api/exams/question-bank')
        .replace(queryParameters: qp);
    final response = await _sendWithAuthRetry(
      () => _client.get(uri, headers: _headers()),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to load Question Bank', response.statusCode);
    }
    final data =
        jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return (data['items'] as List<dynamic>? ?? const [])
        .map((e) => QuestionBankItem.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  /// Load 4 Academic + 4 General Full Mocks plus Section Mocks.
  Future<MocksCatalogResponse> getMocksCatalog({String? examType}) async {
    final uri = Uri.parse('$baseUrl/api/exams/mocks').replace(
      queryParameters: {
        if (examType != null && examType.isNotEmpty) 'exam_type': examType,
      },
    );
    final response = await _sendWithAuthRetry(
      () => _client.get(uri, headers: _headers()),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to load Mocks catalog', response.statusCode);
    }
    return MocksCatalogResponse.fromJson(
      jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>,
    );
  }

  /// Calculate & save official IELTS overall band score across 4 skills.
  Future<FullMockScoreResult> submitFullMockScore({
    required String userId,
    required String mockId,
    double? listeningBand,
    double? readingBand,
    double? writingBand,
    double? speakingBand,
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/exams/full-mock/score'),
        headers: _headers(),
        body: jsonEncode({
          'user_id': userId,
          'mock_id': mockId,
          if (listeningBand != null) 'listening_band': listeningBand,
          if (readingBand != null) 'reading_band': readingBand,
          if (writingBand != null) 'writing_band': writingBand,
          if (speakingBand != null) 'speaking_band': speakingBand,
        }),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to score full mock', response.statusCode);
    }
    return FullMockScoreResult.fromJson(
      jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>,
    );
  }

  /// List user bookmarks in the Question Bank.
  Future<List<QuestionBookmark>> getBookmarks(String userId,
      {String? skill}) async {
    final uri = Uri.parse('$baseUrl/api/exams/bookmarks/$userId').replace(
      queryParameters: {
        if (skill != null && skill.isNotEmpty) 'skill': skill,
      },
    );
    final response = await _sendWithAuthRetry(
      () => _client.get(uri, headers: _headers()),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to load bookmarks', response.statusCode);
    }
    final data =
        jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return (data['bookmarks'] as List<dynamic>? ?? const [])
        .map((e) => QuestionBookmark.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  /// Save a question bookmark.
  Future<QuestionBookmark> createBookmark({
    required String userId,
    required String itemId,
    required String skill,
    required String examType,
    required String questionType,
    required String title,
    String notes = '',
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/exams/bookmarks'),
        headers: _headers(),
        body: jsonEncode({
          'user_id': userId,
          'item_id': itemId,
          'skill': skill,
          'exam_type': examType,
          'question_type': questionType,
          'title': title,
          'notes': notes,
        }),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to save bookmark', response.statusCode);
    }
    return QuestionBookmark.fromJson(
      jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>,
    );
  }

  /// Remove a question bookmark.
  Future<void> deleteBookmark(String userId, String itemId) async {
    final response = await _sendWithAuthRetry(
      () => _client.delete(
        Uri.parse('$baseUrl/api/exams/bookmarks/$userId/$itemId'),
        headers: _headers(),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to remove bookmark', response.statusCode);
    }
  }

  /// Fetch real wrong Listening/Reading questions & Writing/Speaking error slips.
  Future<List<ExamMistakeItem>> getMyMistakes(String userId) async {
    final response = await _sendWithAuthRetry(
      () => _client.get(
        Uri.parse('$baseUrl/api/exams/mistakes/$userId'),
        headers: _headers(),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to load mistake queue', response.statusCode);
    }
    final data =
        jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
    return (data['mistakes'] as List<dynamic>? ?? const [])
        .map((e) => ExamMistakeItem.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  /// Mark a mistake item resolved/reopened.
  Future<void> resolveExamMistake({
    required String userId,
    required String skill,
    required String questionId,
    required bool resolved,
  }) async {
    final response = await _sendWithAuthRetry(
      () => _client.post(
        Uri.parse('$baseUrl/api/exams/mistakes/resolve'),
        headers: _headers(),
        body: jsonEncode({
          'user_id': userId,
          'skill': skill,
          'question_id': questionId,
          'resolved': resolved,
        }),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to update mistake status', response.statusCode);
    }
  }

  /// Fetch comprehensive Progress Analytics & Asia/Dhaka exam countdown.
  Future<ExamProgressAnalytics> getExamProgress(String userId) async {
    final response = await _sendWithAuthRetry(
      () => _client.get(
        Uri.parse('$baseUrl/api/exams/progress/$userId'),
        headers: _headers(),
      ),
    );
    if (response.statusCode != 200) {
      throw ApiException('Failed to load exam progress', response.statusCode);
    }
    return ExamProgressAnalytics.fromJson(
      jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>,
    );
  }

  void dispose() {
    _client.close();
  }
}

/// API error with status code and retry hint.
/// Server-provided `detail` message (FastAPI error body) or [fallback].
String _serverDetail(http.Response response, String fallback) {
  try {
    final body = jsonDecode(utf8.decode(response.bodyBytes));
    if (body is Map && body['detail'] is String) return body['detail'] as String;
    // Quota errors carry {code, message, ...}: show the plain message.
    if (body is Map && body['detail'] is Map && (body['detail'] as Map)['message'] is String) {
      return (body['detail'] as Map)['message'] as String;
    }
  } on FormatException catch (e) {
    debugPrint('Non-JSON error body (${response.statusCode}): $e');
  }
  return fallback;
}

class ApiException implements Exception {
  final String message;
  final int statusCode;
  final bool retryable;

  ApiException(this.message, this.statusCode, {this.retryable = false});

  @override
  String toString() => message;
}
