/// Main application shell with Sticker Pop bottom navigation bar.
///
/// 4 tabs: Today | Journey (the 90-day course) | Practice | Me
/// All tap targets >= 48px.
library;

import 'package:flutter/material.dart';
import '../ui/kit/kit.dart';
import '../features/journey/journey_screen.dart';
import '../features/practice/practice_screen.dart';
import '../features/profile/profile_screen.dart';
import '../features/today/today_screen.dart';

class MainShell extends StatefulWidget {
  const MainShell({super.key});

  @override
  State<MainShell> createState() => _MainShellState();
}

class _MainShellState extends State<MainShell> {
  int _currentIndex = 0;
  int _journeyVisit = 0; // a new key each time the Journey tab opens, so it shows fresh progress

  void _selectTab(int index) {
    if (index == _currentIndex) return;
    setState(() {
      _currentIndex = index;
      if (index == 1) _journeyVisit++;
    });
  }

  @override
  Widget build(BuildContext context) {
    final screens = [
      TodayScreen(onNavigateTab: _selectTab),
      JourneyScreen(key: ValueKey('journey-$_journeyVisit')),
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
            icon: Icons.route_outlined,
            activeIcon: Icons.route_rounded,
            label: 'Journey',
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
