import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/chat_provider.dart';
import '../providers/expense_provider.dart';
import '../services/hemara_api_service.dart';
import '../theme/app_colors.dart';
import '../theme/app_typography.dart';
import '../widgets/expense_list_tile.dart';
import '../widgets/guardrail_banner.dart';

/// Shows the expense-entry flow as a bottom sheet over the current screen,
/// matching the `log_expense_india` mockup's modal-over-dimmed-dashboard
/// chrome (rather than a full pushed page as before).
Future<void> showLogExpenseSheet(BuildContext context) {
  return showModalBottomSheet(
    context: context,
    isScrollControlled: true,
    backgroundColor: Colors.transparent,
    builder: (_) => const LogExpenseSheet(),
  );
}

class LogExpenseSheet extends StatefulWidget {
  const LogExpenseSheet({super.key});

  @override
  State<LogExpenseSheet> createState() => _LogExpenseSheetState();
}

class _LogExpenseSheetState extends State<LogExpenseSheet> {
  final _amountController = TextEditingController();
  final _noteController = TextEditingController();
  String _category = kExpenseCategories.first;
  double _amount = 0.0;
  bool _isSaving = false;

  bool get _wouldFlagAnomaly {
    if (_amount <= 0) return false;
    return context.read<ExpenseProvider>().previewAnomaly(_category, _amount);
  }

  @override
  void dispose() {
    _amountController.dispose();
    _noteController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final mean = context.watch<ExpenseProvider>().categoryMean(_category);
    final flagged = _wouldFlagAnomaly;

    return Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.of(context).viewInsets.bottom),
      child: Container(
        decoration: const BoxDecoration(
          color: AppColors.surfaceContainerLowest,
          borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
        ),
        padding: const EdgeInsets.fromLTRB(20, 12, 20, 24),
        child: SingleChildScrollView(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Center(
                child: Container(
                  width: 40,
                  height: 4,
                  margin: const EdgeInsets.only(bottom: 16),
                  decoration: BoxDecoration(
                    color: AppColors.outlineVariant,
                    borderRadius: BorderRadius.circular(2),
                  ),
                ),
              ),
              Text("Log Expense", style: AppTypography.headlineSmall),
              const SizedBox(height: 4),
              Text(
                "Self-reported wallet ledger — Hemara does not access bank rails.",
                style: AppTypography.bodySmall,
              ),
              const SizedBox(height: 16),
              TextField(
                controller: _amountController,
                keyboardType: const TextInputType.numberWithOptions(decimal: true),
                style: AppTypography.headlineLarge.copyWith(fontSize: 40),
                decoration: const InputDecoration(prefixText: "₹ ", hintText: "0"),
                onChanged: (val) => setState(() => _amount = double.tryParse(val) ?? 0.0),
              ),
              if (flagged) ...[
                const SizedBox(height: 8),
                GuardrailBanner(flags: [
                  "₹${_amount.toStringAsFixed(0)} in '$_category' is well above the ${mean.toStringAsFixed(0)}-avg for this category so far (preview — server has the final say).",
                ]),
              ],
              const SizedBox(height: 12),
              Text("Category", style: AppTypography.labelMedium),
              const SizedBox(height: 8),
              GridView.count(
                crossAxisCount: 4,
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                mainAxisSpacing: 10,
                crossAxisSpacing: 10,
                childAspectRatio: 0.9,
                children: kExpenseCategories.map((cat) {
                  final selected = cat == _category;
                  return InkWell(
                    onTap: () => setState(() => _category = cat),
                    borderRadius: BorderRadius.circular(10),
                    child: Container(
                      decoration: BoxDecoration(
                        color: selected ? AppColors.secondaryContainerTeal : AppColors.navyTint,
                        borderRadius: BorderRadius.circular(10),
                        border: Border.all(
                          color: selected ? AppColors.accentTealButton : AppColors.hairlineBorder,
                          width: selected ? 1.5 : 1,
                        ),
                      ),
                      child: Column(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          Icon(expenseCategoryIcon(cat), size: 20, color: AppColors.primaryNavy),
                          const SizedBox(height: 6),
                          Text(
                            cat,
                            textAlign: TextAlign.center,
                            style: AppTypography.disclaimer.copyWith(fontSize: 10),
                          ),
                        ],
                      ),
                    ),
                  );
                }).toList(),
              ),
              const SizedBox(height: 16),
              TextField(
                controller: _noteController,
                decoration: const InputDecoration(labelText: "Note (Optional)"),
              ),
              const SizedBox(height: 20),
              Row(
                children: [
                  Expanded(
                    child: ElevatedButton.icon(
                      onPressed: (_amount > 0 && !_isSaving) ? _save : null,
                      icon: _isSaving
                          ? const SizedBox(
                              width: 16,
                              height: 16,
                              child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                            )
                          : const Icon(Icons.check_circle_outline, size: 18),
                      label: const Text("SAVE EXPENSE", maxLines: 1, overflow: TextOverflow.ellipsis),
                      style: ElevatedButton.styleFrom(
                        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 12),
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: OutlinedButton(
                      onPressed: _isSaving ? null : () => Navigator.of(context).maybePop(),
                      child: const Text("CANCEL"),
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  Future<void> _save() async {
    final expenseProvider = context.read<ExpenseProvider>();
    final userId = context.read<ChatProvider>().userProfile.userId;
    final navigator = Navigator.of(context);
    final messenger = ScaffoldMessenger.of(context);

    setState(() => _isSaving = true);
    try {
      final result = await expenseProvider.logExpense(
        userId: userId,
        category: _category,
        amount: _amount,
        note: _noteController.text.trim(),
      );
      navigator.maybePop();
      messenger.showSnackBar(SnackBar(
        backgroundColor:
            (result["flagged"] as bool) ? AppColors.amberBadge : AppColors.accentTealButton,
        content: Text(result["text"] as String),
      ));
    } catch (e) {
      if (!mounted) return;
      setState(() => _isSaving = false);
      final message = e is HemaraApiException ? e.message : "Couldn't log the expense. Try again.";
      messenger.showSnackBar(SnackBar(content: Text(message)));
    }
  }
}
