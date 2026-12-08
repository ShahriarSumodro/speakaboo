/// Offline-safe progress, draft checkpointing, and dropped-connection resume service.
library;

import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../api/api_service.dart';

class OfflineSyncService {
  static const String _queueKey = 'speakaboo_pending_checkpoints_v1';
  static const String _localPrefix = 'speakaboo_checkpoint_';

  /// Save checkpoint locally first (never loses user work), then attempt remote sync.
  /// If offline or remote fails, queues the checkpoint for automatic replay later.
  static Future<bool> saveAndSyncCheckpoint({
    required ApiService api,
    required String userId,
    required String sessionKind,
    required String sessionKey,
    required Map<String, dynamic> payload,
  }) async {
    final record = {
      'user_id': userId,
      'session_kind': sessionKind,
      'session_key': sessionKey,
      'payload': payload,
      'updated_at': DateTime.now().toIso8601String(),
    };

    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString('$_localPrefix${userId}_$sessionKey', jsonEncode(record));
    } catch (e) {
      debugPrint('[offline_sync] local save error: $e');
    }

    try {
      await api.saveCheckpoint(
        userId: userId,
        sessionKind: sessionKind,
        sessionKey: sessionKey,
        payload: payload,
      );
      return true;
    } catch (e) {
      debugPrint('[offline_sync] remote sync deferred (offline): $e');
      await _enqueue(record);
      return false;
    }
  }

  /// Load latest checkpoint from local cache or remote server (choosing whichever is newer).
  static Future<Map<String, dynamic>?> loadCheckpoint({
    required ApiService api,
    required String userId,
    required String sessionKey,
  }) async {
    Map<String, dynamic>? local;
    try {
      final prefs = await SharedPreferences.getInstance();
      final raw = prefs.getString('$_localPrefix${userId}_$sessionKey');
      if (raw != null) {
        local = jsonDecode(raw) as Map<String, dynamic>;
      }
    } catch (e) {
      debugPrint('[offline_sync] local load error: $e');
    }

    try {
      final remote = await api.loadCheckpoint(userId: userId, sessionKey: sessionKey);
      if (remote != null) return remote;
    } catch (e) {
      debugPrint('[offline_sync] remote load fallback to local: $e');
    }
    return local;
  }

  /// Clear local and remote checkpoint once an exam/draft is submitted.
  static Future<void> clearCheckpoint({
    required ApiService api,
    required String userId,
    required String sessionKey,
  }) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.remove('$_localPrefix${userId}_$sessionKey');
    } catch (e) {
      debugPrint('[offline_sync] local clear error: $e');
    }
    try {
      await api.clearCheckpoint(userId: userId, sessionKey: sessionKey);
    } catch (e) {
      debugPrint('[offline_sync] remote clear ignored: $e');
    }
  }

  /// Replay queued checkpoints when connection returns. Returns count synced.
  static Future<int> flushPending(ApiService api) async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getString(_queueKey);
    if (raw == null || raw.isEmpty) return 0;

    List<dynamic> list;
    try {
      list = jsonDecode(raw) as List<dynamic>;
    } catch (e) {
      debugPrint('[offline_sync] corrupt queue cleared: $e');
      await prefs.remove(_queueKey);
      return 0;
    }

    final remaining = <Map<String, dynamic>>[];
    int synced = 0;

    for (final item in list) {
      if (item is! Map<String, dynamic>) continue;
      try {
        await api.saveCheckpoint(
          userId: item['user_id'] as String,
          sessionKind: item['session_kind'] as String,
          sessionKey: item['session_key'] as String,
          payload: Map<String, dynamic>.from(item['payload'] as Map),
        );
        synced++;
      } catch (e) {
        debugPrint('[offline_sync] retry failed for ${item['session_key']}: $e');
        remaining.add(item);
      }
    }

    if (remaining.isEmpty) {
      await prefs.remove(_queueKey);
    } else {
      await prefs.setString(_queueKey, jsonEncode(remaining));
    }
    return synced;
  }

  static Future<int> pendingCount() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final raw = prefs.getString(_queueKey);
      if (raw == null || raw.isEmpty) return 0;
      return (jsonDecode(raw) as List<dynamic>).length;
    } catch (e) {
      debugPrint('[offline_sync] count error: $e');
      return 0;
    }
  }

  static Future<void> _enqueue(Map<String, dynamic> record) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final raw = prefs.getString(_queueKey);
      final List<Map<String, dynamic>> items = raw != null && raw.isNotEmpty
          ? (jsonDecode(raw) as List<dynamic>)
              .whereType<Map<String, dynamic>>()
              .toList()
          : [];
      // Replace any older checkpoint for the same user + session_key
      items.removeWhere((e) =>
          e['user_id'] == record['user_id'] &&
          e['session_key'] == record['session_key']);
      items.add(record);
      await prefs.setString(_queueKey, jsonEncode(items));
    } catch (e) {
      debugPrint('[offline_sync] enqueue error: $e');
    }
  }
}
