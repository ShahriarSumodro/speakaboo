/// Calm IELTS Writing Practice & Mock Workspace
/// Supports Academic Task 1 (chart/process/map), General Task 1 (letters),
/// Task 2 essays (150 / 250 word targets), countdown timer, draft saving,
/// 4 criteria, line-by-line fixes, Band 8 sample, and rewrite comparison.
library;

import 'dart:async';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme/speakaboo_theme.dart';
import '../../data/models/ielts_writing_models.dart';
import '../../core/state/auth_provider.dart';
import '../../core/api/api_service.dart';
import '../../core/services/offline_sync_service.dart';
import '../../ui/friendly_error.dart';
import '../../core/services/analytics_service.dart';

class IeltsWritingScreen extends StatefulWidget {
  const IeltsWritingScreen({super.key});

  @override
  State<IeltsWritingScreen> createState() => _IeltsWritingScreenState();
}

class _IeltsWritingScreenState extends State<IeltsWritingScreen> {
  List<WritingTaskItem> _tasks = const [];
  WritingTaskItem? _activeTask;
  bool _loading = true;
  String? _error;

  final TextEditingController _essayCtrl = TextEditingController();
  Timer? _timer;
  int _secondsLeft = 0;
  bool _timerRunning = false;
  int _wordCount = 0;
  bool _submitting = false;
  WritingEvalResponse? _result;
  String? _draftStatus;

  @override
  void initState() {
    super.initState();
    _essayCtrl.addListener(_onTextChanged);
    WidgetsBinding.instance.addPostFrameCallback((_) => _loadTasks());
  }

  @override
  void dispose() {
    _timer?.cancel();
    _essayCtrl.removeListener(_onTextChanged);
    _essayCtrl.dispose();
    super.dispose();
  }

  void _onTextChanged() {
    final text = _essayCtrl.text.trim();
    final words = text.isEmpty ? 0 : text.split(RegExp(r'\s+')).where((w) => w.isNotEmpty).length;
    if (words != _wordCount && mounted) {
      setState(() => _wordCount = words);
    }
  }

