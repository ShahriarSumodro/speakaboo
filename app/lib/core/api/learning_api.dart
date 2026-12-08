part of 'api_service.dart';

/// Progress, referrals, shadowing and the vocabulary notebook.
extension LearningApi on ApiService {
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
}
