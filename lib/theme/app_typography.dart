import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import 'app_colors.dart';

/// Typography System for Hemara based on Inter font family.
/// Matches `sampleui/hemara_financial_intelligence/DESIGN.md` typography rules.
class AppTypography {
  static TextStyle get headlineLarge => GoogleFonts.inter(
        fontSize: 26.0,
        fontWeight: FontWeight.w700,
        height: 1.23,
        letterSpacing: -0.5,
        color: AppColors.onSurface,
      );

  static TextStyle get headlineMedium => GoogleFonts.inter(
        fontSize: 22.0,
        fontWeight: FontWeight.w600,
        height: 1.3,
        letterSpacing: -0.25,
        color: AppColors.onSurface,
      );

  static TextStyle get headlineSmall => GoogleFonts.inter(
        fontSize: 18.0,
        fontWeight: FontWeight.w600,
        height: 1.4,
        color: AppColors.onSurface,
      );

  static TextStyle get bodyLarge => GoogleFonts.inter(
        fontSize: 18.0,
        fontWeight: FontWeight.w400,
        height: 1.55,
        color: AppColors.onSurface,
      );

  static TextStyle get bodyMedium => GoogleFonts.inter(
        fontSize: 15.0,
        fontWeight: FontWeight.w400,
        height: 1.5,
        color: AppColors.onSurface,
      );

  static TextStyle get bodySmall => GoogleFonts.inter(
        fontSize: 13.0,
        fontWeight: FontWeight.w400,
        height: 1.4,
        color: AppColors.onSurfaceVariant,
      );

  static TextStyle get labelMedium => GoogleFonts.inter(
        fontSize: 12.0,
        fontWeight: FontWeight.w600,
        letterSpacing: 0.5,
        color: AppColors.onSurfaceVariant,
      );

  /// Specialized Legal/Disclaimer text style
  static TextStyle get disclaimer => GoogleFonts.inter(
        fontSize: 11.5,
        fontWeight: FontWeight.w400,
        height: 1.45,
        color: AppColors.onSurfaceVariant,
      );
}
