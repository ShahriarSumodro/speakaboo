import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:speakaboo/core/services/analytics_service.dart';
import 'package:speakaboo/core/api/api_service.dart';

void main() {
  test('events stay queued when the server is unreachable and are sent later', () async {
    var fail = true;
    final bodies = <Map<String, dynamic>>[];
    final api = ApiService(
      baseUrl: 'http://localhost:8000',
      authToken: 't',
      client: MockClient((request) async {
        if (fail) return http.Response('{}', 503);
        bodies.add(jsonDecode(request.body) as Map<String, dynamic>);
        return http.Response(jsonEncode({'status': 'recorded'}), 200);
      }),
    );
    final analytics = AnalyticsService()..clear();
    analytics.attach(api);
    analytics.track('app_open', {'steps_done': 1});
    analytics.track('lesson_answer', {'topic': 't1'});

    await analytics.flush();
    expect(analytics.pendingCount, 2, reason: 'a failed send must not lose events');

    fail = false;
    await analytics.flush();
    expect(analytics.pendingCount, 0);
    final events = bodies.single['events'] as List<dynamic>;
    expect(events.map((e) => (e as Map)['name']), ['app_open', 'lesson_answer']);
    analytics.clear();
  });
}
