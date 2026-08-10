import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../models/user_profile.dart';
import '../providers/audit_provider.dart';
import '../providers/chat_provider.dart';
import '../services/hemara_api_service.dart';
import '../theme/app_colors.dart';
import '../theme/app_typography.dart';

/// Financial profile intake, split out of the old merged onboarding form.
/// Matches `profile_setup_india`'s visual chrome (bordered card, chip
/// selector) as a single-step form — the mockup's "step 1 of 3" progress
/// indicator implied steps 2/3 that were never designed, so this collects
/// everything in one screen rather than faking a multi-step wizard.
class ProfileSetupView extends StatefulWidget {
  final VoidCallback onComplete;
  final VoidCallback onBack;

  const ProfileSetupView({super.key, required this.onComplete, required this.onBack});

  @override
  State<ProfileSetupView> createState() => _ProfileSetupViewState();
}

class _ProfileSetupViewState extends State<ProfileSetupView> {
  final _formKey = GlobalKey<FormState>();

  double _monthlySalary = 70000;
  double _monthlyExpenses = 13900;
  int _age = 29;
  int _dependentsCount = 1;
  double _existingHealthCover = 3.0;
  double _emergencyFund = 15000;
  String _riskAppetite = "moderate";
  bool _isSaving = false;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text("Financial Profile")),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(20.0),
        child: Container(
          padding: const EdgeInsets.all(20),
          decoration: BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(color: AppColors.hairlineBorder),
          ),
          child: Form(
            key: _formKey,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text("Tell us about your finances", style: AppTypography.headlineSmall),
                const SizedBox(height: 4),
                Text(
                  "Used locally for deterministic budget math. Only brackets, never exact figures, ever reach an external model.",
                  style: AppTypography.bodySmall,
                ),
                const SizedBox(height: 20),
                Row(
                  children: [
                    Expanded(
                      child: TextFormField(
                        initialValue: _monthlySalary.toStringAsFixed(0),
                        decoration: const InputDecoration(labelText: "Monthly Income (₹)"),
                        keyboardType: TextInputType.number,
                        onSaved: (val) => _monthlySalary = double.tryParse(val ?? '') ?? 70000,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: TextFormField(
                        initialValue: _age.toString(),
                        decoration: const InputDecoration(labelText: "Age"),
                        keyboardType: TextInputType.number,
                        onSaved: (val) => _age = int.tryParse(val ?? '') ?? 29,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 14),
                TextFormField(
                  initialValue: _monthlyExpenses.toStringAsFixed(0),
                  decoration: const InputDecoration(labelText: "Average Monthly Expenses (₹)"),
                  keyboardType: TextInputType.number,
                  onSaved: (val) => _monthlyExpenses = double.tryParse(val ?? '') ?? 13900,
                ),
                const SizedBox(height: 14),
                Text("Dependents", style: AppTypography.labelMedium),
                const SizedBox(height: 8),
                Row(
                  children: [
                    _stepperButton(Icons.remove, () {
                      if (_dependentsCount > 0) setState(() => _dependentsCount--);
                    }),
                    Container(
                      width: 56,
                      alignment: Alignment.center,
                      child: Text("$_dependentsCount", style: AppTypography.bodyLarge),
                    ),
                    _stepperButton(Icons.add, () => setState(() => _dependentsCount++)),
                  ],
                ),
                const SizedBox(height: 14),
                TextFormField(
                  initialValue: _existingHealthCover.toStringAsFixed(1),
                  decoration: const InputDecoration(labelText: "Existing Health Cover (₹ Lakhs)"),
                  keyboardType: TextInputType.number,
                  onSaved: (val) => _existingHealthCover = double.tryParse(val ?? '') ?? 3.0,
                ),
                const SizedBox(height: 14),
                TextFormField(
                  initialValue: _emergencyFund.toStringAsFixed(0),
                  decoration: const InputDecoration(labelText: "Emergency Fund Savings (₹)"),
                  keyboardType: TextInputType.number,
                  onSaved: (val) => _emergencyFund = double.tryParse(val ?? '') ?? 15000,
                ),
                const SizedBox(height: 16),
                Text("Stated Risk Appetite", style: AppTypography.labelMedium),
                const SizedBox(height: 8),
                Row(
                  children: [
                    _riskChip("Conservative", "conservative"),
                    const SizedBox(width: 6),
                    _riskChip("Moderate", "moderate"),
                    const SizedBox(width: 6),
                    _riskChip("Aggressive", "aggressive"),
                  ],
                ),
                const SizedBox(height: 28),
                Row(
                  children: [
                    Expanded(
                      child: OutlinedButton(onPressed: widget.onBack, child: const Text("Back")),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      flex: 2,
                      child: ElevatedButton(
                        onPressed: _isSaving ? null : _submit,
                        child: _isSaving
                            ? const SizedBox(
                                width: 18,
                                height: 18,
                                child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                              )
                            : const Text("Continue"),
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Future<void> _submit() async {
    _formKey.currentState?.save();
    final chatProvider = Provider.of<ChatProvider>(context, listen: false);
    final userId = chatProvider.userProfile.userId;

    setState(() => _isSaving = true);
    try {
      // Backend stores exact values and does its own bracketing/minimization
      // before anything reaches an LLM — don't pre-bracket on this side.
      // Note: the backend has no `monthly_expenses` field; disposable income
      // is computed server-side from real logged transactions instead.
      await Provider.of<HemaraApiService>(context, listen: false).putProfile(userId, {
        "monthly_income": _monthlySalary,
        "age": _age,
        "dependents": _dependentsCount,
        "risk_appetite": _riskAppetite,
        "existing_cover_lakh": _existingHealthCover,
        "emergency_fund": _emergencyFund,
      });

      final profile = UserProfile(
        userId: userId,
        age: _age,
        ageBracket: _ageToBracket(_age),
        incomeBracket: "₹50,000–₹1,00,000",
        monthlySalary: _monthlySalary,
        monthlyExpenses: _monthlyExpenses,
        dependentsCount: _dependentsCount,
        existingHealthCoverLakhs: _existingHealthCover,
        riskAppetite: _riskAppetite,
        emergencyFundAmount: _emergencyFund,
      );
      chatProvider.updateUserProfile(profile);
      if (!mounted) return;
      Provider.of<AuditProvider>(context, listen: false).logProfileSaved(profile);
      widget.onComplete();
    } catch (e) {
      if (!mounted) return;
      final message =
          e is HemaraApiException ? e.message : "Couldn't save your profile. Try again.";
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
    } finally {
      if (mounted) setState(() => _isSaving = false);
    }
  }

  String _ageToBracket(int age) {
    if (age < 26) return "18-25";
    if (age < 36) return "26-35";
    if (age < 46) return "36-45";
    if (age < 56) return "46-55";
    return "56+";
  }

  Widget _stepperButton(IconData icon, VoidCallback onTap) {
    return InkWell(
      onTap: onTap,
      child: Container(
        width: 36,
        height: 36,
        decoration: BoxDecoration(
          border: Border.all(color: AppColors.hairlineBorder),
          borderRadius: BorderRadius.circular(4),
        ),
        child: Icon(icon, size: 18, color: AppColors.primaryNavy),
      ),
    );
  }

  Widget _riskChip(String label, String value) {
    return Expanded(
      child: ChoiceChip(
        label: FittedBox(
          fit: BoxFit.scaleDown,
          child: Text(label, maxLines: 1),
        ),
        labelPadding: const EdgeInsets.symmetric(horizontal: 2),
        padding: const EdgeInsets.symmetric(horizontal: 2, vertical: 4),
        selected: _riskAppetite == value,
        onSelected: (selected) {
          if (selected) setState(() => _riskAppetite = value);
        },
      ),
    );
  }
}
