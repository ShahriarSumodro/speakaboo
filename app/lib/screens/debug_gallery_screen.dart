/// Debug Gallery showcasing every Speakaboo Sticker Pop Design System component.
library;

import 'package:flutter/material.dart';
import '../theme/speakaboo_theme.dart';
import '../widgets/playful/playful.dart';
import '../widgets/sticker/sticker.dart';

class DebugGalleryScreen extends StatefulWidget {
  final ValueChanged<ThemeMode>? onThemeModeChanged;

  const DebugGalleryScreen({super.key, this.onThemeModeChanged});

  @override
  State<DebugGalleryScreen> createState() => _DebugGalleryScreenState();
}

class _DebugGalleryScreenState extends State<DebugGalleryScreen> {
  CharacterMood _mood = CharacterMood.idle;
  int _navIndex = 0;
  final TextEditingController _inputCtrl = TextEditingController();

  @override
  void dispose() {
    _inputCtrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final c = context.colors;
    final isDark = context.isDarkMode;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Sticker Pop Gallery'),
        actions: [
          IconButton(
            tooltip: isDark ? 'Switch to Light' : 'Switch to Dark',
            icon: Icon(isDark ? Icons.light_mode_rounded : Icons.dark_mode_rounded),
            onPressed: widget.onThemeModeChanged == null
                ? null
                : () => widget.onThemeModeChanged!(
                      isDark ? ThemeMode.light : ThemeMode.dark,
                    ),
          ),
        ],
      ),
      body: DotBackground(
        child: SingleChildScrollView(
          key: const ValueKey('gallery_scroll'),
          padding: const EdgeInsets.all(SpeakabooTheme.screenPadding),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
            StickerHeader(
              title: 'Design System',
              pillText: 'Sticker Pop v4',
              trailing: PillLabel(
                text: isDark ? 'Dark' : 'Light',
                backgroundColor: c.yellow,
                tiltDegrees: 2.0,
              ),
            ),
            const SizedBox(height: SpeakabooTheme.spacingLg),

            const HighlightHeadline(
              prefix: 'Aim for ',
              highlighted: 'Band 8+',
              suffix: ' today',
            ),
            const SizedBox(height: SpeakabooTheme.spacingMd),

            Wrap(
              spacing: SpeakabooTheme.spacingSm,
              runSpacing: SpeakabooTheme.spacingSm,
              children: [
                PillLabel(
                  text: 'Academic & General',
                  icon: Icons.school_rounded,
                  backgroundColor: c.lime,
                  tiltDegrees: -2.0,
                ),
                PillLabel(
                  text: 'Bangla Help On',
                  icon: Icons.translate_rounded,
                  backgroundColor: c.yellow,
                  tiltDegrees: 1.5,
                ),
                PillLabel(
                  text: 'AI Practice Estimate',
                  icon: Icons.auto_awesome_rounded,
                  backgroundColor: c.blue,
                ),
              ],
            ),
            const SizedBox(height: SpeakabooTheme.spacingLg),

            CharacterStage(
              characterId: 'examiner_tariq',
              mood: _mood,
              badgeText: 'Dr. Tariq Rahman • Examiner',
              stickers: [
                StatSticker(
                  label: 'Streak',
                  value: 7,
                  suffix: 'd',
                  icon: Icons.local_fire_department_rounded,
                  backgroundColor: c.yellow,
                  tiltDegrees: -2.5,
                ),
                StatSticker(
                  label: 'Est. Band',
                  value: 7.5,
                  icon: Icons.trending_up_rounded,
                  backgroundColor: c.blue,
                  tiltDegrees: 2.0,
                ),
                StatSticker(
                  label: 'Target',
                  value: 8.0,
                  icon: Icons.flag_rounded,
                  backgroundColor: c.surface,
                  tiltDegrees: -1.5,
                ),
              ],
            ),
            const SizedBox(height: SpeakabooTheme.spacing12),

            Wrap(
              spacing: SpeakabooTheme.spacingSm,
              runSpacing: SpeakabooTheme.spacingSm,
              children: CharacterMood.values.map((m) {
                final selected = m == _mood;
                return GestureDetector(
                  onTap: () => setState(() => _mood = m),
                  child: PillLabel(
                    text: m.name,
                    backgroundColor: selected ? c.orange : c.surface,
                    textColor: selected ? c.onOrange : c.textPrimary,
                  ),
                );
              }).toList(),
            ),
            const SizedBox(height: SpeakabooTheme.spacingLg),

            const TopicTicker(
              items: [
                'IELTS Speaking Part 2',
                'Academic Writing Task 1',
                'True / False / Not Given',
                'Listening Map Labelling',
                'Band 8 Collocations',
              ],
            ),
            const SizedBox(height: SpeakabooTheme.spacingLg),

            PopButton(
              label: 'Start Speaking Practice',
              icon: Icons.mic_rounded,
              variant: PopButtonVariant.orange,
              fullWidth: true,
              onPressed: () {},
            ),
            const SizedBox(height: SpeakabooTheme.spacing12),
            Row(
              children: [
                Expanded(
                  child: PopButton(
                    label: 'Take Mock',
                    icon: Icons.timer_rounded,
                    variant: PopButtonVariant.lime,
                    onPressed: () {},
                  ),
                ),
                const SizedBox(width: SpeakabooTheme.spacing12),
                Expanded(
                  child: PopButton(
                    label: 'Show Sheet',
                    icon: Icons.layers_rounded,
                    variant: PopButtonVariant.blue,
                    onPressed: () {
                      StickerSheet.show<void>(
                        context: context,
                        title: 'Sample Sticker Sheet',
                        child: Text(
                          'Clear, high-contrast sheet for quick feedback.',
                          style: SpeakabooTheme.bodyStyle(color: c.textSecondary),
                        ),
                      );
                    },
                  ),
                ),
              ],
            ),
            const SizedBox(height: SpeakabooTheme.spacing12),
            PopButton(
              label: 'Open Sample Dialog',
              icon: Icons.chat_bubble_outline_rounded,
              variant: PopButtonVariant.yellow,
              fullWidth: true,
              onPressed: () {
                showDialog<void>(
                  context: context,
                  builder: (ctx) => StickerDialog(
                    title: 'Honest Check',
                    message: 'Pronunciation is not scored until a pronunciation provider is connected.',
                    primaryLabel: 'Got it',
                    onPrimary: () => Navigator.of(ctx).pop(),
                    secondaryLabel: 'Close',
                  ),
                );
              },
            ),
            const SizedBox(height: SpeakabooTheme.spacingLg),

            StickerCard(
              backgroundColor: c.surface,
              tiltDegrees: -1.0,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    "Today's Study Progress",
                    style: SpeakabooTheme.displayStyle(
                      color: c.textPrimary,
                      size: SpeakabooTheme.sectionSize,
                    ),
                  ),
                  const SizedBox(height: SpeakabooTheme.spacing12),
                  const StickerProgressBar(
                    progress: 0.65,
                    label: '2 / 3 daily focus tasks done',
                  ),
                ],
              ),
            ),
            const SizedBox(height: SpeakabooTheme.spacingMd),

            StickerInput(
              controller: _inputCtrl,
              hintText: 'Write your IELTS Task 2 thesis sentence...',
              prefixIcon: Icons.edit_note_rounded,
            ),
            const SizedBox(height: SpeakabooTheme.spacingLg),

            const StickerLoadingState(message: 'Loading Band 8+ study plan...'),
            const SizedBox(height: SpeakabooTheme.spacingMd),

            StickerEmptyState(
              title: 'No mistakes saved yet',
              message: 'Finish one practice test to collect review items here.',
              actionLabel: 'Browse Question Bank',
              onAction: () {},
            ),
            const SizedBox(height: SpeakabooTheme.spacingMd),

            StickerErrorState(
              message: 'Could not reach the server. Your progress is saved locally.',
              onRetry: () {},
            ),
            const SizedBox(height: SpeakabooTheme.spacingXl),
          ],
          ),
        ),
      ),
      bottomNavigationBar: StickerBottomNav(
        currentIndex: _navIndex,
        onTap: (i) => setState(() => _navIndex = i),
        items: const [
          StickerNavItem(
            icon: Icons.home_outlined,
            activeIcon: Icons.home_rounded,
            label: 'Home',
          ),
          StickerNavItem(
            icon: Icons.menu_book_outlined,
            activeIcon: Icons.menu_book_rounded,
            label: 'Book',
          ),
          StickerNavItem(
            icon: Icons.assignment_outlined,
            activeIcon: Icons.assignment_rounded,
            label: 'Mocks',
          ),
          StickerNavItem(
            icon: Icons.person_outline_rounded,
            activeIcon: Icons.person_rounded,
            label: 'Profile',
          ),
        ],
      ),
    );
  }
}
