import 'package:flutter/material.dart';
import '../theme/app_colors.dart';

/// Signature Action Pair from `DESIGN.md`: Filled Teal "Confirm" + Outlined Navy "Not now"
class ActionButtonPair extends StatelessWidget {
  final VoidCallback onConfirm;
  final VoidCallback onDecline;
  final String confirmLabel;
  final String declineLabel;

  const ActionButtonPair({
    super.key,
    required this.onConfirm,
    required this.onDecline,
    this.confirmLabel = "Confirm",
    this.declineLabel = "Not now",
  });

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Expanded(
          child: ElevatedButton(
            onPressed: onConfirm,
            style: ElevatedButton.styleFrom(
              backgroundColor: AppColors.accentTealButton,
              foregroundColor: Colors.white,
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 12),
            ),
            child: FittedBox(
              fit: BoxFit.scaleDown,
              child: Text(confirmLabel, maxLines: 1),
            ),
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: OutlinedButton(
            onPressed: onDecline,
            style: OutlinedButton.styleFrom(
              foregroundColor: AppColors.primaryNavy,
              side: const BorderSide(color: AppColors.primaryNavy, width: 1.5),
              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 12),
            ),
            child: FittedBox(
              fit: BoxFit.scaleDown,
              child: Text(declineLabel, maxLines: 1),
            ),
          ),
        ),
      ],
    );
  }
}
