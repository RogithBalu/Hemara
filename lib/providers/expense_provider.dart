import 'package:flutter/foundation.dart';
import '../models/expense_entry.dart';
import '../services/hemara_api_service.dart';

/// Self-reported wallet ledger, backed by the real `transactions` table.
/// No bank/payment rails involved — logging goes through `/chat/turn`'s
/// `log_expense` intent (the only write path the backend exposes for this),
/// listing goes through `GET /users/{user_id}/transactions`.
class ExpenseProvider extends ChangeNotifier {
  final HemaraApiService _api;

  ExpenseProvider({required HemaraApiService apiService}) : _api = apiService;

  List<ExpenseEntry> _expenses = [];
  bool _isLoading = false;
  String? _errorMessage;

  /// The backend doesn't persist an anomaly flag per-transaction — it's
  /// only returned at logging time — so entries flagged this session are
  /// tracked here and re-applied across refreshes.
  final Set<String> _flaggedIds = {};

  List<ExpenseEntry> get expenses => List.unmodifiable(_expenses);
  bool get isLoading => _isLoading;
  String? get errorMessage => _errorMessage;

  Future<void> refresh(String userId) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();
    try {
      final rows = await _api.getTransactions(userId);
      final mapped = rows.map((r) {
        final m = r as Map<String, dynamic>;
        final id = "${m["id"]}";
        return ExpenseEntry(
          id: id,
          category: m["category"] as String? ?? "uncategorized",
          amount: (m["amount"] as num?)?.toDouble() ?? 0,
          note: m["note"] as String? ?? "",
          // Backend returns UTC ISO timestamps — convert to local for display.
          createdAt:
              (DateTime.tryParse(m["created_at"] as String? ?? "") ?? DateTime.now()).toLocal(),
          isAnomaly: _flaggedIds.contains(id),
        );
      }).toList()
        ..sort((a, b) => b.createdAt.compareTo(a.createdAt));
      _expenses = mapped;
    } catch (e) {
      _errorMessage = e is HemaraApiException
          ? e.message
          : "Couldn't reach the Hemara backend to load expenses.";
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  /// Live, best-effort preview only (based on already-fetched history) —
  /// the authoritative anomaly flag comes back from the backend after
  /// [logExpense] actually saves the entry.
  bool previewAnomaly(String category, double amount) {
    final history = _categoryHistory(category);
    if (history.isEmpty) return false;
    final mean = history.reduce((a, b) => a + b) / history.length;
    return mean > 0 && amount > mean * 2.5;
  }

  double categoryMean(String category) {
    final history = _categoryHistory(category);
    if (history.isEmpty) return 0;
    return history.reduce((a, b) => a + b) / history.length;
  }

  // The backend normalizes categories to lowercase; the UI's category grid
  // uses Title Case — compare case-insensitively so history actually matches.
  List<double> _categoryHistory(String category) {
    final target = category.toLowerCase();
    return _expenses
        .where((e) => e.category.toLowerCase() == target)
        .map((e) => e.amount)
        .toList();
  }

  /// Logs a new expense via the `log_expense` chat intent and refreshes the
  /// list from the backend. Returns `{text, flagged}` from the response so
  /// the caller can show the real (backend-computed) anomaly result.
  Future<Map<String, dynamic>> logExpense({
    required String userId,
    required String category,
    required double amount,
    String note = "",
  }) async {
    final message = note.isNotEmpty
        ? "logged ₹$amount for $category ($note)"
        : "logged ₹$amount for $category";
    final json = await _api.chatTurn(userId, message);
    final card = json["card"] as Map<String, dynamic>?;
    final anomaly = card?["anomaly_result"] as Map<String, dynamic>?;
    final flagged = anomaly?["flagged"] as bool? ?? false;

    await refresh(userId);
    if (flagged && _expenses.isNotEmpty) {
      // The just-logged entry is the newest one after refresh.
      final newestId = _expenses.first.id;
      _flaggedIds.add(newestId);
      _expenses = _expenses
          .map((e) => e.id == newestId
              ? ExpenseEntry(
                  id: e.id,
                  category: e.category,
                  amount: e.amount,
                  note: e.note,
                  createdAt: e.createdAt,
                  isAnomaly: true,
                )
              : e)
          .toList();
      notifyListeners();
    }

    return {
      "text": card?["text"] as String? ?? "Expense logged.",
      "flagged": flagged,
    };
  }
}
