import 'package:flutter/material.dart';
import '../theme/app_colors.dart';
import '../theme/app_typography.dart';

/// Persistent non-advisory legal disclaimer strip required for compliance.
class DisclaimerFooter extends StatelessWidget {
  final String text;

  const DisclaimerFooter({
    super.key,
    this.text =
        "Hemara provides informational, educational output only. It is not a SEBI-registered investment adviser or an IRDAI-licensed insurance intermediary, and nothing shown here is personalized financial advice.",
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
      decoration: BoxDecoration(
        color: AppColors.tealTint,
        borderRadius: BorderRadius.circular(4.0),
        border: Border.all(
          color: AppColors.secondaryContainerTeal.withValues(alpha: 0.5),
          width: 1.0,
        ),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Icon(
            Icons.info_outline,
            size: 16,
            color: AppColors.onSecondaryContainerTeal,
          ),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              text,
              style: AppTypography.disclaimer,
            ),
          ),
        ],
      ),
    );
  }
}
