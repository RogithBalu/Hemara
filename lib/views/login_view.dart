import 'dart:async';
import 'package:flutter/material.dart';
import '../theme/app_colors.dart';
import '../theme/app_typography.dart';

/// Cosmetic login screen matching the `login_india_with_oauth` mockup.
///
/// The backend has no auth layer at all (user_id is a free-text
/// client-supplied string, no OTP/OAuth/login endpoint exists) — every
/// action here is non-functional-but-navigable: it simply advances the
/// flow forward, it never pretends to verify anything against a server.
/// The OTP step still requires a real 6-digit entry before "Verify" is
/// enabled, so the flow feels complete rather than skipping a step.
class LoginView extends StatefulWidget {
  final VoidCallback onContinue;
  final VoidCallback onGoToSignup;

  const LoginView({super.key, required this.onContinue, required this.onGoToSignup});

  @override
  State<LoginView> createState() => _LoginViewState();
}

enum _LoginStep { mobileEntry, otpEntry }

class _LoginViewState extends State<LoginView> {
  _LoginStep _step = _LoginStep.mobileEntry;
  final _mobileController = TextEditingController();

  @override
  void dispose() {
    _mobileController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.surfaceContainerLow,
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Column(
            children: [
              const SizedBox(height: 24),
              const Icon(Icons.account_balance_wallet, color: AppColors.primaryNavy, size: 40),
              const SizedBox(height: 8),
              Text("Hemara", style: AppTypography.headlineMedium),
              const SizedBox(height: 32),
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(24),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: AppColors.hairlineBorder),
                ),
                child: _step == _LoginStep.mobileEntry ? _mobileEntryCard() : _otpEntryCard(),
              ),
              const SizedBox(height: 24),
              Text(
                "Hemara provides informational output only and is not a registered financial advisor.",
                style: AppTypography.disclaimer,
                textAlign: TextAlign.center,
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _mobileEntryCard() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text("Welcome Back", style: AppTypography.headlineSmall),
        const SizedBox(height: 4),
        Text("Sign in to continue to your dashboard.", style: AppTypography.bodySmall),
        const SizedBox(height: 20),
        Row(
          children: [
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 14),
              decoration: BoxDecoration(
                border: Border.all(color: AppColors.hairlineBorder),
                borderRadius: BorderRadius.circular(4),
              ),
              child: const Text("+91"),
            ),
            const SizedBox(width: 8),
            Expanded(
              child: TextField(
                controller: _mobileController,
                keyboardType: TextInputType.phone,
                maxLength: 10,
                decoration: const InputDecoration(labelText: "Mobile Number", counterText: ""),
              ),
            ),
          ],
        ),
        const SizedBox(height: 14),
        SizedBox(
          width: double.infinity,
          child: ElevatedButton(
            onPressed: _mobileController.text.trim().length >= 10
                ? () => setState(() => _step = _LoginStep.otpEntry)
                : () => setState(() {}),
            child: const Text("Get OTP"),
          ),
        ),
        const SizedBox(height: 20),
        Row(
          children: [
            const Expanded(child: Divider()),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 8),
              child: Text("or", style: AppTypography.bodySmall),
            ),
            const Expanded(child: Divider()),
          ],
        ),
        const SizedBox(height: 16),
        _OAuthButton(
          label: "Continue with Google",
          icon: Icons.g_mobiledata,
          filled: false,
          onTap: widget.onContinue,
        ),
        const SizedBox(height: 10),
        _OAuthButton(
          label: "Continue with Apple",
          icon: Icons.apple,
          filled: true,
          onTap: widget.onContinue,
        ),
        const SizedBox(height: 20),
        const TextField(
          keyboardType: TextInputType.emailAddress,
          decoration: InputDecoration(labelText: "Email Address"),
        ),
        const SizedBox(height: 14),
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            TextButton(onPressed: widget.onContinue, child: const Text("Forgot Password?")),
            TextButton(onPressed: widget.onGoToSignup, child: const Text("Create one")),
          ],
        ),
        const SizedBox(height: 8),
        Row(
          children: [
            const Icon(Icons.lock_outline, size: 14, color: AppColors.onSurfaceVariant),
            const SizedBox(width: 6),
            Expanded(
              child: Text("Secure, 256-bit encrypted connection", style: AppTypography.disclaimer),
            ),
          ],
        ),
      ],
    );
  }

  Widget _otpEntryCard() {
    return _OtpEntry(
      phoneNumber: "+91 ${_mobileController.text.trim()}",
      onBack: () => setState(() => _step = _LoginStep.mobileEntry),
      onVerified: widget.onContinue,
    );
  }
}

