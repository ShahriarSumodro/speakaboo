/// Local notification & habit reminder service for Speakaboo.
///
/// One gentle reminder a day at the learner's chosen time (Asia/Dhaka), opt-in, never more.
/// The next 7 days are scheduled at once and re-planned every time the app opens, so the text
/// can mention what is actually waiting (review words, streak, exam countdown).
library;

import 'package:flutter/foundation.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:timezone/data/latest_all.dart' as tzdata;
import 'package:timezone/timezone.dart' as tz;

/// Title/body for one reminder. Pure so it can be tested without a phone.
class ReminderCopy {
  final String title;
  final String body;

  const ReminderCopy(this.title, this.body);
}

ReminderCopy buildReminderCopy({
  required int dayIndex,
  required int dueWords,
  required int streak,
  int? daysToExam,
}) {
  if (dayIndex == 0) {
    if (dueWords > 0) {
      return ReminderCopy(
        '$dueWords ${dueWords == 1 ? 'word is' : 'words are'} due for review',
        'A 2-minute review now keeps them in your memory.',
      );
    }
    if (streak >= 2) {
      return ReminderCopy('Keep your $streak-day streak', "Today's 15-minute lesson is ready.");
    }
  }
  if (daysToExam != null && daysToExam > 0 && daysToExam <= 60 && dayIndex % 3 == 0) {
    return ReminderCopy('$daysToExam days to your exam', "Today's lesson takes about 15 minutes.");
  }
  const generic = [
    ReminderCopy("Today's lesson is ready", 'One short lesson and one speaking or writing answer.'),
    ReminderCopy('Time for your IELTS practice', 'Fifteen minutes today moves your band up.'),
    ReminderCopy('Speak for two minutes?', 'Answer one question and get your band estimate.'),
    ReminderCopy('Fix one mistake today', 'Redo your last answer with the upgrade we suggested.'),
  ];
  return generic[dayIndex % generic.length];
}

class NotificationService {
  static const String _prefEnabledKey = 'daily_reminders_enabled';
  static const String _prefTimeKey = 'daily_reminder_time';
  static const String _prefLastNotifDateKey = 'last_notif_date';

  static final List<Map<String, String>> _reminderTemplates = [
    {
      'character': 'examiner_tariq',
      'title': 'Ready for your daily IELTS Speaking check-in?',
      'body': 'Dr. Tariq Rahman is ready for a calm timed Part 1–3 session.',
    },
    {
      'character': 'dhaka_detective',
      'title': 'Detective Kabir has a fluency mission!',
      'body': 'Practise natural everyday English for 5 minutes to protect your streak.',
    },
    {
      'character': 'professor_anika',
      'title': 'Today\'s Band 8+ vocabulary is waiting',
      'body': 'Professor Anika has a fresh coaching prompt ready for you.',
    },
  ];


  static const int _idBase = 100;
  static const int _daysAhead = 7;
  static final FlutterLocalNotificationsPlugin _plugin = FlutterLocalNotificationsPlugin();
  static bool _ready = false;

  static bool get _supported =>
      !kIsWeb && (defaultTargetPlatform == TargetPlatform.android || defaultTargetPlatform == TargetPlatform.iOS);

  /// Initialise the plugin and the Dhaka time zone. Safe to call more than once; no-op on web/desktop.
  static Future<void> init() async {
    if (_ready || !_supported) return;
    tzdata.initializeTimeZones();
    tz.setLocalLocation(tz.getLocation('Asia/Dhaka'));
    await _plugin.initialize(
      settings: const InitializationSettings(
        android: AndroidInitializationSettings('@mipmap/ic_launcher'),
        iOS: DarwinInitializationSettings(
          requestAlertPermission: false,
          requestBadgePermission: false,
          requestSoundPermission: false,
        ),
      ),
    );
    _ready = true;
  }

