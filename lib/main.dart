import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'providers/audit_provider.dart';
import 'providers/chat_provider.dart';
import 'providers/consent_provider.dart';
import 'providers/expense_provider.dart';
import 'services/hemara_api_service.dart';
import 'theme/app_theme.dart';
import 'views/chat_view.dart';
import 'views/consent_view.dart';
import 'views/dashboard_view.dart';
import 'views/login_view.dart';
import 'views/profile_setup_view.dart';
import 'views/signup_view.dart';
import 'views/splash_view.dart';
import 'views/transparency_log_view.dart';
import 'widgets/app_bottom_nav.dart';

void main() {
  runApp(const HemaraApp());
}

class HemaraApp extends StatelessWidget {
  const HemaraApp({super.key});

  @override
  Widget build(BuildContext context) {
    // Base URL assumes `adb reverse tcp:8731 tcp:8731` for a USB-connected
    // physical device — see HemaraApiService's doc comment.
    final apiService = HemaraApiService();

    return MultiProvider(
      providers: [
        Provider<HemaraApiService>.value(value: apiService),
        ChangeNotifierProvider(create: (_) => ConsentProvider(apiService: apiService)),
        ChangeNotifierProvider(create: (_) => ChatProvider(apiService: apiService)),
        ChangeNotifierProvider(create: (_) => AuditProvider(apiService: apiService)),
        ChangeNotifierProvider(create: (_) => ExpenseProvider(apiService: apiService)),
      ],
      child: MaterialApp(
        title: 'Hemara Financial Intelligence',
        debugShowCheckedModeBanner: false,
        theme: AppTheme.lightTheme,
        home: const AppRootNavigation(),
      ),
    );
  }
}

/// Pre-auth-through-shell flow. No persistence layer exists yet (matches
/// the app's pre-existing behavior), so this always restarts at splash on
/// a cold start — that's a known characteristic, not a regression.
enum AppFlowStage { splash, login, signup, consent, profileSetup, mainShell }

class AppRootNavigation extends StatefulWidget {
  const AppRootNavigation({super.key});

  @override
  State<AppRootNavigation> createState() => _AppRootNavigationState();
}

class _AppRootNavigationState extends State<AppRootNavigation> {
  AppFlowStage _stage = AppFlowStage.splash;

  void _goTo(AppFlowStage stage) => setState(() => _stage = stage);

  @override
  Widget build(BuildContext context) {
    switch (_stage) {
      case AppFlowStage.splash:
        return SplashView(onFinished: () => _goTo(AppFlowStage.login));
      case AppFlowStage.login:
        return LoginView(
          onContinue: () => _goTo(AppFlowStage.consent),
          onGoToSignup: () => _goTo(AppFlowStage.signup),
        );
      case AppFlowStage.signup:
        return SignupView(
          onContinue: () => _goTo(AppFlowStage.consent),
          onGoToLogin: () => _goTo(AppFlowStage.login),
        );
      case AppFlowStage.consent:
        return ConsentView(onAccepted: () => _goTo(AppFlowStage.profileSetup));
      case AppFlowStage.profileSetup:
        return ProfileSetupView(
          onComplete: () => _goTo(AppFlowStage.mainShell),
          onBack: () => _goTo(AppFlowStage.consent),
        );
      case AppFlowStage.mainShell:
        return const MainShell();
    }
  }
}

class MainShell extends StatefulWidget {
  const MainShell({super.key});

  @override
  State<MainShell> createState() => _MainShellState();
}

class _MainShellState extends State<MainShell> {
  int _currentIndex = 0;
  final GlobalKey<ChatViewState> _chatKey = GlobalKey<ChatViewState>();

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final userId = context.read<ChatProvider>().userProfile.userId;
      context.read<ExpenseProvider>().refresh(userId);
    });
  }

  void _askHemara(String message) {
    setState(() => _currentIndex = 1);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _chatKey.currentState?.sendPresetMessage(message);
    });
  }

  @override
  Widget build(BuildContext context) {
    final pages = [
      DashboardView(
        onNavigateToChat: () => setState(() => _currentIndex = 1),
        onAskHemara: _askHemara,
      ),
      ChatView(key: _chatKey),
      const TransparencyLogView(),
    ];

    return Scaffold(
      body: IndexedStack(index: _currentIndex, children: pages),
      bottomNavigationBar: AppBottomNav(
        currentIndex: _currentIndex,
        onTap: (index) => setState(() => _currentIndex = index),
      ),
    );
  }
}
