/// Speakaboo Sticker Pop Home Screen
///
/// Neo-brutalist warm hub built strictly with Sticker Pop tokens & kit:
/// - DotBackground
/// - StickerHeader + IELTS track & Bangla help PillLabels
/// - HighlightHeadline with one orange underlined word
/// - Dual PopButtons (Start Speaking + Today's Study Plan)
/// - Lime CharacterStage with real StatStickers (Streak, XP, Target Band)
/// - High-contrast TopicTicker
/// - Today's Study Plan StickerCard + StickerProgressBar
/// - 2x2 Practice Modes (Speaking, Role-Play, Topics, Shadowing)
/// - Honest Companion strip with StickerLoadingState / StickerEmptyState
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../models/character.dart';
import '../models/learning_models.dart';
import '../providers/auth_provider.dart';
import '../providers/conversation_provider.dart';
import '../services/api_service.dart';
import '../theme/speakaboo_theme.dart';
import '../widgets/playful/playful.dart';
import '../widgets/sticker/sticker.dart';
import 'character_detail_screen.dart';
import 'characters_screen.dart';
import 'ielts_book_screen.dart';
import 'ielts_exams_progress_screen.dart';
import 'ielts_listening_screen.dart';
import 'ielts_reading_screen.dart';
import 'ielts_speaking_screen.dart';
import 'ielts_writing_screen.dart';
import 'onboarding_screen.dart';
import 'scenarios_screen.dart';
import 'settings_screen.dart';
import 'shadowing_screen.dart';
import 'topics_screen.dart';

class HomeScreen extends StatefulWidget {
  final ValueChanged<int>? onNavigateTab;

