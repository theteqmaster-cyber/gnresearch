import 'package:flutter/material.dart';

/// Ceramic Glass Design System
/// Light, warm, tactile, distraction-free. Strictly zero emojis.
class AppTheme {
  // Base Palette - Warm Ceramic & Alabaster
  static const Color ceramicBackground = Color(0xFFF3F2EE);
  static const Color ceramicElevated = Color(0xFFEBEAE5);
  static const Color ceramicBorder = Color(0xFFDEDCD5);

  // Frosted Glass Tints
  static const Color glassSurface = Color(0xD8FFFFFF); // ~85% opacity
  static const Color glassSurfaceStrong = Color(0xF2FFFFFF); // ~95% opacity
  static const Color glassSurfaceSubtle = Color(0x99FFFFFF); // ~60% opacity
  static const Color glassBorderSpecular = Color(0x80FFFFFF); // 50% white highlight
  static const Color glassBorderDark = Color(0x14000000); // 8% dark shadow hairline

  // Typography - Rich Graphite & Slate
  static const Color textPrimary = Color(0xFF1B1E22);
  static const Color textSecondary = Color(0xFF5D6570);
  static const Color textMuted = Color(0xFF8E95A0);

  // Accents - Tailored Slate & Warm Amber Accents
  static const Color accentSlate = Color(0xFF2C3E50);
  static const Color accentSlateHover = Color(0xFF1F2D3A);
  static const Color accentPillBg = Color(0xFFE4E2DC);
  static const Color accentStatusActive = Color(0xFF2D6A4F);
  static const Color accentStatusPaused = Color(0xFFB07D38);
  static const Color accentStatusBacklog = Color(0xFF6B7280);

  // Border Radii
  static const double radiusOuter = 20.0;
  static const double radiusCard = 14.0;
  static const double radiusButton = 10.0;
  static const double radiusChip = 8.0;

  static ThemeData get themeData {
    return ThemeData(
      useMaterial3: true,
      scaffoldBackgroundColor: ceramicBackground,
      colorScheme: const ColorScheme.light(
        primary: accentSlate,
        surface: ceramicBackground,
        onSurface: textPrimary,
      ),
      fontFamily: 'Inter',
      textTheme: const TextTheme(
        headlineMedium: TextStyle(
          color: textPrimary,
          fontSize: 24,
          fontWeight: FontWeight.w600,
          letterSpacing: -0.5,
        ),
        titleLarge: TextStyle(
          color: textPrimary,
          fontSize: 18,
          fontWeight: FontWeight.w600,
          letterSpacing: -0.3,
        ),
        titleMedium: TextStyle(
          color: textPrimary,
          fontSize: 15,
          fontWeight: FontWeight.w500,
        ),
        bodyLarge: TextStyle(
          color: textPrimary,
          fontSize: 14,
          fontWeight: FontWeight.w400,
          height: 1.5,
        ),
        bodyMedium: TextStyle(
          color: textSecondary,
          fontSize: 13,
          fontWeight: FontWeight.w400,
          height: 1.45,
        ),
        labelSmall: TextStyle(
          color: textMuted,
          fontSize: 11,
          fontWeight: FontWeight.w500,
          letterSpacing: 0.2,
        ),
      ),
    );
  }
}
