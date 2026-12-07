/// Learn tab: the "book". Next-up recommendation + Chapter > Topic list with mastery status.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../config/theme.dart';
import '../models/course_models.dart';
import '../providers/auth_provider.dart';
import '../services/api_service.dart';
import '../widgets/sticker/sticker.dart';
import 'topic_screen.dart';
import '../widgets/friendly_error.dart';

class LearnScreen extends StatefulWidget {
  const LearnScreen({super.key});

  @override
  State<LearnScreen> createState() => _LearnScreenState();
}

class _LearnScreenState extends State<LearnScreen> {
  CourseDetail? _course;
  NextUp? _next;
  String? _error;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _load());
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final api = context.read<ApiService>();
      final auth = context.read<AuthProvider>();
      final courses = await api.listCourses();
      if (courses.isEmpty) {
        throw StateError('No courses are installed yet.');
      }
      final id = courses.first['id'] as String;
      final course = await api.getCourse(id);
      NextUp? next;
      if (auth.userId.isNotEmpty) {
        try {
          next = await api.getCourseNextUp(id);
        } on ApiException catch (e) {
          debugPrint('next-up unavailable: $e');
        }
      }
      if (!mounted) return;
      setState(() {
        _course = course;
        _next = next;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = friendlyMessage(e, context: 'learn_screen');
        _loading = false;
      });
    }
  }

  Future<void> _open(String topicId) async {
    await Navigator.push(
      context,
      MaterialPageRoute(builder: (_) => TopicScreen(courseId: _course!.id, topicId: topicId)),
    );
    if (mounted) _load(); // refresh progress after studying
  }

  Color _statusColor(BuildContext context, String status) {
    final c = context.colors;
    return switch (status) {
      'mastered' => c.lime,
      'weak' => c.orange,
      'learning' => c.yellow,
      _ => c.surface,
    };
  }

  String _statusLabel(String status) => switch (status) {
        'mastered' => 'MASTERED',
        'weak' => 'NEEDS WORK',
        'learning' => 'IN PROGRESS',
        _ => 'NEW',
      };

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    return Scaffold(
      appBar: AppBar(title: const Text('Learn')),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? Center(
                  child: Padding(
                    padding: const EdgeInsets.all(24),
                    child: Column(mainAxisSize: MainAxisSize.min, children: [
                      Text(_error!, textAlign: TextAlign.center),
                      const SizedBox(height: 12),
                      FilledButton(onPressed: _load, child: const Text('Refresh')),
                    ]),
                  ),
                )
              : RefreshIndicator(
                  onRefresh: _load,
                  child: ListView(
                    padding: const EdgeInsets.all(16),
                    children: [
                      Text(_course!.title, style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800)),
                      const SizedBox(height: 4),
                      Text('${_course!.masteredCount} of ${_course!.topicCount} topics mastered',
                          style: TextStyle(color: c.textSecondary)),
                      const SizedBox(height: 8),
                      LinearProgressIndicator(
                        value: _course!.topicCount == 0 ? 0 : _course!.masteredCount / _course!.topicCount,
                        minHeight: 8,
                        borderRadius: BorderRadius.circular(4),
                      ),
                      const SizedBox(height: 16),
                      if (_next != null)
                        StickerCard(
                          backgroundColor: c.yellow,
                          onTap: () => _open(_next!.topic.id),
                          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                            const PillLabel(text: 'UP NEXT FOR YOU'),
                            const SizedBox(height: 8),
                            Text(_next!.topic.title, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 18)),
                            const SizedBox(height: 4),
                            Text(_next!.reason),
                          ]),
                        ),
                      for (final ch in _course!.chapters) ...[
                        const SizedBox(height: 20),
                        Text(ch.title, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 17)),
                        if (ch.titleBn.isNotEmpty) Text(ch.titleBn, style: TextStyle(color: c.textSecondary)),
                        const SizedBox(height: 8),
                        for (final t in ch.topics)
                          Padding(
                            padding: const EdgeInsets.only(bottom: 10),
                            child: StickerCard(
                              backgroundColor: c.surface,
                              onTap: () => _open(t.id),
                              child: Row(children: [
                                Expanded(
                                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                                    Text(t.title, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16)),
                                    const SizedBox(height: 2),
                                    Text(
                                      '${t.skill} · ${t.estimatedMinutes} min · ${t.questionCount} questions',
                                      style: TextStyle(color: c.textSecondary, fontSize: 12),
                                    ),
                                  ]),
                                ),
                                PillLabel(text: _statusLabel(t.status), backgroundColor: _statusColor(context, t.status)),
                              ]),
                            ),
                          ),
                      ],
                    ],
                  ),
                ),
    );
  }
}