  const HomeScreen({super.key, this.onNavigateTab});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  LearningProgress? _progress;
  List<Mission> _missions = const [];
  List<Character> _characters = const [];
  bool _loading = true;
  CharacterMood _heroMood = CharacterMood.idle;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _loadData());
  }

  Future<void> _loadData() async {
    if (!mounted) return;
    final api = context.read<ApiService>();
    final auth = context.read<AuthProvider>();
    try {
      final results = await Future.wait<Object>([
        api.getProgress(auth.userId).catchError(
              (_) => LearningProgress(
                userId: auth.userId,
                level: 'beginner',
                xp: 0,
                totalWordsSpoken: 0,
                streakDays: 0,
                weeklyMinutes: 0.0,
                accuracyScore: 0.0,
              ),
            ),
        api.getMissions(auth.userId).catchError(
              (_) => MissionsResponse(
                date: '',
                missions: const [],
                streak: 0,
                freezes: 0,
              ),
            ),
        api.getCharacters().catchError((_) => <Character>[]),
      ]);

      if (!mounted) return;
      setState(() {
        _progress = results[0] as LearningProgress;
        _missions = (results[1] as MissionsResponse).missions;
        _characters = results[2] as List<Character>;
        _loading = false;
      });
    } catch (e) {
      debugPrint('[HomeScreen] load error: $e');
      if (mounted) {
        setState(() => _loading = false);
      }
    }
  }

  String _activeCharacterName() {
    final conv = context.read<ConversationProvider>();
    final activeId = conv.currentCharacterId ?? 'examiner_tariq';
    for (final ch in _characters) {
      if (ch.id == activeId) return ch.name;
    }
    if (activeId == 'professor_anika') return 'Professor Anika';
    if (activeId == 'dhaka_detective') return 'Detective Kabir';
    return 'Dr. Tariq Rahman';
  }

  void _cycleMood() {
    const moods = [
      CharacterMood.idle,
      CharacterMood.encouraging,
      CharacterMood.celebrating,
      CharacterMood.thinking,
    ];
    final nextIdx = (moods.indexOf(_heroMood) + 1) % moods.length;
    setState(() => _heroMood = moods[nextIdx]);
  }

  void _openDiagnosticAndPlan() {
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => OnboardingScreen(
          onFinish: () {
            Navigator.pop(context);
            _loadData();
          },
        ),
      ),
    );
  }

  void _openFreeTalk() {
    final conv = context.read<ConversationProvider>();
    final auth = context.read<AuthProvider>();
    if (conv.scenarioId != null ||
        conv.topicId != null ||
        conv.status == ConversationStatus.error) {
      conv.startFreeTalk(userId: auth.userId);
    }
    widget.onNavigateTab?.call(2); // Talk tab
  }

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final auth = context.watch<AuthProvider>();
    final conv = context.watch<ConversationProvider>();
    final profile = auth.profile;

    final name = profile?.displayName ?? 'Learner';
    final isGeneral = (profile?.examType ?? '').toLowerCase().contains('general');
    final trackLabel = isGeneral ? 'IELTS General' : 'IELTS Academic';
    final banglaOn = profile?.banglaHelpEnabled ?? true;
    final targetBand = profile?.targetBand ?? 8.0;
    final targetText = targetBand.toStringAsFixed(1);

    final activeMission = _missions.isNotEmpty ? _missions.first : null;
    final missionProgress = activeMission == null
        ? 0.0
        : (activeMission.progress / (activeMission.target == 0 ? 1 : activeMission.target))
            .clamp(0.0, 1.0);

    return Scaffold(
      body: DotBackground(
        child: SafeArea(
          child: RefreshIndicator(
            onRefresh: _loadData,
            color: c.orange,
            child: ListView(
              padding: const EdgeInsets.fromLTRB(
                SpeakabooTheme.screenPadding,
                SpeakabooTheme.spacingMd,
                SpeakabooTheme.screenPadding,
                SpeakabooTheme.spacingXl,
              ),
              children: [
                // 1. Header + Settings button
                StickerHeader(
                  pillText: 'Hello, $name',
                  title: 'IELTS & Fluency Hub',
                  trailing: InkWell(
                    onTap: () {
                      Navigator.push(
                        context,
                        MaterialPageRoute(builder: (_) => const SettingsScreen()),
                      );
                    },
                    borderRadius: BorderRadius.circular(SpeakabooTheme.radiusFull),
                    child: Semantics(
                      button: true,
                      label: 'Settings',
                      child: Container(
                        width: SpeakabooTheme.minTapTarget,
                        height: SpeakabooTheme.minTapTarget,
                        decoration: BoxDecoration(
                          color: c.surface,
                          shape: BoxShape.circle,
                          border: Border.all(
                            color: c.outline,
                            width: SpeakabooTheme.outlineWidth,
                          ),
                          boxShadow: [
                            BoxShadow(
                              color: c.shadow,
                              offset: const Offset(3, 4),
                              blurRadius: 0,
                            ),
                          ],
                        ),
                        child: Icon(Icons.settings_rounded, color: c.textPrimary),
                      ),
                    ),
                  ),
                ),
                const SizedBox(height: SpeakabooTheme.spacing12),

                // 2. Exam track + Bangla help pills
                Wrap(
                  spacing: SpeakabooTheme.spacingSm,
                  runSpacing: SpeakabooTheme.spacingSm,
                  children: [
                    PillLabel(
                      text: trackLabel,
                      icon: Icons.school_rounded,
                      backgroundColor: c.yellow,
                      tiltDegrees: -1.5,
                    ),
                    PillLabel(
                      text: banglaOn ? 'Bangla Help: ON' : 'English Only',
                      icon: Icons.translate_rounded,
                      backgroundColor: banglaOn ? c.blue : c.surface,
                      textColor: banglaOn ? c.onAccent : c.textPrimary,
                      tiltDegrees: 1.5,
                    ),
                    InkWell(
                      onTap: _openDiagnosticAndPlan,
                      borderRadius: BorderRadius.circular(SpeakabooTheme.radiusFull),
                      child: PillLabel(
                        text: '4-Skill Diagnostic',
                        icon: Icons.assessment_rounded,
                        backgroundColor: c.lime,
                        tiltDegrees: -1.0,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: SpeakabooTheme.spacingMd),

                // 3. Giant friendly headline with one orange underlined word
                HighlightHeadline(
                  prefix: 'Build ',
                  highlighted: 'Band $targetText',
                  suffix: ' fluency step by step',
                ),
                const SizedBox(height: SpeakabooTheme.spacingSm),
                Text(
                  'Honest practice feedback at your own pace. XP tracks your effort; band estimates track your skill.',
                  style: SpeakabooTheme.bodyStyle(color: c.textSecondary),
                ),
                const SizedBox(height: SpeakabooTheme.spacingLg),

                // 4. Dual stacked CTA PopButtons
                PopButton(
                  label: 'Start Speaking',
                  icon: Icons.mic_rounded,
                  variant: PopButtonVariant.orange,
                  fullWidth: true,
                  onPressed: _openFreeTalk,
                ),
                const SizedBox(height: SpeakabooTheme.spacing12),
                PopButton(
                  label: "Today's Study Plan",
                  icon: Icons.bolt_rounded,
                  variant: PopButtonVariant.lime,
                  fullWidth: true,
                  onPressed: _openDiagnosticAndPlan,
                ),
                const SizedBox(height: SpeakabooTheme.spacingLg),

                // 5. Lime CharacterStage + real StatStickers
                CharacterStage(
                  characterId: conv.currentCharacterId ?? 'examiner_tariq',
                  mood: _heroMood,
                  characterSize: 108,
                  badgeText: '${_activeCharacterName()} • AI Partner',
                  onCharacterTap: _cycleMood,
                  stickers: [
                    StatSticker(
                      label: 'Streak',
                      value: _progress?.streakDays ?? 0,
                      suffix: 'd',
                      icon: Icons.local_fire_department_rounded,
                      backgroundColor: c.yellow,
                      tiltDegrees: -2.5,
                    ),
                    StatSticker(
                      label: 'XP Effort',
                      value: _progress?.xp ?? 0,
                      icon: Icons.star_rounded,
                      backgroundColor: c.surface,
                      tiltDegrees: 1.5,
                    ),
                    StatSticker(
                      label: 'Target Band',
                      value: targetBand,
                      icon: Icons.flag_rounded,
                      backgroundColor: c.blue,
                      tiltDegrees: -1.5,
                    ),
                  ],
                ),
                const SizedBox(height: SpeakabooTheme.spacingLg),

                // 6. Black-band TopicTicker
                TopicTicker(
                  items: const [
                    'Speaking Parts 1, 2 & 3',
                    'Cue Card 2-Min Practice',
                    'Daily Dhaka Role-Play',
                    'Echo & Shadowing Drill',
                    'Fluency Without Pressure',
                  ],
                  onItemTap: (_) {
                    Navigator.push(
                      context,
                      MaterialPageRoute(builder: (_) => const TopicsScreen()),
                    );
                  },
                ),
                const SizedBox(height: SpeakabooTheme.spacingLg),

                // 7. Today's Mission StickerCard
                StickerCard(
                  backgroundColor: c.surface,
                  onTap: () => widget.onNavigateTab?.call(1), // Learn tab
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          PillLabel(
                            text: "TODAY'S FOCUS",
                            backgroundColor: c.yellow,
                            tiltDegrees: -1.0,
                          ),
                          const Spacer(),
                          PillLabel(
                            text: '+${activeMission?.xpReward ?? 30} XP',
                            backgroundColor: c.lime,
                          ),
                        ],
                      ),
                      const SizedBox(height: SpeakabooTheme.spacing12),
                      Text(
                        activeMission?.title ?? 'Complete 1 speaking session today',
                        style: SpeakabooTheme.displayStyle(
                          color: c.textPrimary,
                          size: SpeakabooTheme.subheadingSize,
                        ),
                      ),
                      const SizedBox(height: SpeakabooTheme.spacing12),
                      StickerProgressBar(
                        progress: missionProgress,
                        label: activeMission != null
                            ? '${activeMission.progress} / ${activeMission.target} completed'
                            : 'Tap to view study goals',
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: SpeakabooTheme.spacingLg),

                // 7B. IELTS 4-Skill Studio, Book & Full Mocks (Live 1-Tap Access)
                Text(
                  'IELTS 4-Skill Studio & Book',
                  style: SpeakabooTheme.displayStyle(
                    color: c.textPrimary,
                    size: SpeakabooTheme.sectionSize,
                  ),
                ),
                const SizedBox(height: SpeakabooTheme.spacing12),
                GridView.count(
                  crossAxisCount: 2,
                  mainAxisSpacing: SpeakabooTheme.spacing12,
                  crossAxisSpacing: SpeakabooTheme.spacing12,
                  childAspectRatio: 1.55,
                  shrinkWrap: true,
                  physics: const NeverScrollableScrollPhysics(),
                  children: [
                    _PracticeModeStickerCard(
                      icon: Icons.record_voice_over_rounded,
                      title: 'IELTS Speaking',
                      subtitle: 'Parts 1–3 & Mock',
                      backgroundColor: c.pastelPink,
                      tiltDegrees: -1.0,
                      onTap: () => Navigator.push(
                        context,
                        MaterialPageRoute(builder: (_) => const IeltsSpeakingScreen()),
                      ),
                    ),
                    _PracticeModeStickerCard(
                      icon: Icons.edit_note_rounded,
                      title: 'IELTS Writing',
                      subtitle: 'Task 1 & 2 • Band 8',
                      backgroundColor: c.pastelYellow,
                      tiltDegrees: 1.0,
                      onTap: () => Navigator.push(
                        context,
                        MaterialPageRoute(builder: (_) => const IeltsWritingScreen()),
                      ),
                    ),
                    _PracticeModeStickerCard(
                      icon: Icons.headphones_rounded,
                      title: 'IELTS Listening',
                      subtitle: '4 Parts • 40 Qs',
                      backgroundColor: c.pastelSky,
                      tiltDegrees: 0.8,
                      onTap: () => Navigator.push(
                        context,
                        MaterialPageRoute(builder: (_) => const IeltsListeningScreen()),
                      ),
                    ),
                    _PracticeModeStickerCard(
                      icon: Icons.menu_book_rounded,
                      title: 'IELTS Reading',
                      subtitle: '40 Qs • Highlights',
                      backgroundColor: c.pastelMint,
                      tiltDegrees: -0.8,
                      onTap: () => Navigator.push(
                        context,
                        MaterialPageRoute(builder: (_) => const IeltsReadingScreen()),
                      ),
                    ),
                    _PracticeModeStickerCard(
                      icon: Icons.auto_stories_rounded,
                      title: 'IELTS Book',
                      subtitle: 'Lessons & Vocab',
                      backgroundColor: c.pastelYellow,
                      tiltDegrees: -1.0,
                      onTap: () => Navigator.push(
                        context,
                        MaterialPageRoute(builder: (_) => const IeltsBookScreen()),
                      ),
                    ),
                    _PracticeModeStickerCard(
                      icon: Icons.fact_check_rounded,
                      title: 'Full Mocks',
                      subtitle: '4+4 Tests & Bank',
                      backgroundColor: c.pastelMint,
                      tiltDegrees: 1.0,
                      onTap: () => Navigator.push(
                        context,
                        MaterialPageRoute(builder: (_) => const IeltsExamsProgressScreen()),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: SpeakabooTheme.spacingLg),

                // 8. Ways to Practise (2x2 tactile StickerCards — 100% live routes)
                Text(
                  'Practice Modes',
                  style: SpeakabooTheme.displayStyle(
                    color: c.textPrimary,
                    size: SpeakabooTheme.sectionSize,
                  ),
                ),
                const SizedBox(height: SpeakabooTheme.spacing12),
                GridView.count(
                  crossAxisCount: 2,
                  mainAxisSpacing: SpeakabooTheme.spacing12,
                  crossAxisSpacing: SpeakabooTheme.spacing12,
                  childAspectRatio: 1.55,
                  shrinkWrap: true,
                  physics: const NeverScrollableScrollPhysics(),
                  children: [
                    _PracticeModeStickerCard(
                      icon: Icons.chat_bubble_rounded,
                      title: 'Free Talk',
                      subtitle: 'Natural fluency',
                      backgroundColor: c.pastelPink,
                      tiltDegrees: -1.2,
                      onTap: _openFreeTalk,
                    ),
                    _PracticeModeStickerCard(
                      icon: Icons.theater_comedy_rounded,
                      title: 'Scenarios',
                      subtitle: 'Real-life roles',
                      backgroundColor: c.pastelYellow,
                      tiltDegrees: 1.2,
                      onTap: () => Navigator.push(
                        context,
                        MaterialPageRoute(builder: (_) => const ScenariosScreen()),
                      ),
                    ),
                    _PracticeModeStickerCard(
                      icon: Icons.explore_rounded,
                      title: 'Topics',
                      subtitle: 'IELTS themes',
                      backgroundColor: c.pastelMint,
                      tiltDegrees: 1.0,
                      onTap: () => Navigator.push(
                        context,
                        MaterialPageRoute(builder: (_) => const TopicsScreen()),
                      ),
                    ),
                    _PracticeModeStickerCard(
                      icon: Icons.record_voice_over_rounded,
                      title: 'Shadowing',
                      subtitle: 'Stress & rhythm',
                      backgroundColor: c.pastelSky,
                      tiltDegrees: -1.0,
                      onTap: () => Navigator.push(
                        context,
                        MaterialPageRoute(builder: (_) => const ShadowingScreen()),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: SpeakabooTheme.spacingLg),

                // 9. Characters strip (loading / designed empty / horizontal cards)
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      'Study Partners',
                      style: SpeakabooTheme.displayStyle(
                        color: c.textPrimary,
                        size: SpeakabooTheme.sectionSize,
                      ),
                    ),
                    TextButton(
                      onPressed: () => Navigator.push(
                        context,
                        MaterialPageRoute(builder: (_) => const CharactersScreen()),
                      ),
                      child: Text(
                        'See all',
                        style: SpeakabooTheme.bodyStyle(
                          color: c.orange,
                          weight: FontWeight.w800,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: SpeakabooTheme.spacingSm),
                if (_loading)
                  const StickerLoadingState(message: 'Calling your study partners...')
                else if (_characters.isEmpty)
                  StickerEmptyState(
                    title: 'Partners are ready when online',
                    message: 'Connect to the backend or start speaking right away.',
                    actionLabel: 'Start Speaking',
                    onAction: _openFreeTalk,
                  )
                else
                  SizedBox(
                    height: 192,
                    child: ListView.separated(
                      scrollDirection: Axis.horizontal,
                      itemCount: _characters.length,
                      separatorBuilder: (_, _) => const SizedBox(width: SpeakabooTheme.spacing12),
                      itemBuilder: (context, index) {
                        final ch = _characters[index];
                        final washes = [c.pastelMint, c.pastelSky, c.pastelYellow];
                        return SizedBox(
                          width: 162,
                          child: StickerCard(
                            backgroundColor: washes[index % washes.length],
                            padding: const EdgeInsets.all(SpeakabooTheme.spacing12),
                            onTap: () {
                              Navigator.push(
                                context,
                                MaterialPageRoute(
                                  builder: (_) => CharacterDetailScreen(character: ch),
                                ),
                              );
                            },
                            child: Column(
                              mainAxisAlignment: MainAxisAlignment.center,
                              children: [
                                PlayfulCharacter(
                                  characterId: ch.id,
                                  mood: CharacterMood.idle,
                                  size: 74,
                                ),
                                const SizedBox(height: SpeakabooTheme.spacingSm),
                                Text(
                                  ch.name,
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                  style: SpeakabooTheme.displayStyle(
                                    color: c.textPrimary,
                                    size: SpeakabooTheme.baseFontSize,
                                  ),
                                ),
                                const SizedBox(height: 2),
                                PillLabel(
                                  text: ch.isFree ? ch.role : '${ch.priceBdt} BDT',
                                  backgroundColor: c.surface,
                                  textColor: c.textPrimary,
                                ),
                              ],
                            ),
                          ),
                        );
                      },
                    ),
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _PracticeModeStickerCard extends StatelessWidget {
  final IconData icon;
  final String title;
  final String subtitle;
  final Color backgroundColor;
  final double tiltDegrees;
  final VoidCallback onTap;

  const _PracticeModeStickerCard({
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.backgroundColor,
    required this.tiltDegrees,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    return StickerCard(
      backgroundColor: backgroundColor,
      tiltDegrees: tiltDegrees,
      padding: const EdgeInsets.all(SpeakabooTheme.spacing12),
      onTap: onTap,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Container(
            width: 36,
            height: 36,
            decoration: BoxDecoration(
              color: c.surface,
              shape: BoxShape.circle,
              border: Border.all(color: c.outline, width: SpeakabooTheme.outlineWidth),
            ),
            child: Icon(icon, size: 19, color: c.textPrimary),
          ),
          const Spacer(),
          Text(
            title,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: SpeakabooTheme.displayStyle(
              color: c.textPrimary,
              size: SpeakabooTheme.subheadingSize,
            ),
          ),
          Text(
            subtitle,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: SpeakabooTheme.bodyStyle(
              color: c.textSecondary,
              size: SpeakabooTheme.labelSize,
            ),
          ),
        ],
      ),
    );
  }
}
