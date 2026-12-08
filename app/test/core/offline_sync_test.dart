import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:speakaboo/data/models/user_profile.dart';
import 'package:speakaboo/core/api/api_service.dart';
import 'package:speakaboo/core/services/offline_sync_service.dart';

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
  });

  test('UserProfile parses v4 IELTS fields with defaults', () {
    final p = UserProfile.fromJson({
      'user_id': 'u1',
      'display_name': 'Nadia',
      'age_band': 'adult',
      'goal': 'ielts_academic',
      'level': 'intermediate',
      'daily_goal_minutes': 20,
      'reminder_time': '21:00',
      'theme': 'dark',
      'has_parent_pin': false,
      'exam_type': 'ielts_general',
      'target_band': 8.0,
      'exam_date': '2027-03-15',
      'bangla_help_enabled': false,
      'onboarding_completed': true,
    });

    expect(p.examType, 'ielts_general');
    expect(p.targetBand, 8.0);
    expect(p.examDate, '2027-03-15');
    expect(p.banglaHelpEnabled, isFalse);
    expect(p.onboardingCompleted, isTrue);
  });

  test('OfflineSyncService queues checkpoints offline and flushes when online', () async {
    bool online = false;
    int remoteSaves = 0;

    final client = MockClient((req) async {
      if (!online) {
        return http.Response('Offline', 503);
      }
      if (req.url.path.startsWith('/api/reliability/checkpoint/')) {
        if (req.method == 'PUT') {
          remoteSaves++;
          return http.Response(jsonEncode({'status': 'saved'}), 200);
        }
        if (req.method == 'GET') {
          return http.Response(
            jsonEncode({
              'user_id': 'u1',
              'session_key': 'writing_1',
              'session_kind': 'writing_draft',
              'payload': {'draft': 'Queued essay'},
            }),
            200,
          );
        }
      }
      return http.Response('Not Found', 404);
    });

    final api = ApiService(baseUrl: 'http://localhost:8000', client: client, authToken: 'tok');

    // Save while offline -> saved locally & queued
    final syncedNow = await OfflineSyncService.saveAndSyncCheckpoint(
      api: api,
      userId: 'u1',
      sessionKind: 'writing_draft',
      sessionKey: 'writing_1',
      payload: {'draft': 'Queued essay'},
    );
    expect(syncedNow, isFalse);
    expect(await OfflineSyncService.pendingCount(), 1);

    // Local resume still works while offline
    final local = await OfflineSyncService.loadCheckpoint(
      api: api,
      userId: 'u1',
      sessionKey: 'writing_1',
    );
    expect(local?['payload']?['draft'], 'Queued essay');

    // Connection returns -> flushPending replays queue
    online = true;
    final flushed = await OfflineSyncService.flushPending(api);
    expect(flushed, 1);
    expect(remoteSaves, 1);
    expect(await OfflineSyncService.pendingCount(), 0);
  });
}
