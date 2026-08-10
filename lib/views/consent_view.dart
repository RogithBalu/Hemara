import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:provider/provider.dart';
import '../providers/audit_provider.dart';
import '../providers/chat_provider.dart';
import '../providers/consent_provider.dart';
import '../theme/app_colors.dart';
import '../theme/app_typography.dart';
import '../widgets/info_disclosure_tile.dart';

/// Standalone consent disclosure screen, split out of the old merged
/// onboarding form. Fetches the real notice text and policy version from
/// the backend (`GET /users/{id}/consent`) rather than hardcoding them, so
/// it can never drift out of sync with what the app actually enforces.
class ConsentView extends StatefulWidget {
  final VoidCallback onAccepted;

  const ConsentView({super.key, required this.onAccepted});

  @override
  State<ConsentView> createState() => _ConsentViewState();
}

class _ConsentViewState extends State<ConsentView> {
  bool _accepting = false;

  String get _userId => context.read<ChatProvider>().userProfile.userId;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<ConsentProvider>().checkStatus(_userId);
    });
  }

  Future<void> _accept(ConsentProvider consentProvider) async {
    setState(() => _accepting = true);
    final ok = await consentProvider.acceptConsent(_userId);
    if (!mounted) return;
    setState(() => _accepting = false);
    if (ok) {
      context.read<AuditProvider>().logConsentGranted(consentProvider.policyVersion);
      widget.onAccepted();
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(consentProvider.errorMessage ?? "Couldn't record consent.")),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final consentProvider = context.watch<ConsentProvider>();

    return Scaffold(
      backgroundColor: AppColors.surfaceContainerLow,
      body: SafeArea(
        child: consentProvider.isLoading && consentProvider.noticeText.isEmpty
            ? const Center(child: CircularProgressIndicator())
            : consentProvider.errorMessage != null && consentProvider.noticeText.isEmpty
                ? _errorState(consentProvider)
                : _content(consentProvider),
      ),
    );
  }

  Widget _errorState(ConsentProvider consentProvider) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24.0),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.cloud_off, size: 40, color: AppColors.outline),
            const SizedBox(height: 12),
            Text(
              consentProvider.errorMessage ?? "Couldn't reach the Hemara backend.",
              style: AppTypography.bodyMedium,
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 16),
            ElevatedButton(
              onPressed: () => consentProvider.checkStatus(_userId),
              child: const Text("Retry"),
            ),
          ],
        ),
      ),
    );
  }

  Widget _content(ConsentProvider consentProvider) {
    final paragraphs = consentProvider.noticeText.split("\n\n").where((p) => p.trim().isNotEmpty).toList();

    return SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          const Icon(Icons.account_balance_wallet, color: AppColors.primaryNavy, size: 36),
          const SizedBox(height: 8),
          Text("Hemara", style: AppTypography.headlineMedium),
          const SizedBox(height: 24),
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(20),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: AppColors.hairlineBorder),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text("Before we begin", style: AppTypography.headlineSmall),
                const SizedBox(height: 16),
                _point(
                  Icons.visibility_outlined,
                  "Data Collection",
                  "We collect income brackets, expenses, and health cover details you choose to share — never bank credentials or payment details.",
                ),
                const SizedBox(height: 14),
                _point(
                  Icons.lock_outline,
                  "Security & Privacy",
                  "Exact salary and health figures never leave this device toward any external AI model. Only brackets and category totals are sent.",
                ),
                const SizedBox(height: 14),
                _point(
                  Icons.manage_accounts_outlined,
                  "Your Control",
                  "Nothing is finalized without your explicit confirmation. You can decline any recommendation at any time.",
                ),
                const SizedBox(height: 16),
                InfoDisclosureTile(
                  title: "Read the full notice",
                  points: paragraphs,
                ),
                const SizedBox(height: 20),
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton.icon(
                    onPressed: _accepting ? null : () => _accept(consentProvider),
                    icon: _accepting
                        ? const SizedBox(
                            width: 16,
                            height: 16,
                            child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                          )
                        : const Icon(Icons.arrow_forward, size: 18),
                    label: const Text("I Understand and Accept"),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          Text(
            "Policy version ${consentProvider.policyVersion} • ${DateFormat('MMMM yyyy').format(DateTime.now())}",
            style: AppTypography.disclaimer,
          ),
        ],
      ),
    );
  }

  Widget _point(IconData icon, String title, String body) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, size: 20, color: AppColors.accentTealButton),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(title, style: AppTypography.bodyMedium.copyWith(fontWeight: FontWeight.w700)),
              const SizedBox(height: 2),
              Text(body, style: AppTypography.bodySmall),
            ],
          ),
        ),
      ],
    );
  }
}