  Future<void> _loadTasks() async {
    try {
      final api = context.read<ApiService>();
      final auth = context.read<AuthProvider>();
      final list = await api.getWritingTasks(examType: auth.profile?.examType);
      if (!mounted) return;
      setState(() {
        _tasks = list;
        _activeTask = list.isNotEmpty ? list.first : null;
        _secondsLeft = (_activeTask?.recommendedMinutes ?? 20) * 60;
        _loading = false;
        _error = null;
      });
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _error = 'Could not load writing tasks. ${friendlyMessage(e, context: 'ielts_writing_screen')}';
        _loading = false;
      });
    }
  }

  void _toggleTimer() {
    if (_timerRunning) {
      _timer?.cancel();
      setState(() => _timerRunning = false);
      return;
    }
    setState(() => _timerRunning = true);
    _timer = Timer.periodic(const Duration(seconds: 1), (t) {
      if (!mounted) {
        t.cancel();
        return;
      }
      if (_secondsLeft <= 1) {
        t.cancel();
        setState(() {
          _secondsLeft = 0;
          _timerRunning = false;
        });
      } else {
        setState(() => _secondsLeft--);
      }
    });
  }

  Future<void> _saveDraft() async {
    if (_activeTask == null) return;
    final api = context.read<ApiService>();
    final auth = context.read<AuthProvider>();
    await OfflineSyncService.saveAndSyncCheckpoint(
      api: api,
      userId: auth.userId.isEmpty ? 'guest' : auth.userId,
      sessionKind: 'writing_draft',
      sessionKey: 'draft_${_activeTask!.id}',
      payload: {'essay_text': _essayCtrl.text, 'word_count': _wordCount},
    );
    if (mounted) {
      setState(() => _draftStatus = 'Draft saved locally');
    }
  }

  Future<void> _submitEssay() async {
    if (_activeTask == null) return;
    setState(() => _submitting = true);
    try {
      final api = context.read<ApiService>();
      final auth = context.read<AuthProvider>();
      AnalyticsService().track('mark_requested', {'skill': 'writing'});
      final res = await api.evaluateWriting(
        userId: auth.userId.isEmpty ? null : auth.userId,
        taskId: _activeTask!.id,
        essayText: _essayCtrl.text,
      );
      if (mounted) {
        setState(() {
          _result = res;
          _submitting = false;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() => _submitting = false);
        showApiError(context, e, context: 'ielts_writing_screen');
      }
    }
  }

  String _formatClock(int sec) {
    final m = (sec ~/ 60).toString().padLeft(2, '0');
    final s = (sec % 60).toString().padLeft(2, '0');
    return '$m:$s';
  }

  Widget _buildVisualData(WritingTaskItem task) {
    if (task.visualType == 'chart') {
      final cols = (task.visualData['columns'] as List<dynamic>? ?? []).map((e) => e.toString()).toList();
      final rows = (task.visualData['rows'] as List<dynamic>? ?? []);
      return SingleChildScrollView(
        scrollDirection: Axis.horizontal,
        child: DataTable(
          columns: cols.map((c) => DataColumn(label: Text(c, style: const TextStyle(fontWeight: FontWeight.bold)))).toList(),
          rows: rows
              .map((r) => DataRow(cells: (r as List<dynamic>).map((cell) => DataCell(Text(cell.toString()))).toList()))
              .toList(),
        ),
      );
    }
    if (task.visualType == 'process') {
      final steps = (task.visualData['steps'] as List<dynamic>? ?? []).map((e) => e.toString()).toList();
      return Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: steps.map((s) => Padding(padding: const EdgeInsets.only(bottom: 4), child: Text(s))).toList(),
      );
    }
    if (task.visualType == 'map') {
      final before = (task.visualData['before_2005'] as Map<String, dynamic>? ?? {});
      final after = (task.visualData['after_2025'] as Map<String, dynamic>? ?? {});
      return Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text('2005 Layout:', style: TextStyle(fontWeight: FontWeight.bold)),
          ...before.entries.map((e) => Text('${e.key}: ${e.value}', style: const TextStyle(fontSize: 12))),
          const SizedBox(height: 6),
          const Text('2025 Redeveloped:', style: TextStyle(fontWeight: FontWeight.bold)),
          ...after.entries.map((e) => Text('${e.key}: ${e.value}', style: const TextStyle(fontSize: 12))),
        ],
      );
    }
    return const SizedBox.shrink();
  }

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final auth = context.watch<AuthProvider>();
    final banglaOn = auth.profile?.banglaHelpEnabled ?? true;

    return Scaffold(
      appBar: AppBar(
        title: const Text('IELTS Writing Studio'),
        actions: [
          TextButton.icon(
            onPressed: _toggleTimer,
            icon: Icon(_timerRunning ? Icons.pause_circle_outline : Icons.timer_outlined),
            label: Text(_formatClock(_secondsLeft)),
          ),
        ],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? Center(child: Text(_error!, style: TextStyle(color: c.error)))
              : SingleChildScrollView(
                  padding: const EdgeInsets.all(SpeakabooTheme.spacingMd),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                    if (_tasks.isNotEmpty && _activeTask != null) ...[
                      DropdownButton<String>(
                        isExpanded: true,
                        value: _activeTask!.id,
                        items: _tasks
                            .map((t) => DropdownMenuItem(
                                  value: t.id,
                                  child: Text('Task ${t.taskNumber} (${t.visualType}): ${t.title}'),
                                ))
                            .toList(),
                        onChanged: (id) {
                          final match = _tasks.where((t) => t.id == id).firstOrNull;
                          if (match != null) {
                            _timer?.cancel();
                            setState(() {
                              _activeTask = match;
                              _secondsLeft = match.recommendedMinutes * 60;
                              _timerRunning = false;
                              _result = null;
                            });
                          }
                        },
                      ),
                      const SizedBox(height: 10),
                      Card(
                        child: Padding(
                          padding: const EdgeInsets.all(14),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                'Task ${_activeTask!.taskNumber} • Minimum ${_activeTask!.minWords} words • ${_activeTask!.recommendedMinutes} min',
                                style: const TextStyle(fontWeight: FontWeight.bold),
                              ),
                              const SizedBox(height: 6),
                              Text(_activeTask!.prompt, style: const TextStyle(height: 1.5)),
                              if (banglaOn && _activeTask!.banglaHint.isNotEmpty) ...[
                                const SizedBox(height: 6),
                                Text(_activeTask!.banglaHint, style: TextStyle(fontSize: 12, color: c.textSecondary)),
                              ],
                              const SizedBox(height: 8),
                              _buildVisualData(_activeTask!),
                            ],
                          ),
                        ),
                      ),
                      const SizedBox(height: 12),
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Text(
                            'Words: $_wordCount / ${_activeTask!.minWords} min',
                            style: TextStyle(
                              fontWeight: FontWeight.bold,
                              color: _wordCount >= _activeTask!.minWords ? c.textPrimary : c.orange,
                            ),
                          ),
                          if (_draftStatus != null) Text(_draftStatus!, style: const TextStyle(fontSize: 12)),
                        ],
                      ),
                      const SizedBox(height: 8),
                      TextField(
                        controller: _essayCtrl,
                        maxLines: 8,
                        decoration: const InputDecoration(
                          border: OutlineInputBorder(),
                          hintText: 'Write your IELTS response here...',
                        ),
                      ),
                      const SizedBox(height: 10),
                      Row(
                        children: [
                          OutlinedButton.icon(
                            onPressed: _saveDraft,
                            icon: const Icon(Icons.save_outlined),
                            label: const Text('Save Draft'),
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            child: FilledButton(
                              onPressed: _submitting ? null : _submitEssay,
                              child: Text(_submitting ? 'Checking...' : 'Evaluate Writing'),
                            ),
                          ),
                        ],
                      ),
                    ],

                    if (_result != null) ...[
                      const SizedBox(height: 16),
                      Card(
                        child: Padding(
                          padding: const EdgeInsets.all(14),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                'Estimated Range: ${_result!.report.rangeLabel}',
                                style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 18),
                              ),
                              Text(_result!.report.reason, style: const TextStyle(fontSize: 12)),
                              const Divider(),
                              ..._result!.report.criteria.entries.map((e) => Text(
                                    '${e.key.replaceAll('_', ' ').toUpperCase()}: ${e.value['range_label'] ?? ''}',
                                    style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600),
                                  )),
                              if (_result!.report.lineFixes.isNotEmpty) ...[
                                const SizedBox(height: 8),
                                const Text('Line-by-line Fixes:', style: TextStyle(fontWeight: FontWeight.bold)),
                                ..._result!.report.lineFixes.map((f) => Text(
                                      'Line ${f.lineNumber}: "${f.original}" -> ${f.issue} Suggested: "${f.improved}"',
                                      style: const TextStyle(fontSize: 12),
                                    )),
                              ],
                              const SizedBox(height: 8),
                              const Text('Band 8 Sample:', style: TextStyle(fontWeight: FontWeight.bold)),
                              Text(_result!.report.band8Sample, style: const TextStyle(fontSize: 12, height: 1.4)),
                              const SizedBox(height: 8),
                              OutlinedButton(
                                onPressed: () => setState(() => _result = null),
                                child: const Text('Rewrite & Compare'),
                              ),
                            ],
                          ),
                        ),
                      ),
                    ],
                  ],
                  ),
                ),
    );
  }
}
