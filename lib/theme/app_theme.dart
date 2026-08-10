import 'package:flutter/material.dart';
import 'app_colors.dart';
import 'app_typography.dart';

/// Hemara ThemeData configuration implementing Material 3 & DESIGN.md spec
class AppTheme {
  static ThemeData get lightTheme {
    final colorScheme = ColorScheme(
      brightness: Brightness.light,
      primary: AppColors.primaryNavy,
      onPrimary: Colors.white,
      primaryContainer: AppColors.primaryContainerNavy,
      onPrimaryContainer: AppColors.onPrimaryContainerNavy,
      secondary: AppColors.accentTeal,
      onSecondary: Colors.white,
      secondaryContainer: AppColors.secondaryContainerTeal,
      onSecondaryContainer: AppColors.onSecondaryContainerTeal,
      tertiary: AppColors.warningAmber,
      onTertiary: Colors.white,
      tertiaryContainer: AppColors.tertiaryContainerAmber,
      onTertiaryContainer: AppColors.onSurface,
      error: AppColors.error,
      onError: Colors.white,
      surface: AppColors.surfaceBase,
      onSurface: AppColors.onSurface,
      onSurfaceVariant: AppColors.onSurfaceVariant,
      outline: AppColors.outline,
      outlineVariant: AppColors.outlineVariant,
    );

    return ThemeData(
      useMaterial3: true,
      colorScheme: colorScheme,
      scaffoldBackgroundColor: AppColors.surfaceBase,
      
      appBarTheme: AppBarTheme(
        backgroundColor: AppColors.primaryNavy,
        foregroundColor: Colors.white,
        elevation: 0,
        centerTitle: false,
        titleTextStyle: AppTypography.headlineSmall.copyWith(
          color: Colors.white,
        ),
      ),

      cardTheme: CardThemeData(
        color: AppColors.navyTint,
        elevation: 0,
        margin: const EdgeInsets.symmetric(vertical: 8, horizontal: 0),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(8.0),
          side: const BorderSide(
            color: AppColors.hairlineBorder,
            width: 1.0,
          ),
        ),
      ),

      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: AppColors.accentTealButton,
          foregroundColor: Colors.white,
          elevation: 0,
          minimumSize: const Size(88, 44),
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(4.0), // 0.25rem soft corner
          ),
          textStyle: AppTypography.bodyMedium.copyWith(
            fontWeight: FontWeight.w600,
            color: Colors.white,
          ),
        ),
      ),

      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: AppColors.primaryNavy,
          elevation: 0,
          minimumSize: const Size(88, 44),
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
          side: const BorderSide(color: AppColors.primaryNavy, width: 1.5),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(4.0),
          ),
          textStyle: AppTypography.bodyMedium.copyWith(
            fontWeight: FontWeight.w600,
            color: AppColors.primaryNavy,
          ),
        ),
      ),

      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: Colors.white,
        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(4.0),
          borderSide: const BorderSide(color: AppColors.hairlineBorder, width: 1.0),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(4.0),
          borderSide: const BorderSide(color: AppColors.hairlineBorder, width: 1.0),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(4.0),
          borderSide: const BorderSide(color: AppColors.primaryNavy, width: 2.0),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(4.0),
          borderSide: const BorderSide(color: AppColors.error, width: 1.0),
        ),
        labelStyle: AppTypography.labelMedium,
      ),

      chipTheme: ChipThemeData(
        backgroundColor: AppColors.navyTint,
        selectedColor: AppColors.secondaryContainerTeal,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16.0), // chip rounding
          side: const BorderSide(color: AppColors.hairlineBorder),
        ),
        labelStyle: AppTypography.bodySmall.copyWith(
          fontWeight: FontWeight.w500,
        ),
      ),
    );
  }
}
