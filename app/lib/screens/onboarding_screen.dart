/// Onboarding screen with IELTS Academic/General track selection, target band,
/// exam date, daily minutes, Bangla toggle, try-before-signup entry, and 4-skill diagnostic.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../config/theme.dart';
import '../models/diagnostic_models.dart';
import '../providers/auth_provider.dart';
import '../services/api_service.dart';
import '../widgets/playful/playful.dart';
import '../widgets/friendly_error.dart';

class OnboardingScreen extends StatefulWidget {
  final VoidCallback onFinish;

  const OnboardingScreen({super.key, required this.onFinish});

  @override
  State<OnboardingScreen> createState() => _OnboardingScreenState();
}

class _OnboardingScreenState extends State<OnboardingScreen> {
  String _selectedAgeBand = 'adult';
  String _selectedGoal = 'IELTS Academic (Band 8+)';
  String _examType = 'ielts_academic';
  double _targetBand = 8.0;
  int _dailyMinutes = 30;
  bool _banglaHelp = true;
  String _selectedLevel = 'intermediate';

  final TextEditingController _examDateController = TextEditingController();
  final TextEditingController _writingDiagCtrl = TextEditingController();
  final TextEditingController _speakingDiagCtrl = TextEditingController();

  @override
  void dispose() {
    _examDateController.dispose();
    _writingDiagCtrl.dispose();
    _speakingDiagCtrl.dispose();
    super.dispose();
  }

  void _saveProfileAndContinue({required bool markCompleted}) {
    try {
      context.read<AuthProvider>().updateProfile({
        'level': _selectedLevel,
        'age_band': _selectedAgeBand,
        'goal': _selectedGoal,
        'exam_type': _examType,
        'target_band': _targetBand,
        'exam_date': _examDateController.text.trim(),
        'daily_goal_minutes': _dailyMinutes,
        'bangla_help_enabled': _banglaHelp,
        'onboarding_completed': markCompleted,
      }).catchError((Object e) {
        debugPrint('[onboarding_screen] profile save error: $e');
        return false;
      });
    } catch (e) {
      debugPrint('[onboarding_screen] profile save error: $e');
    }
    widget.onFinish();
  }

