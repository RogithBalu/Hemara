import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../models/expense_entry.dart';
import '../theme/app_colors.dart';
import '../theme/app_typography.dart';

const List<String> kExpenseCategories = [
  "Groceries",
  "Dining Out",
  "Shopping",
  "Utilities",
  "Travel",
  "Entertainment",
  "Transport",
  "Health",
];

/// The backend stores categories lowercase (its regex parser normalizes
/// with `.lower()`), while the log-expense grid uses Title Case labels —
/// match case-insensitively so real logged expenses get a real icon
/// instead of falling through to the generic default.
IconData expenseCategoryIcon(String category) {
  switch (category.toLowerCase()) {
    case "groceries":
      return Icons.shopping_cart;
    case "dining out":
      return Icons.restaurant;
    case "shopping":
      return Icons.shopping_bag;
    case "utilities":
      return Icons.bolt;
    case "travel":
      return Icons.flight_takeoff;
    case "entertainment":
      return Icons.movie;
    case "transport":
      return Icons.local_taxi;
    case "health":
      return Icons.local_hospital;
    default:
      return Icons.receipt_long;
  }
}

/// A "Recent Activity" row for a single self-reported expense.
class ExpenseListTile extends StatelessWidget {
  final ExpenseEntry entry;

  const ExpenseListTile({super.key, required this.entry});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8),
      child: Row(
        children: [
          Container(
            width: 40,
            height: 40,
            decoration: BoxDecoration(
              color: AppColors.navyTint,
              shape: BoxShape.circle,
            ),
            child: Icon(
              expenseCategoryIcon(entry.category),
              size: 18,
              color: AppColors.primaryNavy,
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  _titleCase(entry.category),
                  style: AppTypography.bodyMedium.copyWith(fontWeight: FontWeight.w600),
                ),
                Text(
                  DateFormat('MMM d, h:mm a').format(entry.createdAt),
                  style: AppTypography.disclaimer,
                ),
              ],
            ),
          ),
          Column(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Text(
                "-₹${entry.amount.toStringAsFixed(0)}",
                style: AppTypography.bodyMedium.copyWith(fontWeight: FontWeight.w700),
              ),
              if (entry.isAnomaly)
                Text(
                  "flagged",
                  style: AppTypography.disclaimer.copyWith(color: AppColors.warningAmber),
                ),
            ],
          ),
        ],
      ),
    );
  }

  String _titleCase(String text) {
    if (text.isEmpty) return text;
    return text.split(' ').map((w) => w.isEmpty ? w : w[0].toUpperCase() + w.substring(1)).join(' ');
  }
}
