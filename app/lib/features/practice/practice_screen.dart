/// Practice tab: every skill drill in one plain list.
library;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../core/state/auth_provider.dart';
import '../talk/conversation_provider.dart';
import '../../core/theme/speakaboo_theme.dart';
import '../../ui/kit/kit.dart';
import '../ielts/ielts_book_screen.dart';
import '../ielts/ielts_exams_progress_screen.dart';
import '../ielts/ielts_listening_screen.dart';
import '../ielts/ielts_reading_screen.dart';
import '../ielts/ielts_speaking_screen.dart';
import '../ielts/ielts_writing_screen.dart';
import '../shadowing/shadowing_screen.dart';
import '../talk/talk_screen.dart';
import '../vocabulary/vocabulary_screen.dart';

class _PracticeItem {
  final String title;
  final String subtitle;
  final IconData icon;
  final WidgetBuilder builder;

  const _PracticeItem(this.title, this.subtitle, this.icon, this.builder);
}

class PracticeScreen extends StatelessWidget {
  const PracticeScreen({super.key});

  static final List<_PracticeItem> _skills = [
    _PracticeItem('Speaking', 'Parts 1–3 with a band estimate', Icons.mic_rounded, (_) => const IeltsSpeakingScreen()),
    _PracticeItem('Writing', 'Task 1 and Task 2, marked line by line', Icons.edit_rounded, (_) => const IeltsWritingScreen()),
    _PracticeItem('Listening', '4 parts, 40 questions', Icons.headphones_rounded, (_) => const IeltsListeningScreen()),
    _PracticeItem('Reading', 'Passages with highlights and notes', Icons.menu_book_rounded, (_) => const IeltsReadingScreen()),
  ];

  static final List<_PracticeItem> _more = [
    _PracticeItem('Full mocks', 'Timed tests and your question bank', Icons.timer_rounded, (_) => const IeltsExamsProgressScreen()),
    _PracticeItem('Vocabulary & grammar', 'Word loop, grammar path, lessons', Icons.spellcheck_rounded, (_) => const IeltsBookScreen()),
    _PracticeItem('Words to review', 'Spaced review of your saved words', Icons.style_rounded, (_) => const VocabularyScreen()),
    _PracticeItem('Shadowing', 'Repeat after the model for rhythm', Icons.record_voice_over_rounded, (_) => const ShadowingScreen()),
    _PracticeItem('Free talk', 'Relaxed chat to build fluency', Icons.chat_bubble_rounded, (_) => const _FreeTalkPage()),
  ];

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: DotBackground(
        child: SafeArea(
          child: ListView(
            padding: const EdgeInsets.fromLTRB(
              SpeakabooTheme.screenPadding,
              SpeakabooTheme.spacingMd,
              SpeakabooTheme.screenPadding,
              SpeakabooTheme.spacingXl,
            ),
            children: [
              const StickerHeader(pillText: 'Train a skill', title: 'Practice'),
              const SizedBox(height: SpeakabooTheme.spacingMd),
              _section(context, 'The four skills', _skills),
              const SizedBox(height: SpeakabooTheme.spacingLg),
              _section(context, 'More', _more),
            ],
          ),
        ),
      ),
    );
  }

  Widget _section(BuildContext context, String title, List<_PracticeItem> items) {
    final c = context.colors;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(title, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
        const SizedBox(height: 8),
        for (final item in items)
          Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: StickerCard(
              backgroundColor: c.surface,
              onTap: () => Navigator.push(context, MaterialPageRoute(builder: item.builder)),
              child: Row(
                children: [
                  Icon(item.icon, color: c.orange, size: 26),
                  const SizedBox(width: 14),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(item.title, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16)),
                        const SizedBox(height: 2),
                        Text(item.subtitle, style: TextStyle(color: c.textSecondary, fontSize: 12.5)),
                      ],
                    ),
                  ),
                  const Icon(Icons.chevron_right_rounded),
                ],
              ),
            ),
          ),
      ],
    );
  }
}

/// Free talk used to be a tab; it is now a pushed page with a back button.
class _FreeTalkPage extends StatefulWidget {
  const _FreeTalkPage();

  @override
  State<_FreeTalkPage> createState() => _FreeTalkPageState();
}

class _FreeTalkPageState extends State<_FreeTalkPage> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted) return;
      final conv = context.read<ConversationProvider>();
      if (conv.status == ConversationStatus.error) {
        conv.startFreeTalk(userId: context.read<AuthProvider>().userId);
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Free talk')),
      body: const TalkScreen(),
    );
  }
}
