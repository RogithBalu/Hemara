import 'package:flutter/material.dart';
import '../theme/app_colors.dart';
import '../theme/app_typography.dart';

/// Branded launch screen. Auto-advances after a short delay — no data
/// dependency, purely chrome.
class SplashView extends StatefulWidget {
  final VoidCallback onFinished;

  const SplashView({super.key, required this.onFinished});

  @override
  State<SplashView> createState() => _SplashViewState();
}

class _SplashViewState extends State<SplashView> with SingleTickerProviderStateMixin {
  late final AnimationController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 900),
    )..forward();

    Future.delayed(const Duration(milliseconds: 1600), () {
      if (mounted) widget.onFinished();
    });
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.primaryContainerNavy,
      body: Center(
        child: FadeTransition(
          opacity: _controller,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.analytics, color: Colors.white, size: 56),
              const SizedBox(height: 16),
              Text(
                "Hemara",
                style: AppTypography.headlineLarge.copyWith(
                  color: Colors.white,
                  fontSize: 32,
                  letterSpacing: -0.5,
                ),
              ),
              const SizedBox(height: 12),
              SizedBox(
                width: 120,
                child: AnimatedBuilder(
                  animation: _controller,
                  builder: (context, _) => Divider(
                    color: AppColors.accentTealButton,
                    thickness: 2,
                    indent: 60 - (60 * _controller.value),
                    endIndent: 60 - (60 * _controller.value),
                  ),
                ),
              ),
              const SizedBox(height: 32),
              const SizedBox(
                width: 20,
                height: 20,
                child: CircularProgressIndicator(
                  strokeWidth: 2,
                  valueColor: AlwaysStoppedAnimation(Colors.white70),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
