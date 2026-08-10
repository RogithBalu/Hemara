import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../models/chat_message.dart';
import '../providers/chat_provider.dart';
import '../services/hemara_api_service.dart';
import '../theme/app_colors.dart';
import '../theme/app_typography.dart';
import '../widgets/disclaimer_footer.dart';
import '../widgets/fund_category_card.dart';
import '../widgets/reasoning_trace_tile.dart';

/// Standalone fund-category comparison screen. Requests a payload directly
/// from `ChatProvider` (a real `/chat/turn` call, no synthetic chat message)
/// so Dashboard's "Compare Funds" quick action can deep-link here directly.
class FundComparisonView extends StatefulWidget {
  final void Function(String presetMessage) onAskHemara;

  const FundComparisonView({super.key, required this.onAskHemara});

  @override
  State<FundComparisonView> createState() => _FundComparisonViewState();
}

class _FundComparisonViewState extends State<FundComparisonView> {
  late Future<RecommendationPayload?> _future;

  @override
  void initState() {
    super.initState();
    _load();
  }

  void _load() {
    _future = context.read<ChatProvider>().buildFundComparisonPayload();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text("Fund Comparison")),
      body: FutureBuilder<RecommendationPayload?>(
        future: _future,
        builder: (context, snapshot) {
          if (snapshot.connectionState != ConnectionState.done) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError || snapshot.data == null) {
            final message = snapshot.error is HemaraApiException
                ? (snapshot.error as HemaraApiException).message
                : "Couldn't load fund comparison data.";
            return Center(
              child: Padding(
                padding: const EdgeInsets.all(24.0),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Icon(Icons.cloud_off, size: 40, color: AppColors.outline),
                    const SizedBox(height: 12),
                    Text(message, style: AppTypography.bodyMedium, textAlign: TextAlign.center),
                    const SizedBox(height: 16),
                    ElevatedButton(
                      onPressed: () => setState(_load),
                      child: const Text("Retry"),
                    ),
                  ],
                ),
              ),
            );
          }

          final payload = snapshot.data!;
          return SingleChildScrollView(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text("Mutual Fund Category Comparison", style: AppTypography.headlineMedium),
                const SizedBox(height: 4),
                Text(payload.summaryText, style: AppTypography.bodySmall),
                const SizedBox(height: 16),
                SizedBox(
                  height: 240,
                  child: ListView.separated(
                    scrollDirection: Axis.horizontal,
                    itemCount: payload.fundComparisons?.length ?? 0,
                    separatorBuilder: (_, _) => const SizedBox(width: 12),
                    itemBuilder: (context, i) =>
                        FundCategoryCard(fund: payload.fundComparisons![i]),
                  ),
                ),
                const SizedBox(height: 16),
                ReasoningTraceTile(traces: payload.reasoningTraces),
                const SizedBox(height: 16),
                SizedBox(
                  width: double.infinity,
                  child: OutlinedButton.icon(
                    onPressed: () => widget.onAskHemara("Give me a full plan using these funds"),
                    icon: const Icon(Icons.forum_outlined),
                    label: const Text("Ask Hemara About This"),
                  ),
                ),
                const SizedBox(height: 16),
                DisclaimerFooter(text: payload.disclaimerText),
              ],
            ),
          );
        },
      ),
    );
  }
}
