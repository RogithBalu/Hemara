import 'package:flutter/material.dart';
import '../theme/app_colors.dart';

/// Shared 3-tab shell navigation: Dashboard / Chat / Activity Log.
/// A "Settings" tab was in the original mockups' nav row but no Settings
/// screen has been designed yet — omitted here rather than fabricated.
class AppBottomNav extends StatelessWidget {
  final int currentIndex;
  final ValueChanged<int> onTap;

  const AppBottomNav({super.key, required this.currentIndex, required this.onTap});

  @override
  Widget build(BuildContext context) {
    return BottomNavigationBar(
      currentIndex: currentIndex,
      selectedItemColor: AppColors.accentTealButton,
      unselectedItemColor: AppColors.outline,
      onTap: onTap,
      items: const [
        BottomNavigationBarItem(
          icon: Icon(Icons.dashboard_outlined),
          activeIcon: Icon(Icons.dashboard),
          label: "Dashboard",
        ),
        BottomNavigationBarItem(
          icon: Icon(Icons.chat_bubble_outline),
          activeIcon: Icon(Icons.chat_bubble),
          label: "Agent Chat",
        ),
        BottomNavigationBarItem(
          icon: Icon(Icons.history_outlined),
          activeIcon: Icon(Icons.history),
          label: "Activity Log",
        ),
      ],
    );
  }
}
