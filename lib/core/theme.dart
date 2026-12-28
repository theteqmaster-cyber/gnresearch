import 'package:flutter/material.dart';

/// Reactive palette tokens for gnresearch v3.0 — Obsidian Lab (Dark-First) + Warm Paper (Light).
class LabPalette {
  final bool isDark;
  final Color bg;
  final Color bgDeep;
  final Color railBg;
  final Color surface;
  final Color surfaceElevated;
  final Color surfaceHover;
  final Color border;
  final Color borderStrong;
  final Color textPrimary;
  final Color textSecondary;
  final Color textMuted;
  final Color codeBg;
  final Color codeText;
  final Color accentPrimary;
  final Color accentSecondary;
  final Color emerald;
  final Color sky;
  final Color violet;
  final Color amber;
  final Color rose;

  const LabPalette({
    required this.isDark,
    required this.bg,
    required this.bgDeep,
    required this.railBg,
    required this.surface,
    required this.surfaceElevated,
    required this.surfaceHover,
    required this.border,
    required this.borderStrong,
    required this.textPrimary,
    required this.textSecondary,
    required this.textMuted,
    required this.codeBg,
    required this.codeText,
    required this.accentPrimary,
    required this.accentSecondary,
    required this.emerald,
    required this.sky,
    required this.violet,
    required this.amber,
    required this.rose,
  });

  static const LabPalette obsidian = LabPalette(
    isDark: true,
    bg: Color(0xFF080B12),
    bgDeep: Color(0xFF05070C),
    railBg: Color(0xFF0B0F1A),
    surface: Color(0xFF101625),
    surfaceElevated: Color(0xFF161E31),
    surfaceHover: Color(0xFF1C2740),
    border: Color(0xFF1F2A42),
    borderStrong: Color(0xFF2E3E60),
    textPrimary: Color(0xFFF1F5F9),
    textSecondary: Color(0xFFA6B4CC),
    textMuted: Color(0xFF6B7B96),
    codeBg: Color(0xFF070A12),
    codeText: Color(0xFFBAE6FD),
    accentPrimary: Color(0xFF38BDF8),
    accentSecondary: Color(0xFFA855F7),
    emerald: Color(0xFF10B981),
    sky: Color(0xFF38BDF8),
    violet: Color(0xFFA855F7),
    amber: Color(0xFFF59E0B),
    rose: Color(0xFFF43F5E),
  );

  static const LabPalette paper = LabPalette(
    isDark: false,
    bg: Color(0xFFF4F3EE),
    bgDeep: Color(0xFFEBE9E1),
    railBg: Color(0xFFECEAE2),
    surface: Color(0xFFFFFFFF),
    surfaceElevated: Color(0xFFF9F8F5),
    surfaceHover: Color(0xFFEFF2F7),
    border: Color(0xFFDAD7CE),
    borderStrong: Color(0xFFBEB9AC),
    textPrimary: Color(0xFF141820),
    textSecondary: Color(0xFF4C5667),
    textMuted: Color(0xFF7D8798),
    codeBg: Color(0xFF121826),
    codeText: Color(0xFFE2E8F0),
    accentPrimary: Color(0xFF0284C7),
    accentSecondary: Color(0xFF7C3AED),
    emerald: Color(0xFF059669),
    sky: Color(0xFF0284C7),
    violet: Color(0xFF7C3AED),
    amber: Color(0xFFD97706),
    rose: Color(0xFFE11D48),
  );

  Color categoryColor(String category) {
    final c = category.toLowerCase();
    if (c.contains('flagship') || c.contains('ai')) return emerald;
    if (c.contains('system') || c.contains('linux') || c.contains('ops')) return sky;
    if (c.contains('academic') || c.contains('research')) return violet;
    if (c.contains('career') || c.contains('client')) return amber;
    return rose;
  }

  Color statusColor(String status) {
    switch (status.toLowerCase()) {
      case 'active':
        return emerald;
      case 'completed':
        return sky;
      case 'paused':
        return amber;
      case 'planned':
        return violet;
      default:
        return textMuted;
    }
  }
}

