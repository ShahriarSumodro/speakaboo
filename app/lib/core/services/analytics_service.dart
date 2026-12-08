/// Analytics and error reporting client service for Speakaboo mobile app.
library;

import 'dart:developer' as developer;

import '../api/api_service.dart';

class AnalyticsEvent {
  final String name;
  final DateTime timestamp;
  final Map<String, dynamic> properties;

  AnalyticsEvent({
    required this.name,
    required this.timestamp,
    this.properties = const {},
  });
}

class AnalyticsService {
  static final AnalyticsService _instance = AnalyticsService._internal();
  factory AnalyticsService() => _instance;
  AnalyticsService._internal();

  final List<AnalyticsEvent> _events = [];
  final List<Map<String, dynamic>> _errorLog = [];

  ApiService? _api;
  final List<Map<String, dynamic>> _pending = [];
  bool _flushing = false;

  /// Connect to the server so events and errors are sent (best effort, never blocks the UI).
  void attach(ApiService api) => _api = api;

  List<AnalyticsEvent> get events => List.unmodifiable(_events);
  int get pendingCount => _pending.length;

  /// Send queued events. On failure they stay queued (capped) for the next attempt.
  Future<void> flush() async {
    final api = _api;
    if (api == null || _pending.isEmpty || _flushing) return;
    _flushing = true;
    final batch = List<Map<String, dynamic>>.of(_pending.take(50));
    try {
      final ok = await api.sendProductEvents(batch);
      if (ok) _pending.removeRange(0, batch.length);
    } finally {
      _flushing = false;
    }
  }
  List<Map<String, dynamic>> get errorLog => List.unmodifiable(_errorLog);

  /// Track product engagement event.
  void track(String eventName, [Map<String, dynamic>? properties]) {
    final event = AnalyticsEvent(
      name: eventName,
      timestamp: DateTime.now(),
      properties: properties ?? {},
    );
    _events.add(event);
    if (_events.length > 200) {
      _events.removeAt(0);
    }
    _pending.add({'name': eventName, 'props': properties ?? <String, dynamic>{}});
    if (_pending.length > 200) _pending.removeAt(0);
    developer.log('📊 [Analytics] $eventName: $properties');
  }

  /// Record an unexpected error or crash.
  void recordError(Object error, StackTrace? stackTrace, {String? context}) {
    final report = {
      'error': error.toString(),
      'stack': stackTrace?.toString(),
      'context': context,
      'timestamp': DateTime.now().toIso8601String(),
    };
    _errorLog.add(report);
    if (_errorLog.length > 50) {
      _errorLog.removeAt(0);
    }
    developer.log('💥 [CrashReporter] $error (context=$context)');
    _api?.reportError(
      errorType: error.runtimeType.toString(),
      message: error.toString().length > 500 ? error.toString().substring(0, 500) : error.toString(),
      stackTrace: stackTrace?.toString() ?? '',
      context: context ?? '',
    );
  }

  /// Clear events (for testing).
  void clear() {
    _events.clear();
    _errorLog.clear();
    _pending.clear();
  }
}
