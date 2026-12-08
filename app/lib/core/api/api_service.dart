/// Typed client for the Speakaboo backend. HTTP plumbing and auth live here; each area is a `part` file.
library;

import 'dart:async';
import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:flutter/foundation.dart';
import '../config/app_config.dart';
import '../../data/models/user_profile.dart';
import '../../data/models/character.dart';
import '../../data/models/learning_models.dart';
import '../../data/models/usage_info.dart';
import '../../data/models/course_models.dart';
import '../../data/models/ielts_speaking_models.dart';
import '../../data/models/ielts_writing_models.dart';
import '../../data/models/ielts_listening_models.dart';
import '../../data/models/ielts_reading_models.dart';
import '../../data/models/ielts_book_models.dart';
import '../../data/models/ielts_exams_models.dart';
import '../services/auth_storage.dart';

part 'conversation_api.dart';
part 'learning_api.dart';
part 'account_api.dart';
part 'course_api.dart';
part 'ielts_api.dart';
part 'exams_api.dart';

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

  Future<Map<String, dynamic>> _getJson(Uri uri, String failure) async {
    final response = await _sendWithAuthRetry(
      () => _client.get(uri, headers: _headers()),
    );
    if (response.statusCode != 200) {
      throw ApiException(_serverDetail(response, failure), response.statusCode);
    }
    return jsonDecode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
  }

  void dispose() {
    _client.close();
  }
}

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

/// API error with status code and retry hint.
class ApiException implements Exception {
  final String message;
  final int statusCode;
  final bool retryable;

  ApiException(this.message, this.statusCode, {this.retryable = false});

  @override
  String toString() => message;
}
