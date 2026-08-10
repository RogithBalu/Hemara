import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../models/audit_log_entry.dart';
import '../theme/app_colors.dart';
import '../theme/app_typography.dart';

Color _nodeColor(String node) {
  switch (node) {
    case "anomaly_watch":
      return AppColors.amberBadge;
    case "human_in_the_loop":
      return AppColors.accentTealButton;
    case "consent_gate":
    case "profile":
      return AppColors.primaryNavy;
    default:
      return AppColors.accentTeal;
  }
}

/// One entry in the user's own activity/audit timeline — a rail dot,
/// monospace timestamp, node/event label, and an expandable technical
/// detail section when a reasoning/input/output summary exists.
class AuditTimelineTile extends StatefulWidget {
  final AuditLogEntry entry;
  final bool isLast;

  const AuditTimelineTile({super.key, required this.entry, this.isLast = false});

  @override
  State<AuditTimelineTile> createState() => _AuditTimelineTileState();
}

class _AuditTimelineTileState extends State<AuditTimelineTile> {
  bool _expanded = false;

  @override
  Widget build(BuildContext context) {
    final entry = widget.entry;
    final color = _nodeColor(entry.node);
    final hasDetail = entry.inputSummary != null ||
        entry.outputSummary != null ||
        entry.reasoningSummary != null;

    return IntrinsicHeight(
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Column(
            children: [
              Container(
                width: 12,
                height: 12,
                margin: const EdgeInsets.only(top: 4),
                decoration: BoxDecoration(
                  color: color,
                  shape: BoxShape.circle,
                  border: Border.all(color: Colors.white, width: 2),
                ),
              ),
              if (!widget.isLast)
                Expanded(
                  child: Container(width: 2, color: AppColors.hairlineBorder),
                ),
            ],
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Padding(
              padding: const EdgeInsets.only(bottom: 18),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    DateFormat('yyyy-MM-dd HH:mm:ss').format(entry.createdAt),
                    style: AppTypography.disclaimer.copyWith(fontFamily: 'monospace'),
                  ),
                  const SizedBox(height: 4),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                    decoration: BoxDecoration(
                      color: color.withValues(alpha: 0.12),
                      borderRadius: BorderRadius.circular(10),
                    ),
                    child: Text(
                      entry.node,
                      style: AppTypography.labelMedium.copyWith(color: color, fontSize: 10),
                    ),
                  ),
                  const SizedBox(height: 6),
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.all(10),
                    decoration: BoxDecoration(
                      color: AppColors.navyTint,
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(color: AppColors.hairlineBorder),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          entry.event,
                          style: AppTypography.bodyMedium.copyWith(fontWeight: FontWeight.w700),
                        ),
                        if (hasDetail) ...[
                          const SizedBox(height: 4),
                          InkWell(
                            onTap: () => setState(() => _expanded = !_expanded),
                            child: Row(
                              children: [
                                Text(
                                  _expanded ? "Hide details" : "Technical details",
                                  style: AppTypography.bodySmall.copyWith(
                                    color: AppColors.accentTealButton,
                                    fontWeight: FontWeight.w600,
                                  ),
                                ),
                                Icon(
                                  _expanded ? Icons.expand_less : Icons.expand_more,
                                  size: 16,
                                  color: AppColors.accentTealButton,
                                ),
                              ],
                            ),
                          ),
                          if (_expanded)
                            Padding(
                              padding: const EdgeInsets.only(top: 4),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  if (entry.inputSummary != null)
                                    Text("Input: ${entry.inputSummary}", style: AppTypography.disclaimer),
                                  if (entry.outputSummary != null)
                                    Text("Output: ${entry.outputSummary}", style: AppTypography.disclaimer),
                                  if (entry.reasoningSummary != null)
                                    Text("Reasoning: ${entry.reasoningSummary}", style: AppTypography.disclaimer),
                                ],
                              ),
                            ),
                        ],
                      ],
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
