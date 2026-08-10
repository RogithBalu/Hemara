import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/audit_provider.dart';
import '../providers/chat_provider.dart';
import '../theme/app_colors.dart';
import '../theme/app_typography.dart';
import '../widgets/audit_timeline_tile.dart';

/// The user's own activity/audit trail — never company-wide admin/ops
/// events. Sourced from `AuditProvider`, which merges the backend's real
/// per-node `/audit` rows with a couple of locally-tracked events the
/// backend doesn't audit itself (consent, profile save).
class TransparencyLogView extends StatefulWidget {
  const TransparencyLogView({super.key});

  @override
  State<TransparencyLogView> createState() => _TransparencyLogViewState();
}

class _TransparencyLogViewState extends State<TransparencyLogView> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _refresh());
  }

  Future<void> _refresh() {
    final userId = context.read<ChatProvider>().userProfile.userId;
    return context.read<AuditProvider>().refresh(userId);
  }

  @override
  Widget build(BuildContext context) {
    final auditProvider = context.watch<AuditProvider>();
    final entries = auditProvider.entries;

    return Scaffold(
      appBar: AppBar(title: const Text("Activity & Audit Log")),
      body: RefreshIndicator(
        onRefresh: _refresh,
        child: auditProvider.isLoading && entries.isEmpty
            ? const Center(child: CircularProgressIndicator())
            : entries.isEmpty
                ? ListView(
                    children: [
                      Padding(
                        padding: const EdgeInsets.all(32.0),
                        child: Column(
                          children: [
                            const Icon(Icons.history, size: 40, color: AppColors.outline),
                            const SizedBox(height: 12),
                            Text(
                              auditProvider.errorMessage ??
                                  "No activity yet. Every consent, profile save, chat turn, and confirmation shows up here as it happens.",
                              style: AppTypography.bodySmall,
                              textAlign: TextAlign.center,
                            ),
                          ],
                        ),
                      ),
                    ],
                  )
                : ListView.builder(
                    padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
                    itemCount: entries.length,
                    itemBuilder: (context, index) => AuditTimelineTile(
                      entry: entries[index],
                      isLast: index == entries.length - 1,
                    ),
                  ),
      ),
    );
  }
}
