import 'package:flutter_test/flutter_test.dart';
import 'package:speakaboo/screens/today_screen.dart';
import 'package:speakaboo/widgets/friendly_error.dart';
import 'package:speakaboo/services/api_service.dart';

void main() {
  group('daysUntilExam', () {
    // 2026-12-08 12:00 UTC is 18:00 on 2026-12-08 in Dhaka (UTC+6)
    final now = DateTime.utc(2026, 12, 8, 12);

    test('counts whole days from today in Dhaka time', () {
      expect(daysUntilExam('2026-12-20', nowUtc: now), 12);
      expect(daysUntilExam('2026-12-08', nowUtc: now), 0);
    });

    test('uses the Dhaka date, which has already rolled over late in the UTC evening', () {
      // 2026-12-08 19:00 UTC is already 2026-12-09 01:00 in Dhaka
      expect(daysUntilExam('2026-12-09', nowUtc: DateTime.utc(2026, 12, 8, 19)), 0);
    });

    test('returns null for blank, invalid or past dates', () {
      expect(daysUntilExam('', nowUtc: now), isNull);
      expect(daysUntilExam('soon', nowUtc: now), isNull);
      expect(daysUntilExam('2026-12-01', nowUtc: now), isNull);
    });
  });

  group('friendlyMessage', () {
    test('never leaks raw exception text', () {
      expect(friendlyMessage(StateError('boom: secret internals')), 'Something went wrong. Please try again.');
    });

    test('keeps the server-written limit message on 429', () {
      final msg = friendlyMessage(ApiException("You've used today's 1 Writing marks.", 429));
      expect(msg, contains('Writing marks'));
    });

    test('maps auth and server failures to plain advice', () {
      expect(friendlyMessage(ApiException('x', 401)), contains('restart'));
      expect(friendlyMessage(ApiException('x', 503)), contains('busy'));
      expect(friendlyMessage(ApiException('x', 500)), contains('our side'));
    });
  });
}
