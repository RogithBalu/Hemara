import 'package:flutter/material.dart';
import '../models/chat_message.dart';
import '../theme/app_colors.dart';
import '../theme/app_typography.dart';

/// A single sample insurance plan row: name, synthetic-sample badge,
/// insurer/type, premium, and an "Explore" affordance (informational only
/// — never a purchase/apply action).
class InsurancePlanTile extends StatelessWidget {
  final InsurancePlanItem plan;
  final VoidCallback? onExplore;

  const InsurancePlanTile({super.key, required this.plan, this.onExplore});

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: AppColors.hairlineBorder),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  plan.planName,
                  style: AppTypography.bodyMedium.copyWith(fontWeight: FontWeight.w700),
                ),
              ),
              if (plan.isSynthetic)
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                  decoration: BoxDecoration(
                    color: AppColors.surfaceContainerHigh,
                    borderRadius: BorderRadius.circular(10),
                  ),
                  child: Text(
                    "SYNTHETIC SAMPLE PLAN",
                    style: AppTypography.labelMedium.copyWith(fontSize: 9),
                  ),
                ),
            ],
          ),
          const SizedBox(height: 2),
          Text("${plan.insurerName} • ${plan.planType} • ${plan.coverLakhs.toStringAsFixed(0)}L cover",
              style: AppTypography.disclaimer),
          const SizedBox(height: 8),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                "Est. Premium ₹${plan.annualPremium.toStringAsFixed(0)}/yr",
                style: AppTypography.bodyMedium.copyWith(
                  fontWeight: FontWeight.w700,
                  color: AppColors.accentTealButton,
                ),
              ),
              if (onExplore != null)
                TextButton(
                  onPressed: onExplore,
                  style: TextButton.styleFrom(foregroundColor: AppColors.primaryNavy),
                  child: const Text("Explore"),
                ),
            ],
          ),
        ],
      ),
    );
  }
}
