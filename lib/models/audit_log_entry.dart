/// A single row of the user's own activity/audit trail.
///
/// Field names mirror the real backend's `GET /users/{user_id}/audit` row
/// shape (`node`, `event`, `*_summary`, `created_at`) so that swapping this
/// provider's local source for a live API call later is a data-source
/// change, not a UI rewrite.
class AuditLogEntry {
  final String id;
  final String node;
  final String event;
  final String? inputSummary;
  final String? outputSummary;
  final String? reasoningSummary;
  final DateTime createdAt;

  AuditLogEntry({
    required this.id,
    required this.node,
    required this.event,
    this.inputSummary,
    this.outputSummary,
    this.reasoningSummary,
    required this.createdAt,
  });
}
