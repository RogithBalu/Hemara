import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../models/chat_message.dart';
import '../providers/chat_provider.dart';
import '../services/hemara_api_service.dart';
import '../theme/app_colors.dart';
import '../theme/app_typography.dart';
import '../widgets/coverage_gap_ring.dart';
import '../widgets/disclaimer_footer.dart';
import '../widgets/guardrail_banner.dart';
import '../widgets/insurance_plan_tile.dart';
import '../widgets/reasoning_trace_tile.dart';

/// Standalone health coverage-gap screen. Requests a payload directly from
/// `ChatProvider` (a real `/chat/turn` call). Reasoning trace text comes
/// only from the payload — never a fabricated field the backend can't
/// actually supply (no loan/EMI data exists anywhere in the schema).
class InsuranceAnalysisView extends StatefulWidget {
  final void Function(String presetMessage) onAskHemara;

  const InsuranceAnalysisView({super.key, required this.onAskHemara});

  @override
  State<InsuranceAnalysisView> createState() => _InsuranceAnalysisViewState();
}

class _InsuranceAnalysisViewState extends State<InsuranceAnalysisView> {
  late Future<RecommendationPayload?> _future;

  @override
  void initState() {
    super.initState();
    _load();
  }

  void _load() {
    _future = context.read<ChatProvider>().buildInsuranceGapPayload();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text("Coverage Gap Analysis")),
      body: FutureBuilder<RecommendationPayload?>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState != ConnectionState.done) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError || snapshot.data == null) {
            final message = snapshot.error is HemaraApiException
                ? (snapshot.error as HemaraApiException).message
                : "Couldn't load coverage gap data.";
            return Center(
              child: Padding(
                padding: const EdgeInsets.all(24.0),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Icon(Icons.cloud_off, size: 40, color: AppColors.outline),
                    const SizedBox(height: 12),
                    Text(message, style: AppTypography.bodyMedium, textAlign: TextAlign.center),
                    const SizedBox(height: 16),
                    ElevatedButton(
                      onPressed: () => setState(_load),
                      child: const Text("Retry"),
                    ),
                  ],
                ),
              ),
            );
          }

          final payload = snapshot.data!;
          final existing = payload.existingCoverLakhs ?? 0;
          final gap = payload.coverageGapLakhs ?? 0;
          final target = payload.recommendedCoverLakhs ?? (existing + gap);

          return SingleChildScrollView(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(payload.title, style: AppTypography.headlineMedium),
                const SizedBox(height: 4),
                Text(payload.summaryText, style: AppTypography.bodySmall),
                const SizedBox(height: 20),
                Center(
                  child:
                      CoverageGapRing(existingLakhs: existing, gapLakhs: gap, targetLakhs: target),
                ),
                const SizedBox(height: 20),
                GuardrailBanner(flags: payload.guardrailFlags),
                ReasoningTraceTile(traces: payload.reasoningTraces),
                const SizedBox(height: 16),
                Text("Potential Solutions to Bridge the Gap", style: AppTypography.headlineSmall),
                const SizedBox(height: 8),
                ...?payload.sampleInsurancePlans?.map(
                  (plan) => InsurancePlanTile(
                    plan: plan,
                    onExplore: () => widget.onAskHemara("Tell me more about ${plan.planName}"),
                  ),
                ),
                const SizedBox(height: 8),
                SizedBox(
                  width: double.infinity,
                  child: OutlinedButton(
                    onPressed: () => Navigator.of(context).maybePop(),
                    child: const Text("Not now"),
                  ),
                ),
                const SizedBox(height: 16),
                DisclaimerFooter(text: payload.disclaimerText),
              ],
            ),
          );
        },
      ),
    );
  }
}
