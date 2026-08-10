import 'package:flutter/material.dart';
import '../models/chat_message.dart';
import '../theme/app_colors.dart';
import '../theme/app_typography.dart';

IconData fundCategoryIcon(String category) {
  switch (category) {
    case "Debt":
      return Icons.account_balance;
    case "Flexi Cap":
      return Icons.pie_chart;
    case "Small Cap":
      return Icons.rocket_launch;
    default:
      return Icons.trending_up;
  }
}

String fundCategoryLabel(String category) {
  switch (category) {
    case "Debt":
      return "CONSERVATIVE";
    case "Flexi Cap":
      return "BALANCED";
    case "Small Cap":
      return "HIGH GROWTH";
    default:
      return category.toUpperCase();
  }
}

/// A single fund-category card: label, icon, historical CAGR, a decorative
/// (non-data-bound) sparkline, and an invested-vs-projected illustrative
/// SIP line. `compact` shrinks it for embedding inside a chat bubble.
class FundCategoryCard extends StatelessWidget {
  final FundComparisonItem fund;
  final bool compact;

  const FundCategoryCard({super.key, required this.fund, this.compact = false});

  @override
  Widget build(BuildContext context) {
    return Container(
      width: compact ? null : 220,
      padding: EdgeInsets.all(compact ? 10 : 16),
      decoration: BoxDecoration(
        color: AppColors.navyTint,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: AppColors.hairlineBorder),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      fundCategoryLabel(fund.category),
                      style: AppTypography.labelMedium.copyWith(
                        color: AppColors.accentTealButton,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      fund.category,
                      style: AppTypography.headlineSmall.copyWith(
                        fontSize: compact ? 15 : 18,
                      ),
                    ),
                  ],
                ),
              ),
              Icon(
                fundCategoryIcon(fund.category),
                color: AppColors.primaryNavy,
                size: compact ? 18 : 22,
              ),
            ],
          ),
          SizedBox(height: compact ? 8 : 14),
          Text(
            "${fund.returnPct.toStringAsFixed(2)}%",
            style: AppTypography.headlineLarge.copyWith(
              fontSize: compact ? 22 : 28,
              color: AppColors.primaryNavy,
            ),
          ),
          Text("historical return", style: AppTypography.disclaimer),
          SizedBox(height: compact ? 8 : 12),
          SizedBox(
            height: compact ? 28 : 40,
            width: double.infinity,
            child: CustomPaint(
              painter: _SparklinePainter(seed: fund.category.hashCode, trendUp: fund.returnPct >= 0),
            ),
          ),
          SizedBox(height: compact ? 8 : 12),
          Text(
            "Illustrative SIP: ₹${fund.projectedValue.toStringAsFixed(0)} (Invested ₹${fund.investedAmount.toStringAsFixed(0)})",
            style: AppTypography.disclaimer,
          ),
          const SizedBox(height: 4),
          Row(
            children: [
              const Icon(Icons.info_outline, size: 12, color: AppColors.onSurfaceVariant),
              const SizedBox(width: 4),
              Expanded(
                child: Text(
                  "Historical data only, not a forecast.",
                  style: AppTypography.disclaimer,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

/// Purely decorative sparkline — a deterministic wavy path derived from a
/// seed, never real NAV history. Must never be presented as backed data.
class _SparklinePainter extends CustomPainter {
  final int seed;
  final bool trendUp;

  _SparklinePainter({required this.seed, required this.trendUp});

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = AppColors.accentTealButton
      ..strokeWidth = 2
      ..style = PaintingStyle.stroke
      ..strokeCap = StrokeCap.round;

    final rand = (seed.abs() % 97) / 97.0;
    final path = Path();
    final points = 6;
    for (int i = 0; i <= points; i++) {
      final x = size.width * (i / points);
      final wobble = (((seed + i * 17) % 23) / 23.0 - 0.5) * size.height * 0.5;
      final trendOffset = trendUp
          ? size.height * (1 - i / points) * 0.5
          : size.height * (i / points) * 0.2;
      final y = (size.height * 0.5 + wobble * (0.3 + rand)) - trendOffset * 0.4;
      if (i == 0) {
        path.moveTo(x, y.clamp(2, size.height - 2));
      } else {
        path.lineTo(x, y.clamp(2, size.height - 2));
      }
    }
    canvas.drawPath(path, paint);
  }

  @override
  bool shouldRepaint(covariant _SparklinePainter oldDelegate) => false;
}
