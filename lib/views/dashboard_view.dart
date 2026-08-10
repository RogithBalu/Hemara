import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/chat_provider.dart';
import '../providers/expense_provider.dart';
import '../theme/app_colors.dart';
import '../theme/app_typography.dart';
import '../widgets/disclaimer_footer.dart';
import '../widgets/expense_list_tile.dart';
import '../widgets/guardrail_banner.dart';
import 'fund_comparison_view.dart';
import 'insurance_analysis_view.dart';
import 'log_expense_view.dart';

class DashboardView extends StatelessWidget {
  final VoidCallback onNavigateToChat;
  final void Function(String message) onAskHemara;

  const DashboardView({
    super.key,
    required this.onNavigateToChat,
    required this.onAskHemara,
  });

  @override
  Widget build(BuildContext context) {
    final chatProvider = Provider.of<ChatProvider>(context);
    final profile = chatProvider.userProfile;
    final double disposable = profile.disposableIncome;
    final recentExpenses = Provider.of<ExpenseProvider>(context).expenses.take(5).toList();

    return Scaffold(
      appBar: AppBar(
        title: const Text("Hemara Dashboard"),
        actions: [
          IconButton(
            icon: const Icon(Icons.chat_bubble_outline),
            onPressed: onNavigateToChat,
            tooltip: "Chat Assistant",
          ),
        ],
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text("Financial Intelligence Overview", style: AppTypography.headlineMedium),
            Text(
              "Analytical co-pilot for budget ranges, fund comparison, and health cover gap.",
              style: AppTypography.bodySmall,
            ),
            const SizedBox(height: 16),

            if (profile.emergencyFundAmount < (profile.monthlyExpenses * 3))
              GuardrailBanner(
                flags: [
                  "emergency_fund_below_3_months (Current: ₹${profile.emergencyFundAmount.toStringAsFixed(0)}, Target: ₹${(profile.monthlyExpenses * 3).toStringAsFixed(0)})"
                ],
              ),

            // Hero: disposable income (the one figure the backend actually
            // supports — no "Total Balance"/bank-sync stat exists anywhere).
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                color: AppColors.surfaceContainerHigh,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppColors.hairlineBorder),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text("ESTIMATED MONTHLY DISPOSABLE", style: AppTypography.labelMedium),
                      const Icon(Icons.account_balance_wallet_outlined,
                          color: AppColors.primaryNavy, size: 20),
                    ],
                  ),
                  const SizedBox(height: 6),
                  Text(
                    "₹${disposable.toStringAsFixed(0)}",
                    style: AppTypography.headlineLarge.copyWith(color: AppColors.primaryNavy),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    "Income (₹${profile.monthlySalary.toStringAsFixed(0)}) – Expenses (₹${profile.monthlyExpenses.toStringAsFixed(0)})",
                    style: AppTypography.bodySmall,
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),

            Text("Quick Actions", style: AppTypography.labelMedium),
            const SizedBox(height: 8),
            SizedBox(
              height: 40,
              child: ListView(
                scrollDirection: Axis.horizontal,
                children: [
                  _QuickActionChip(
                    label: "Log Expense",
                    icon: Icons.receipt_long,
                    filled: true,
                    onTap: () => showLogExpenseSheet(context),
                  ),
                  const SizedBox(width: 8),
                  _QuickActionChip(
                    label: "Budget Advice",
                    icon: Icons.lightbulb_outline,
                    onTap: () => onAskHemara("What is my SIP budget?"),
                  ),
                  const SizedBox(width: 8),
                  _QuickActionChip(
                    label: "Compare Funds",
                    icon: Icons.compare_arrows,
                    onTap: () => _pushFundComparison(context),
                  ),
                  const SizedBox(width: 8),
                  _QuickActionChip(
                    label: "Health Cover",
                    icon: Icons.verified_user_outlined,
                    onTap: () => _pushInsuranceAnalysis(context),
                  ),
                  const SizedBox(width: 8),
                  _QuickActionChip(
                    label: "Full Plan",
                    icon: Icons.map_outlined,
                    onTap: () => onAskHemara("Give me a full plan"),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 20),

            Text("Recent Activity", style: AppTypography.labelMedium),
            const SizedBox(height: 4),
            if (recentExpenses.isEmpty)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 12),
                child: Text("No expenses logged yet.", style: AppTypography.bodySmall),
              )
            else
              ...recentExpenses.map((e) => ExpenseListTile(entry: e)),

            const SizedBox(height: 20),
            const DisclaimerFooter(),
          ],
        ),
      ),
    );
  }

  void _pushFundComparison(BuildContext context) {
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => FundComparisonView(
          onAskHemara: (msg) {
            Navigator.of(context).pop();
            onAskHemara(msg);
          },
        ),
      ),
    );
  }

  void _pushInsuranceAnalysis(BuildContext context) {
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => InsuranceAnalysisView(
          onAskHemara: (msg) {
            Navigator.of(context).pop();
            onAskHemara(msg);
          },
        ),
      ),
    );
  }
}

class _QuickActionChip extends StatelessWidget {
  final String label;
  final IconData icon;
  final bool filled;
  final VoidCallback onTap;

  const _QuickActionChip({
    required this.label,
    required this.icon,
    this.filled = false,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return filled
        ? ElevatedButton.icon(
            onPressed: onTap,
            icon: Icon(icon, size: 16),
            label: Text(label),
          )
        : OutlinedButton.icon(
            onPressed: onTap,
            icon: Icon(icon, size: 16),
            label: Text(label),
          );
  }
}
