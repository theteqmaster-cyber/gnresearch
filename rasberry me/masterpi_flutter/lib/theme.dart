import 'package:flutter/material.dart';

class MpColors {
  static const bg = Color(0xFF090D16);
  static const surface = Color(0xFF101726);
  static const card = Color(0xFF151F33);
  static const border = Color(0x18FFFFFF);
  static const indigo = Color(0xFF6366F1);
  static const sky = Color(0xFF38BDF8);
  static const purple = Color(0xFFA855F7);
  static const pink = Color(0xFFEC4899);
  static const emerald = Color(0xFF10B981);
  static const amber = Color(0xFFF59E0B);
  static const rose = Color(0xFFF43F5E);
  static const text = Color(0xFFF8FAFC);
  static const muted = Color(0xFF94A3B8);
  static const dim = Color(0xFF64748B);
}

ThemeData buildMasterPiTheme() {
  return ThemeData(
    useMaterial3: true,
    brightness: Brightness.dark,
    scaffoldBackgroundColor: MpColors.bg,
    colorScheme: const ColorScheme.dark(
      primary: MpColors.indigo,
      secondary: MpColors.sky,
      surface: MpColors.surface,
      error: MpColors.rose,
    ),
    appBarTheme: const AppBarTheme(
      backgroundColor: MpColors.bg,
      surfaceTintColor: Colors.transparent,
      elevation: 0,
      centerTitle: false,
      titleTextStyle: TextStyle(
        color: MpColors.text,
        fontSize: 18,
        fontWeight: FontWeight.w800,
        letterSpacing: -0.3,
      ),
    ),
    cardTheme: CardThemeData(
      color: MpColors.card,
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: const BorderSide(color: MpColors.border),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: MpColors.surface,
      hintStyle: const TextStyle(color: MpColors.dim, fontSize: 14),
      contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: const BorderSide(color: MpColors.border),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: const BorderSide(color: MpColors.border),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: const BorderSide(color: MpColors.sky, width: 1.4),
      ),
    ),
    navigationBarTheme: NavigationBarThemeData(
      backgroundColor: const Color(0xFF070B13),
      indicatorColor: MpColors.indigo.withValues(alpha: 0.25),
      labelTextStyle: WidgetStateProperty.resolveWith((states) {
        final sel = states.contains(WidgetState.selected);
        return TextStyle(
          fontSize: 11,
          fontWeight: sel ? FontWeight.w700 : FontWeight.w500,
          color: sel ? MpColors.sky : MpColors.muted,
        );
      }),
    ),
  );
}

String fmtSec(num? raw) {
  final s = (raw ?? 0).floor().clamp(0, 86400);
  final m = s ~/ 60;
  final r = s % 60;
  return '$m:${r.toString().padLeft(2, '0')}';
}

String fmtBytes(num? raw) {
  final b = (raw ?? 0).toDouble();
  if (b <= 0) return '0 B';
  if (b >= 1048576) return '${(b / 1048576).toStringAsFixed(1)} MB';
  return '${(b / 1024).clamp(1, 999999).round()} KB';
}

