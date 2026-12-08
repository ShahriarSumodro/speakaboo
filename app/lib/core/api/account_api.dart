part of 'api_service.dart';

/// Usage, privacy, payments, diagnostics probes and reliability (errors, events, checkpoints).
extension AccountApi on ApiService {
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
}
