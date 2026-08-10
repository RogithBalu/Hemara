import 'package:flutter/material.dart';
import '../models/chat_message.dart';
import '../theme/app_colors.dart';
import '../theme/app_typography.dart';
import 'action_button_pair.dart';
import 'disclaimer_footer.dart';
import 'fund_category_card.dart';
import 'guardrail_banner.dart';
import 'insurance_plan_tile.dart';
import 'reasoning_trace_tile.dart';

class RecommendationCardWidget extends StatelessWidget {
  final ChatMessage message;
  final VoidCallback? onConfirm;
  final VoidCallback? onDecline;

  const RecommendationCardWidget({
    super.key,
    required this.message,
    this.onConfirm,
    this.onDecline,
  });

  @override
  Widget build(BuildContext context) {
    final payload = message.recommendation;
    if (payload == null) return const SizedBox.shrink();

    return Container(
      margin: const EdgeInsets.symmetric(vertical: 8),
      decoration: BoxDecoration(
        color: AppColors.surfaceContainerLowest,
        borderRadius: BorderRadius.circular(8.0),
        border: Border.all(color: AppColors.hairlineBorder, width: 1.0),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Header Bar
          Container(
            width: double.infinity,
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
            decoration: const BoxDecoration(
              color: AppColors.primaryContainerNavy,
              borderRadius: BorderRadius.vertical(top: Radius.circular(7.0)),
            ),
            child: Row(
              children: [
                const Icon(
                  Icons.auto_awesome,
                  color: AppColors.secondaryContainerTeal,
                  size: 18,
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    payload.title,
                    style: AppTypography.headlineSmall.copyWith(
                      color: Colors.white,
                      fontSize: 16,
                    ),
                  ),
                ),
                Container(
                  padding:
                      const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                  decoration: BoxDecoration(
                    color: AppColors.tealTint,
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Text(
                    "Informational",
                    style: AppTypography.labelMedium.copyWith(
                      color: AppColors.onSecondaryContainerTeal,
                      fontSize: 10,
                    ),
                  ),
                ),
              ],
            ),
          ),

          Padding(
            padding: const EdgeInsets.all(16.0),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // Guardrail Alerts
                GuardrailBanner(flags: payload.guardrailFlags),

                // Summary Text
                Text(payload.summaryText, style: AppTypography.bodyMedium),
                const SizedBox(height: 12),

                // SIP Range Box
                if (payload.sipMinAmount != null && payload.sipMaxAmount != null)
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.all(12),
                    margin: const EdgeInsets.only(bottom: 12),
                    decoration: BoxDecoration(
                      color: AppColors.navyTint,
                      borderRadius: BorderRadius.circular(6.0),
                      border: Border.all(color: AppColors.hairlineBorder),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          "INFORMATIONAL SIP RANGE (10%–20%)",
                          style: AppTypography.labelMedium.copyWith(
                            color: AppColors.primaryNavy,
                          ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          "₹${payload.sipMinAmount!.toStringAsFixed(0)} – ₹${payload.sipMaxAmount!.toStringAsFixed(0)} / month",
                          style: AppTypography.headlineMedium.copyWith(
                            color: AppColors.primaryNavy,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          "Illustrative range based on self-reported disposable income. Not a directive recommendation.",
                          style: AppTypography.bodySmall,
                        ),
                      ],
                    ),
                  ),

                // Fund Comparison Section
                if (payload.fundComparisons != null &&
                    payload.fundComparisons!.isNotEmpty) ...[
                  Text(
                    "Mutual Fund Category Comparison (MFapi.in)",
                    style: AppTypography.headlineSmall.copyWith(fontSize: 15),
                  ),
                  const SizedBox(height: 6),
                  ...payload.fundComparisons!.map(
                    (fund) => Padding(
                      padding: const EdgeInsets.only(bottom: 8),
                      child: FundCategoryCard(fund: fund, compact: true),
                    ),
                  ),
                  const SizedBox(height: 4),
                ],

                // Insurance Gap Section
                if (payload.coverageGapLakhs != null) ...[
                  Text(
                    "Health Coverage Gap Estimation",
                    style: AppTypography.headlineSmall.copyWith(fontSize: 15),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    "Estimated Gap: ₹${payload.coverageGapLakhs} Lakhs (Target 10L vs Existing ${payload.existingCoverLakhs}L)",
                    style: AppTypography.bodyMedium,
                  ),
                  const SizedBox(height: 6),
                  if (payload.sampleInsurancePlans != null)
                    ...payload.sampleInsurancePlans!.map(
                      (plan) => InsurancePlanTile(plan: plan),
                    ),
                  const SizedBox(height: 4),
                ],

                // Reasoning Trace collapsible tile
                ReasoningTraceTile(traces: payload.reasoningTraces),

                const SizedBox(height: 12),

                // Confirmation buttons or state
                if (message.confirmationStatus == ConfirmationStatus.pending &&
                    onConfirm != null &&
                    onDecline != null)
                  ActionButtonPair(
                    onConfirm: onConfirm!,
                    onDecline: onDecline!,
                    confirmLabel: "Confirm & Save",
                    declineLabel: "Decline Plan",
                  )
                else if (message.confirmationStatus ==
                    ConfirmationStatus.confirmed)
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.symmetric(vertical: 8),
                    alignment: Alignment.center,
                    decoration: BoxDecoration(
                      color: AppColors.tealTint,
                      borderRadius: BorderRadius.circular(4),
                    ),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        const Icon(Icons.check_circle,
                            color: AppColors.accentTealButton, size: 16),
                        const SizedBox(width: 6),
                        Text(
                          "Confirmed & Logged",
                          style: AppTypography.bodySmall.copyWith(
                            fontWeight: FontWeight.w700,
                            color: AppColors.onSecondaryContainerTeal,
                          ),
                        ),
                      ],
                    ),
                  )
                else if (message.confirmationStatus ==
                    ConfirmationStatus.declined)
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.symmetric(vertical: 8),
                    alignment: Alignment.center,
                    decoration: BoxDecoration(
                      color: AppColors.surfaceContainerHigh,
                      borderRadius: BorderRadius.circular(4),
                    ),
                    child: Text(
                      "Plan Declined",
                      style: AppTypography.bodySmall.copyWith(
                        color: AppColors.onSurfaceVariant,
                      ),
                    ),
                  ),

                const SizedBox(height: 12),

                // Non-advisory Disclaimer Footer
                DisclaimerFooter(text: payload.disclaimerText),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