  Future<void> _openFourSkillDiagnostic() async {
    final api = context.read<ApiService>();
    final auth = context.read<AuthProvider>();

    DiagnosticPackage pkg;
    try {
      pkg = await api.getDiagnosticItems(examType: _examType);
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(friendlyMessage(e, context: 'onboarding_screen'))),
        );
      }
      return;
    }

    if (!mounted) return;
    final readingAnswers = <String, String>{};
    final listeningAnswers = <String, String>{};

    await showDialog<void>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (context, setDlgState) => AlertDialog(
          title: Text('4-Skill Diagnostic (${_examType == 'ielts_general' ? 'General' : 'Academic'})'),
          content: SizedBox(
            width: double.maxFinite,
            child: SingleChildScrollView(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text('1. Reading: ${pkg.readingTitle}', style: const TextStyle(fontWeight: FontWeight.bold)),
                  const SizedBox(height: 6),
                  Text(pkg.readingPassage, style: const TextStyle(fontSize: 13, height: 1.4)),
                  const SizedBox(height: 8),
                  ...pkg.readingQuestions.map((q) => Padding(
                        padding: const EdgeInsets.only(bottom: 8),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(q.prompt, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                            if (q.options.isNotEmpty)
                              Wrap(
                                spacing: 6,
                                children: q.options.map((opt) {
                                  final selected = readingAnswers[q.id] == opt;
                                  return ChoiceChip(
                                    label: Text(opt, style: const TextStyle(fontSize: 11)),
                                    selected: selected,
                                    onSelected: (_) => setDlgState(() => readingAnswers[q.id] = opt),
                                  );
                                }).toList(),
                              )
                            else
                              TextField(
                                decoration: const InputDecoration(hintText: 'Your short answer', isDense: true),
                                onChanged: (v) => readingAnswers[q.id] = v,
                              ),
                          ],
                        ),
                      )),
                  const Divider(),
                  Text('2. Listening: ${pkg.listeningTitle}', style: const TextStyle(fontWeight: FontWeight.bold)),
                  const SizedBox(height: 6),
                  Text(pkg.listeningScript, style: const TextStyle(fontSize: 12, fontStyle: FontStyle.italic)),
                  const SizedBox(height: 8),
                  ...pkg.listeningQuestions.map((q) => Padding(
                        padding: const EdgeInsets.only(bottom: 8),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(q.prompt, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                            if (q.options.isNotEmpty)
                              Wrap(
                                spacing: 6,
                                children: q.options.map((opt) {
                                  final selected = listeningAnswers[q.id] == opt;
                                  return ChoiceChip(
                                    label: Text(opt, style: const TextStyle(fontSize: 11)),
                                    selected: selected,
                                    onSelected: (_) => setDlgState(() => listeningAnswers[q.id] = opt),
                                  );
                                }).toList(),
                              )
                            else
                              TextField(
                                decoration: const InputDecoration(hintText: 'Your answer', isDense: true),
                                onChanged: (v) => listeningAnswers[q.id] = v,
                              ),
                          ],
                        ),
                      )),
                  const Divider(),
                  const Text('3. Writing (min 25 words for honest range)', style: TextStyle(fontWeight: FontWeight.bold)),
                  const SizedBox(height: 4),
                  Text(pkg.writingPrompt, style: const TextStyle(fontSize: 12)),
                  if (_banglaHelp && pkg.writingBanglaPrompt.isNotEmpty)
                    Text(pkg.writingBanglaPrompt, style: const TextStyle(fontSize: 11)),
                  const SizedBox(height: 6),
                  TextField(
                    controller: _writingDiagCtrl,
                    maxLines: 3,
                    decoration: const InputDecoration(
                      border: OutlineInputBorder(),
                      hintText: 'Write 2–3 clear sentences...',
                    ),
                  ),
                  const SizedBox(height: 10),
                  const Text('4. Speaking Sample (pronunciation not scored yet)', style: TextStyle(fontWeight: FontWeight.bold)),
                  const SizedBox(height: 4),
                  Text(pkg.speakingPrompt, style: const TextStyle(fontSize: 12)),
                  if (_banglaHelp && pkg.speakingBanglaPrompt.isNotEmpty)
                    Text(pkg.speakingBanglaPrompt, style: const TextStyle(fontSize: 11)),
                  const SizedBox(height: 6),
                  TextField(
                    controller: _speakingDiagCtrl,
                    maxLines: 2,
                    decoration: const InputDecoration(
                      border: OutlineInputBorder(),
                      hintText: 'Type or paste what you say...',
                    ),
                  ),
                ],
              ),
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () async {
                Navigator.of(ctx).pop();
                await _submitFourSkillDiagnostic(
                  api: api,
                  userId: auth.userId.isEmpty ? null : auth.userId,
                  readingAnswers: readingAnswers,
                  listeningAnswers: listeningAnswers,
                );
              },
              child: const Text('See Band Range'),
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _submitFourSkillDiagnostic({
    required ApiService api,
    required String? userId,
    required Map<String, String> readingAnswers,
    required Map<String, String> listeningAnswers,
  }) async {
    try {
      final evalRes = await api.evaluateDiagnostic(
        userId: userId,
        examType: _examType,
        targetBand: _targetBand,
        examDate: _examDateController.text.trim(),
        dailyMinutes: _dailyMinutes,
        banglaHelpEnabled: _banglaHelp,
        readingAnswers: readingAnswers,
        listeningAnswers: listeningAnswers,
        writingText: _writingDiagCtrl.text,
        speakingTranscript: _speakingDiagCtrl.text,
      );

      if (!mounted) return;
      await showDialog<void>(
        context: context,
        builder: (ctx) => AlertDialog(
          title: Text('Estimated Range: ${evalRes.overallRangeLabel}'),
          content: SingleChildScrollView(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(evalRes.overallNote),
                const SizedBox(height: 10),
                ...evalRes.skills.entries.map((entry) => Padding(
                      padding: const EdgeInsets.only(bottom: 6),
                      child: Text(
                        '${entry.key.toUpperCase()}: ${entry.value.rangeLabel} — ${entry.value.reason}',
                        style: const TextStyle(fontSize: 12),
                      ),
                    )),
                if (evalRes.studyPlan.todayTasks.isNotEmpty) ...[
                  const Divider(),
                  const Text("Adapted Today's Plan:", style: TextStyle(fontWeight: FontWeight.bold)),
                  ...evalRes.studyPlan.todayTasks.map((t) => Text('• ${t.title} (${t.minutes} min)', style: const TextStyle(fontSize: 12))),
                ],
              ],
            ),
          ),
          actions: [
            FilledButton(
              onPressed: () => Navigator.of(ctx).pop(),
              child: const Text('Apply Plan'),
            ),
          ],
        ),
      );
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(friendlyMessage(e, context: 'onboarding_screen'))),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final colors = context.colors;
    return Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.symmetric(
            horizontal: SpeakabooTheme.spacingXl,
            vertical: SpeakabooTheme.spacingLg,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const SizedBox(height: SpeakabooTheme.spacingMd),
              const Center(
                child: PlayfulCharacter(
                  characterId: 'professor_anika',
                  mood: CharacterMood.encouraging,
                  size: 96,
                ),
              ),
              const SizedBox(height: SpeakabooTheme.spacingMd),
              const PlayfulMarkerText(
                prefix: 'Welcome to ',
                highlighted: 'Speakaboo!',
                fontSize: 28,
                textAlign: TextAlign.center,
              ),
              const SizedBox(height: SpeakabooTheme.spacingSm),
              Text(
                'Structured IELTS Band 8+ & everyday English fluency for ages 16+.',
                textAlign: TextAlign.center,
                style: TextStyle(
                  fontSize: SpeakabooTheme.baseFontSize,
                  color: colors.textSecondary,
                ),
              ),
              const SizedBox(height: SpeakabooTheme.spacingLg),

              // 1. Age group (16+ only)
              Text(
                'Who is learning?',
                style: TextStyle(
                  fontSize: SpeakabooTheme.captionSize,
                  fontWeight: FontWeight.bold,
                  color: colors.textSecondary,
                ),
              ),
              const SizedBox(height: SpeakabooTheme.spacingSm),
              _buildAgeBandSelector(),
              const SizedBox(height: SpeakabooTheme.spacingMd),

              // 2. Exam Type (Data-driven track)
              Text(
                'Choose your exam track:',
                style: TextStyle(
                  fontSize: SpeakabooTheme.captionSize,
                  fontWeight: FontWeight.bold,
                  color: colors.textSecondary,
                ),
              ),
              const SizedBox(height: SpeakabooTheme.spacingSm),
              _buildGoalSelector(),
              const SizedBox(height: SpeakabooTheme.spacingMd),

              // 3. Target Band + Daily Minutes
              Text(
                'Target Band & Daily Study Time:',
                style: TextStyle(
                  fontSize: SpeakabooTheme.captionSize,
                  fontWeight: FontWeight.bold,
                  color: colors.textSecondary,
                ),
              ),
              const SizedBox(height: SpeakabooTheme.spacingSm),
              Wrap(
                spacing: 8,
                children: [6.5, 7.0, 7.5, 8.0, 8.5].map((b) {
                  return ChoiceChip(
                    label: Text(b.toStringAsFixed(1)),
                    selected: _targetBand == b,
                    onSelected: (_) => setState(() => _targetBand = b),
                  );
                }).toList(),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                children: [15, 30, 45, 60].map((m) {
                  return ChoiceChip(
                    label: Text('$m min'),
                    selected: _dailyMinutes == m,
                    onSelected: (_) => setState(() => _dailyMinutes = m),
                  );
                }).toList(),
              ),
              const SizedBox(height: SpeakabooTheme.spacingMd),

              // 4. Optional Exam Date + Bangla Toggle
              TextField(
                controller: _examDateController,
                decoration: const InputDecoration(
                  labelText: 'Target Exam Date (optional, YYYY-MM-DD)',
                  hintText: 'e.g. 2026-12-20',
                  border: OutlineInputBorder(),
                  isDense: true,
                ),
              ),
              SwitchListTile(
                contentPadding: EdgeInsets.zero,
                title: const Text('Bangla Support (বাংলা সাহায্য)'),
                subtitle: const Text('Turn off anytime for pure English immersion'),
                value: _banglaHelp,
                onChanged: (v) => setState(() => _banglaHelp = v),
              ),
              const SizedBox(height: SpeakabooTheme.spacingSm),

              // 5. Level + 4-Skill Diagnostic
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text(
                    'Current Level:',
                    style: TextStyle(
                      fontSize: SpeakabooTheme.captionSize,
                      fontWeight: FontWeight.bold,
                      color: colors.textSecondary,
                    ),
                  ),
                  TextButton.icon(
                    onPressed: _openFourSkillDiagnostic,
                    icon: const Icon(Icons.assessment_outlined, size: 18),
                    label: const Text('4-Skill Diagnostic'),
                  ),
                ],
              ),
              const SizedBox(height: SpeakabooTheme.spacingSm),
              _buildLevelSelector(),
              const SizedBox(height: SpeakabooTheme.spacingLg),

              FilledButton(
                onPressed: () => _saveProfileAndContinue(markCompleted: true),
                style: FilledButton.styleFrom(
                  minimumSize: const Size(double.infinity, SpeakabooTheme.minTapTarget),
                ),
                child: const Text('Start Speaking Practice'),
              ),
              const SizedBox(height: SpeakabooTheme.spacingSm),
              TextButton(
                onPressed: () => _saveProfileAndContinue(markCompleted: false),
                child: Text(
                  'Try Before Sign-Up',
                  style: TextStyle(color: colors.textSecondary, fontSize: 13, fontWeight: FontWeight.w600),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildAgeBandSelector() {
    final colors = context.colors;
    final bands = [
      {'id': 'teen', 'label': 'Student (16-18)', 'icon': Icons.school},
      {'id': 'adult', 'label': 'Adult (18+)', 'icon': Icons.work_outline},
    ];

    return Row(
      children: bands.map((band) {
        final isSelected = _selectedAgeBand == band['id'];
        return Expanded(
          child: GestureDetector(
            onTap: () => setState(() => _selectedAgeBand = band['id'] as String),
            child: Container(
              margin: const EdgeInsets.symmetric(horizontal: 4),
              padding: const EdgeInsets.symmetric(vertical: 10),
              decoration: BoxDecoration(
                color: isSelected ? colors.accent.withValues(alpha: 0.1) : colors.surface,
                borderRadius: BorderRadius.circular(SpeakabooTheme.radiusSm),
                border: Border.all(
                  color: isSelected ? colors.accent : Colors.transparent,
                  width: 2,
                ),
              ),
              child: Column(
                children: [
                  Icon(band['icon'] as IconData, size: 22, color: isSelected ? colors.accent : colors.textSecondary),
                  const SizedBox(height: 4),
                  Text(
                    band['label'] as String,
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      fontSize: 12,
                      fontWeight: isSelected ? FontWeight.bold : FontWeight.normal,
                      color: isSelected ? colors.accent : colors.textPrimary,
                    ),
                  ),
                ],
              ),
            ),
          ),
        );
      }).toList(),
    );
  }

  Widget _buildGoalSelector() {
    final colors = context.colors;
    final options = [
      ('IELTS Academic (Band 8+)', 'ielts_academic', 'IELTS Academic (Band 8+)'),
      ('IELTS General Training', 'ielts_general', 'IELTS General'),
      ('Fluency & Confidence', 'ielts_general', 'Fluency & Career'),
    ];

    return Wrap(
      spacing: 8,
      runSpacing: 8,
      children: options.map((opt) {
        final (goalVal, trackId, label) = opt;
        final isSelected = _selectedGoal == goalVal;
        return ChoiceChip(
          label: Text(label),
          selected: isSelected,
          onSelected: (_) => setState(() {
            _selectedGoal = goalVal;
            _examType = trackId;
          }),
          selectedColor: colors.accent.withValues(alpha: 0.15),
          labelStyle: TextStyle(
            color: isSelected ? colors.accent : colors.textPrimary,
            fontWeight: isSelected ? FontWeight.bold : FontWeight.normal,
          ),
        );
      }).toList(),
    );
  }

  Widget _buildLevelSelector() {
    final colors = context.colors;
    final levels = [
      {'id': 'beginner', 'label': 'Beginner (A1-A2 / Band 4–5)', 'desc': 'Foundational words & everyday phrases'},
      {'id': 'intermediate', 'label': 'Intermediate (B1 / Band 5.5–6.5)', 'desc': 'Conversational fluency & core IELTS grammar'},
      {'id': 'advanced', 'label': 'Advanced (B2+ / Band 7–8.5)', 'desc': 'Academic nuance, idioms & timing precision'},
    ];

    return Column(
      children: levels.map((lvl) {
        final isSelected = _selectedLevel == lvl['id'];
        return GestureDetector(
          onTap: () => setState(() => _selectedLevel = lvl['id']!),
          child: Container(
            margin: const EdgeInsets.only(bottom: SpeakabooTheme.spacingSm),
            padding: const EdgeInsets.all(SpeakabooTheme.spacingMd),
            decoration: BoxDecoration(
              color: colors.surface,
              borderRadius: BorderRadius.circular(SpeakabooTheme.radiusMd),
              border: isSelected ? Border.all(color: colors.accent, width: 2) : null,
            ),
            child: Row(
              children: [
                Icon(
                  isSelected ? Icons.check_circle : Icons.radio_button_unchecked,
                  color: isSelected ? colors.accent : colors.textSecondary,
                ),
                const SizedBox(width: SpeakabooTheme.spacingMd),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        lvl['label']!,
                        style: TextStyle(
                          fontSize: SpeakabooTheme.baseFontSize,
                          fontWeight: FontWeight.bold,
                          color: colors.textPrimary,
                        ),
                      ),
                      Text(
                        lvl['desc']!,
                        style: TextStyle(
                          fontSize: SpeakabooTheme.captionSize,
                          color: colors.textSecondary,
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        );
      }).toList(),
    );
  }
}
