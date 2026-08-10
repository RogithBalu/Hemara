import 'package:flutter/foundation.dart';
import '../models/audit_log_entry.dart';
import '../models/user_profile.dart';
import '../services/hemara_api_service.dart';

/// The user's own activity trail — never company-wide ops/admin events.
///
/// Most entries come straight from the backend's real `/audit` endpoint
/// (every graph node logs itself server-side). Consent and profile actions
/// are the two exceptions — the backend doesn't audit-log those — so they're
/// recorded locally and merged in by timestamp.
class AuditProvider extends ChangeNotifier {
  final HemaraApiService _api;

  AuditProvider({required HemaraApiService apiService}) : _api = apiService;

  final List<AuditLogEntry> _localEntries = [];
  List<AuditLogEntry> _serverEntries = [];
  bool _isLoading = false;
  String? _errorMessage;

  bool get isLoading => _isLoading;
  String? get errorMessage => _errorMessage;

  List<AuditLogEntry> get entries {
    final all = [..._localEntries, ..._serverEntries];
    all.sort((a, b) => b.createdAt.compareTo(a.createdAt));
    return List.unmodifiable(all);
  }

  Future<void> refresh(String userId) async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();
    try {
      final rows = await _api.getAudit(userId);
      _serverEntries = rows.map((r) {
        final m = r as Map<String, dynamic>;
        return AuditLogEntry(
          id: "${m["id"]}",
          node: m["node"] as String? ?? "",
          event: _humanizeEvent(m["event"] as String? ?? ""),
          inputSummary: m["input_summary"] as String?,
          outputSummary: m["output_summary"] as String?,
          reasoningSummary: m["reasoning_summary"] as String?,
          // Backend returns UTC ISO timestamps — convert to local so this
          // interleaves correctly (by display, not just by sort) with
          // locally-created entries that use DateTime.now().
          createdAt:
              (DateTime.tryParse(m["created_at"] as String? ?? "") ?? DateTime.now()).toLocal(),
        );
      }).toList();
    } catch (e) {
      _errorMessage = e is HemaraApiException
          ? e.message
          : "Couldn't reach the Hemara backend to load the activity log.";
    } finally {
      _isLoading = false;
      notifyListeners();
    }
  }

  String _humanizeEvent(String event) {
    return event.replaceAll('_', ' ');
  }

  void logConsentGranted(String policyVersion) {
    _localEntries.add(AuditLogEntry(
      id: "local_${DateTime.now().microsecondsSinceEpoch}",
      node: "consent_gate",
      event: "Consent granted",
      outputSummary: "Accepted non-advisory disclosure, policy v$policyVersion.",
      createdAt: DateTime.now(),
    ));
    notifyListeners();
  }

  void logProfileSaved(UserProfile profile) {
    _localEntries.add(AuditLogEntry(
      id: "local_${DateTime.now().microsecondsSinceEpoch}",
      node: "profile",
      event: "Financial profile saved",
      inputSummary:
          "Income ₹${profile.monthlySalary.toStringAsFixed(0)}, risk: ${profile.riskAppetite}.",
      reasoningSummary: "Sent to backend via PUT /users/{user_id}.",
      createdAt: DateTime.now(),
    ));
    notifyListeners();
  }
}