class _OtpEntry extends StatefulWidget {
  final String phoneNumber;
  final VoidCallback onBack;
  final VoidCallback onVerified;

  const _OtpEntry({required this.phoneNumber, required this.onBack, required this.onVerified});

  @override
  State<_OtpEntry> createState() => _OtpEntryState();
}

class _OtpEntryState extends State<_OtpEntry> {
  final List<TextEditingController> _digitControllers =
      List.generate(6, (_) => TextEditingController());
  final List<FocusNode> _focusNodes = List.generate(6, (_) => FocusNode());
  int _resendSeconds = 30;
  Timer? _timer;

  @override
  void initState() {
    super.initState();
    _startResendTimer();
  }

  void _startResendTimer() {
    _resendSeconds = 30;
    _timer?.cancel();
    _timer = Timer.periodic(const Duration(seconds: 1), (t) {
      if (_resendSeconds <= 1) {
        t.cancel();
        setState(() => _resendSeconds = 0);
      } else {
        setState(() => _resendSeconds--);
      }
    });
  }

  @override
  void dispose() {
    _timer?.cancel();
    for (final c in _digitControllers) {
      c.dispose();
    }
    for (final f in _focusNodes) {
      f.dispose();
    }
    super.dispose();
  }

  bool get _isComplete => _digitControllers.every((c) => c.text.trim().isNotEmpty);

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            IconButton(
              onPressed: widget.onBack,
              icon: const Icon(Icons.arrow_back),
              padding: EdgeInsets.zero,
              constraints: const BoxConstraints(),
            ),
            const SizedBox(width: 8),
            Text("Enter OTP", style: AppTypography.headlineSmall),
          ],
        ),
        const SizedBox(height: 4),
        Text("A 6-digit code was sent to ${widget.phoneNumber}", style: AppTypography.bodySmall),
        const SizedBox(height: 20),
        Row(
          children: List.generate(6, (i) {
            return Expanded(
              child: Padding(
                padding: EdgeInsets.only(right: i < 5 ? 8.0 : 0),
                child: _digitBox(i),
              ),
            );
          }),
        ),
        const SizedBox(height: 20),
        SizedBox(
          width: double.infinity,
          child: ElevatedButton(
            onPressed: _isComplete ? widget.onVerified : null,
            child: const Text("Verify & Continue"),
          ),
        ),
        const SizedBox(height: 14),
        Center(
          child: _resendSeconds > 0
              ? Text("Resend code in ${_resendSeconds}s", style: AppTypography.bodySmall)
              : TextButton(
                  onPressed: _startResendTimer,
                  child: const Text("Resend OTP"),
                ),
        ),
      ],
    );
  }

  Widget _digitBox(int index) {
    return SizedBox(
      height: 52,
      child: TextField(
        controller: _digitControllers[index],
        focusNode: _focusNodes[index],
        textAlign: TextAlign.center,
        keyboardType: TextInputType.number,
        maxLength: 1,
        style: AppTypography.headlineSmall,
        decoration: const InputDecoration(counterText: ""),
        onChanged: (val) {
          if (val.isNotEmpty && index < 5) {
            _focusNodes[index + 1].requestFocus();
          } else if (val.isEmpty && index > 0) {
            _focusNodes[index - 1].requestFocus();
          }
          setState(() {});
        },
      ),
    );
  }
}

class _OAuthButton extends StatelessWidget {
  final String label;
  final IconData icon;
  final bool filled;
  final VoidCallback onTap;

  const _OAuthButton({
    required this.label,
    required this.icon,
    required this.filled,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: double.infinity,
      child: OutlinedButton.icon(
        onPressed: onTap,
        icon: Icon(icon, color: filled ? Colors.white : AppColors.onSurface),
        label: Text(label),
        style: OutlinedButton.styleFrom(
          backgroundColor: filled ? AppColors.primaryNavy : Colors.white,
          foregroundColor: filled ? Colors.white : AppColors.onSurface,
          side: BorderSide(color: filled ? AppColors.primaryNavy : AppColors.hairlineBorder),
          padding: const EdgeInsets.symmetric(vertical: 12),
        ),
      ),
    );
  }
}
