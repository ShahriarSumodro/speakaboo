/// Main application shell with Sticker Pop bottom navigation bar.
///
/// 4 tabs: Today | Learn (the course) | Practice | Me
/// All tap targets >= 48px.
library;

import 'package:flutter/material.dart';
import '../widgets/sticker/sticker.dart';
import 'learn_screen.dart';
import 'practice_screen.dart';
import 'profile_screen.dart';
import 'today_screen.dart';

class MainShell extends StatefulWidget {
  const MainShell({super.key});

  @override
  State<MainShell> createState() => _MainShellState();
}

class _MainShellState extends State<MainShell> {
  int _currentIndex = 0;

  void _selectTab(int index) {
    if (index == _currentIndex) return;
    setState(() => _currentIndex = index);
  }

  @override
  Widget build(BuildContext context) {
    final screens = [
      TodayScreen(onNavigateTab: _selectTab),
      const LearnScreen(),
      const PracticeScreen(),
      const ProfileScreen(),
    ];

    return Scaffold(
      body: IndexedStack(
        index: _currentIndex,
        children: screens,
      ),
      bottomNavigationBar: StickerBottomNav(
        currentIndex: _currentIndex,
        onTap: _selectTab,
        items: const [
          StickerNavItem(
            icon: Icons.today_outlined,
            activeIcon: Icons.today_rounded,
            label: 'Today',
          ),
          StickerNavItem(
            icon: Icons.menu_book_outlined,
            activeIcon: Icons.menu_book_rounded,
            label: 'Learn',
          ),
          StickerNavItem(
            icon: Icons.fitness_center_outlined,
            activeIcon: Icons.fitness_center_rounded,
            label: 'Practice',
          ),
          StickerNavItem(
            icon: Icons.person_outline_rounded,
            activeIcon: Icons.person_rounded,
            label: 'Me',
          ),
        ],
      ),
    );
  }
}
