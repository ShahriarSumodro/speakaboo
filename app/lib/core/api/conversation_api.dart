part of 'api_service.dart';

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

/// Characters and spoken conversation (start, turns, hints, summaries).
extension ConversationApi on ApiService {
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
}
