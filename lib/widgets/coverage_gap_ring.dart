import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../theme/app_colors.dart';
import '../theme/app_typography.dart';

/// Donut visualization of health cover: existing cover (navy arc) vs. gap
/// (amber arc) against a target benchmark. Pure CustomPaint, no chart lib.
class CoverageGapRing extends StatelessWidget {
  final double existingLakhs;
  final double gapLakhs;
  final double targetLakhs;

  const CoverageGapRing({
    super.key,
    required this.existingLakhs,
    required this.gapLakhs,
    required this.targetLakhs,
  });

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        SizedBox(
          width: 200,
          height: 200,
          child: Stack(
            alignment: Alignment.center,
            children: [
              CustomPaint(
                size: const Size(200, 200),
                painter: _RingPainter(
                  existingFraction:
                      targetLakhs <= 0 ? 0 : (existingLakhs / targetLakhs).clamp(0, 1),
                  gapFraction: targetLakhs <= 0 ? 0 : (gapLakhs / targetLakhs).clamp(0, 1),
                ),
              ),
              Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    gapLakhs > 0 ? "Identified Gap" : "Fully Covered",
                    style: AppTypography.labelMedium,
                  ),
                  const SizedBox(height: 4),
                  Text(
                    gapLakhs > 0
                        ? "₹${gapLakhs.toStringAsFixed(1)}L"
                        : "✓",
                    style: AppTypography.headlineLarge.copyWith(
                      color: gapLakhs > 0 ? AppColors.amberBadge : AppColors.accentTealButton,
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
        const SizedBox(height: 16),
        Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            _legendSwatch(AppColors.primaryNavy, "Existing Cover (${existingLakhs.toStringAsFixed(1)}L)"),
            const SizedBox(width: 20),
            _legendSwatch(AppColors.amberBadge, "Gap (${gapLakhs.toStringAsFixed(1)}L)"),
          ],
        ),
      ],
    );
  }

  Widget _legendSwatch(Color color, String label) {
    return Row(
      children: [
        Container(
          width: 10,
          height: 10,
          decoration: BoxDecoration(color: color, shape: BoxShape.circle),
        ),
        const SizedBox(width: 6),
        Text(label, style: AppTypography.bodySmall),
      ],
    );
  }
}

class _RingPainter extends CustomPainter {
  final double existingFraction;
  final double gapFraction;

  _RingPainter({required this.existingFraction, required this.gapFraction});

  @override
  void paint(Canvas canvas, Size size) {
    const strokeWidth = 16.0;
    final center = Offset(size.width / 2, size.height / 2);
    final radius = (size.width - strokeWidth) / 2;
    final rect = Rect.fromCircle(center: center, radius: radius);

    final trackPaint = Paint()
      ..color = AppColors.surfaceContainerHigh
      ..strokeWidth = strokeWidth
      ..style = PaintingStyle.stroke
      ..strokeCap = StrokeCap.round;
    canvas.drawArc(rect, 0, 2 * math.pi, false, trackPaint);

    const startAngle = -math.pi / 2;
    final existingSweep = 2 * math.pi * existingFraction;
    final gapSweep = 2 * math.pi * gapFraction;

    if (existingFraction > 0) {
      final existingPaint = Paint()
        ..color = AppColors.primaryNavy
        ..strokeWidth = strokeWidth
        ..style = PaintingStyle.stroke
        ..strokeCap = StrokeCap.round;
      canvas.drawArc(rect, startAngle, existingSweep, false, existingPaint);
    }

    if (gapFraction > 0) {
      final gapPaint = Paint()
        ..color = AppColors.amberBadge
        ..strokeWidth = strokeWidth
        ..style = PaintingStyle.stroke
        ..strokeCap = StrokeCap.round;
      canvas.drawArc(rect, startAngle + existingSweep, gapSweep, false, gapPaint);
    }
  }

  @override
  bool shouldRepaint(covariant _RingPainter oldDelegate) =>
      oldDelegate.existingFraction != existingFraction || oldDelegate.gapFraction != gapFraction;
}
