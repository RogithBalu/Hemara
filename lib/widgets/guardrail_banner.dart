import 'package:flutter/material.dart';
import '../theme/app_colors.dart';
import '../theme/app_typography.dart';

/// Guardrail alert banner matching `DESIGN.md`: Amber Tint background, Warning Amber border.
class GuardrailBanner extends StatelessWidget {
  final List<String> flags;

  const GuardrailBanner({super.key, required this.flags});

  @override
  Widget build(BuildContext context) {
    if (flags.isEmpty) return const SizedBox.shrink();

    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: AppColors.amberTint,
        borderRadius: BorderRadius.circular(8.0),
        border: Border.all(
          color: AppColors.amberBadge,
          width: 1.0,
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              const Icon(
                Icons.warning_amber_rounded,
                size: 20,
                color: AppColors.warningAmber,
              ),
              const SizedBox(width: 8),
              Text(
                "Guardrail Alert",
                style: AppTypography.bodySmall.copyWith(
                  fontWeight: FontWeight.w700,
                  color: AppColors.warningAmber,
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          ...flags.map(
            (flag) => Padding(
              padding: const EdgeInsets.only(left: 28, top: 2),
              child: Text(
                "• $flag",
                style: AppTypography.bodySmall.copyWith(
                  color: AppColors.warningAmber,
                  fontWeight: FontWeight.w500,
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
