/// A single self-reported wallet ledger entry.
///
/// Mirrors the real backend's `transactions` row shape
/// (`category`, `amount`, `note`, `created_at`) plus a local-only
/// `isAnomaly` flag set by the Anomaly Watch simulation.
class ExpenseEntry {
  final String id;
  final String category;
  final double amount;
  final String note;
  final DateTime createdAt;
  final bool isAnomaly;

  ExpenseEntry({
    required this.id,
    required this.category,
    required this.amount,
    this.note = "",
    required this.createdAt,
    this.isAnomaly = false,
  });
}