  /// Ask the OS for permission and, only if granted, switch reminders on. Returns whether they are on.
  static Future<bool> enableWithPermission() async {
    if (!_supported) return false;
    await init();
    final android = _plugin.resolvePlatformSpecificImplementation<AndroidFlutterLocalNotificationsPlugin>();
    final ios = _plugin.resolvePlatformSpecificImplementation<IOSFlutterLocalNotificationsPlugin>();
    final granted = (await android?.requestNotificationsPermission()) ??
        (await ios?.requestPermissions(alert: true, badge: false, sound: true)) ??
        false;
    await setEnabled(granted);
    return granted;
  }

  static Future<void> cancelAll() async {
    if (!_supported) return;
    await init();
    await _plugin.cancelAllPendingNotifications();
  }

  /// Plan the next 7 daily reminders. Call whenever the app opens with fresh numbers.
  static Future<void> reschedule({required int dueWords, required int streak, int? daysToExam}) async {
    if (!_supported || !await isEnabled()) return;
    await init();
    await _plugin.cancelAllPendingNotifications();
    final parts = (await getReminderTime()).split(':');
    final hour = int.tryParse(parts.first) ?? 20;
    final minute = int.tryParse(parts.length > 1 ? parts[1] : '0') ?? 0;
    final now = tz.TZDateTime.now(tz.local);
    for (var i = 0; i < _daysAhead; i++) {
      var when = tz.TZDateTime(tz.local, now.year, now.month, now.day + i, hour, minute);
      if (!when.isAfter(now)) continue; // today's slot already passed
      final copy = buildReminderCopy(
        dayIndex: i,
        dueWords: dueWords,
        streak: streak,
        daysToExam: daysToExam == null ? null : daysToExam - i,
      );
      await _plugin.zonedSchedule(
        id: _idBase + i,
        scheduledDate: when,
        notificationDetails: const NotificationDetails(
          android: AndroidNotificationDetails(
            'daily_practice',
            'Daily practice reminder',
            channelDescription: 'One gentle reminder a day at the time you choose',
            importance: Importance.defaultImportance,
            priority: Priority.defaultPriority,
          ),
          iOS: DarwinNotificationDetails(),
        ),
        androidScheduleMode: AndroidScheduleMode.inexactAllowWhileIdle,
        title: copy.title,
        body: copy.body,
      );
    }
  }

  /// Check if daily reminders are enabled.
  static Future<bool> isEnabled() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getBool(_prefEnabledKey) ?? false;
  }

  /// Enable or disable daily practice reminders (stored only; use [enableWithPermission] to turn on).
  static Future<void> setEnabled(bool enabled) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool(_prefEnabledKey, enabled);
    if (!enabled) await cancelAll();
  }

  /// Get scheduled reminder time (HH:mm, default 20:00).
  static Future<String> getReminderTime() async {
    final prefs = await SharedPreferences.getInstance();
    return prefs.getString(_prefTimeKey) ?? '20:00';
  }

  /// Set scheduled reminder time (HH:mm).
  static Future<void> setReminderTime(String time) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_prefTimeKey, time);
  }

  /// Check if today's reminder should fire (frequency capped to 1 per day).
  static Future<bool> shouldNotifyToday() async {
    final enabled = await isEnabled();
    if (!enabled) return false;

    final prefs = await SharedPreferences.getInstance();
    final lastDate = prefs.getString(_prefLastNotifDateKey);
    final today = DateTime.now().toIso8601String().substring(0, 10);

    return lastDate != today;
  }

  /// Mark reminder as delivered today.
  static Future<void> markDeliveredToday() async {
    final prefs = await SharedPreferences.getInstance();
    final today = DateTime.now().toIso8601String().substring(0, 10);
    await prefs.setString(_prefLastNotifDateKey, today);
  }

  /// Get companion-specific reminder message.
  static Map<String, String> getReminderCopy(String characterId) {
    for (final t in _reminderTemplates) {
      if (t['character'] == characterId) return t;
    }
    return _reminderTemplates.first;
  }
}