/// Global theme controller + backward-compatible legacy Ceramic tokens for untouched legacy rooms.
class AppTheme {
  static final ValueNotifier<bool> isDarkMode = ValueNotifier<bool>(true);

  static LabPalette get palette =>
      isDarkMode.value ? LabPalette.obsidian : LabPalette.paper;

  static void toggleTheme() {
    isDarkMode.value = !isDarkMode.value;
  }

  // Backward-compatible static constants (used by legacy Focus/Library/Gallery/Vault views)
  static const Color ceramicBackground = Color(0xFFF3F2EE);
  static const Color ceramicElevated = Color(0xFFEBEAE5);
  static const Color ceramicBorder = Color(0xFFDEDCD5);
  static const Color glassSurface = Color(0xD8FFFFFF);
  static const Color glassSurfaceStrong = Color(0xF2FFFFFF);
  static const Color glassSurfaceSubtle = Color(0x99FFFFFF);
  static const Color glassBorderSpecular = Color(0x80FFFFFF);
  static const Color glassBorderDark = Color(0x14000000);
  static const Color textPrimary = Color(0xFF1B1E22);
  static const Color textSecondary = Color(0xFF5D6570);
  static const Color textMuted = Color(0xFF8E95A0);
  static const Color accentSlate = Color(0xFF2C3E50);
  static const Color accentSlateHover = Color(0xFF1F2D3A);
  static const Color accentPillBg = Color(0xFFE4E2DC);
  static const Color accentStatusActive = Color(0xFF2D6A4F);
  static const Color accentStatusPaused = Color(0xFFB07D38);
  static const Color accentStatusBacklog = Color(0xFF6B7280);

  static const double radiusOuter = 20.0;
  static const double radiusCard = 14.0;
  static const double radiusButton = 10.0;
  static const double radiusChip = 8.0;

  static ThemeData buildTheme(bool dark) {
    final p = dark ? LabPalette.obsidian : LabPalette.paper;
    return ThemeData(
      useMaterial3: true,
      brightness: dark ? Brightness.dark : Brightness.light,
      scaffoldBackgroundColor: p.bg,
      colorScheme: (dark ? const ColorScheme.dark() : const ColorScheme.light()).copyWith(
        primary: p.accentPrimary,
        secondary: p.accentSecondary,
        surface: p.surface,
        onSurface: p.textPrimary,
      ),
      fontFamily: 'Inter',
      dividerColor: p.border,
      tooltipTheme: TooltipThemeData(
        decoration: BoxDecoration(
          color: p.surfaceElevated,
          borderRadius: BorderRadius.circular(8),
          border: Border.all(color: p.borderStrong),
        ),
        textStyle: TextStyle(color: p.textPrimary, fontSize: 11.5, fontWeight: FontWeight.w500),
      ),
      scrollbarTheme: ScrollbarThemeData(
        thumbColor: WidgetStateProperty.all(p.borderStrong.withValues(alpha: 0.7)),
        radius: const Radius.circular(6),
        thickness: WidgetStateProperty.all(5),
      ),
      textTheme: TextTheme(
        headlineMedium: TextStyle(
          color: p.textPrimary,
          fontSize: 24,
          fontWeight: FontWeight.w700,
          letterSpacing: -0.6,
        ),
        titleLarge: TextStyle(
          color: p.textPrimary,
          fontSize: 18,
          fontWeight: FontWeight.w700,
          letterSpacing: -0.35,
        ),
        titleMedium: TextStyle(
          color: p.textPrimary,
          fontSize: 14.5,
          fontWeight: FontWeight.w600,
        ),
        bodyLarge: TextStyle(
          color: p.textPrimary,
          fontSize: 13.5,
          fontWeight: FontWeight.w400,
          height: 1.5,
        ),
        bodyMedium: TextStyle(
          color: p.textSecondary,
          fontSize: 12.5,
          fontWeight: FontWeight.w400,
          height: 1.45,
        ),
        labelSmall: TextStyle(
          color: p.textMuted,
          fontSize: 11,
          fontWeight: FontWeight.w600,
          letterSpacing: 0.3,
        ),
      ),
    );
  }

  static ThemeData get themeData => buildTheme(isDarkMode.value);
}
