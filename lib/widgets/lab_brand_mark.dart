import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../core/theme.dart';

/// Hand-coded geometric Signal-Hex Brand Monogram for gnresearch v3.0.
class LabBrandMark extends StatelessWidget {
  final double size;
  const LabBrandMark({super.key, this.size = 34});

  @override
  Widget build(BuildContext context) {
    final p = AppTheme.palette;
    return Container(
      width: size,
      height: size,
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(size * 0.28),
        gradient: LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [
            p.accentPrimary.withValues(alpha: p.isDark ? 0.22 : 0.14),
            p.accentSecondary.withValues(alpha: p.isDark ? 0.24 : 0.14),
          ],
        ),
        border: Border.all(
          color: p.accentPrimary.withValues(alpha: 0.45),
          width: 1.1,
        ),
      ),
      child: CustomPaint(
        painter: _HexSignalPainter(
          primary: p.accentPrimary,
          secondary: p.accentSecondary,
          emerald: p.emerald,
        ),
      ),
    );
  }
}

class _HexSignalPainter extends CustomPainter {
  final Color primary;
  final Color secondary;
  final Color emerald;

  const _HexSignalPainter({
    required this.primary,
    required this.secondary,
    required this.emerald,
  });

  @override
  void paint(Canvas canvas, Size size) {
    final cx = size.width / 2;
    final cy = size.height / 2;
    final r = size.width * 0.34;

    final shader = LinearGradient(
      begin: Alignment.topLeft,
      end: Alignment.bottomRight,
      colors: [primary, secondary],
    ).createShader(Rect.fromLTWH(0, 0, size.width, size.height));

    final hexPaint = Paint()
      ..shader = shader
      ..style = PaintingStyle.stroke
      ..strokeWidth = size.width * 0.06
      ..strokeJoin = StrokeJoin.round;

    final path = Path();
    for (int i = 0; i < 6; i++) {
      final angle = (math.pi / 3) * i - math.pi / 2;
      final x = cx + r * math.cos(angle);
      final y = cy + r * math.sin(angle);
      if (i == 0) {
        path.moveTo(x, y);
      } else {
        path.lineTo(x, y);
      }
    }
    path.close();
    canvas.drawPath(path, hexPaint);

    // Three orbital signal spokes
    final spokePaint = Paint()
      ..color = primary.withValues(alpha: 0.55)
      ..strokeWidth = size.width * 0.045
      ..strokeCap = StrokeCap.round;

    for (final deg in [-90.0, 30.0, 150.0]) {
      final rad = deg * math.pi / 180;
      canvas.drawLine(
        Offset(cx + r * 0.42 * math.cos(rad), cy + r * 0.42 * math.sin(rad)),
        Offset(cx + r * 0.92 * math.cos(rad), cy + r * 0.92 * math.sin(rad)),
        spokePaint,
      );
    }

    // Core pulse node
    canvas.drawCircle(
      Offset(cx, cy),
      size.width * 0.11,
      Paint()..color = emerald,
    );
  }

  @override
  bool shouldRepaint(covariant _HexSignalPainter oldDelegate) =>
      oldDelegate.primary != primary || oldDelegate.secondary != secondary;
}

/// Animated circular completion arc for project cards and dossier headers.
class CompletionArc extends StatelessWidget {
  final int percent;
  final Color color;
  final double size;
  final double strokeWidth;
  final bool showLabel;

  const CompletionArc({
    super.key,
    required this.percent,
    required this.color,
    this.size = 42,
    this.strokeWidth = 3.6,
    this.showLabel = true,
  });

  @override
  Widget build(BuildContext context) {
    final p = AppTheme.palette;
    final clamped = percent.clamp(0, 100);
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0, end: clamped / 100.0),
      duration: const Duration(milliseconds: 520),
      curve: Curves.easeOutCubic,
      builder: (context, value, _) {
        return SizedBox(
          width: size,
          height: size,
          child: Stack(
            alignment: Alignment.center,
            children: [
              CustomPaint(
                size: Size(size, size),
                painter: _ArcPainter(
                  progress: value,
                  color: color,
                  trackColor: p.border,
                  strokeWidth: strokeWidth,
                ),
              ),
              if (showLabel)
                Text(
                  '$clamped%',
                  style: TextStyle(
                    fontSize: size * 0.245,
                    fontWeight: FontWeight.w800,
                    fontFamily: 'monospace',
                    color: p.textPrimary,
                  ),
                ),
            ],
          ),
        );
      },
    );
  }
}

class _ArcPainter extends CustomPainter {
  final double progress;
  final Color color;
  final Color trackColor;
  final double strokeWidth;

  const _ArcPainter({
    required this.progress,
    required this.color,
    required this.trackColor,
    required this.strokeWidth,
  });

  @override
  void paint(Canvas canvas, Size size) {
    final rect = Offset(strokeWidth / 2, strokeWidth / 2) &
        Size(size.width - strokeWidth, size.height - strokeWidth);
    canvas.drawArc(
      rect,
      0,
      math.pi * 2,
      false,
      Paint()
        ..color = trackColor
        ..style = PaintingStyle.stroke
        ..strokeWidth = strokeWidth,
    );
    if (progress > 0) {
      canvas.drawArc(
        rect,
        -math.pi / 2,
        math.pi * 2 * progress,
        false,
        Paint()
          ..color = color
          ..style = PaintingStyle.stroke
          ..strokeWidth = strokeWidth
          ..strokeCap = StrokeCap.round,
      );
    }
  }

  @override
  bool shouldRepaint(covariant _ArcPainter oldDelegate) =>
      oldDelegate.progress != progress ||
      oldDelegate.color != color ||
      oldDelegate.trackColor != trackColor;
}

/// Reusable tactile status / telemetry pill badge.
class LabBadge extends StatelessWidget {
  final String label;
  final Color color;
  final IconData? icon;
  final bool pulsingDot;

  const LabBadge({
    super.key,
    required this.label,
    required this.color,
    this.icon,
    this.pulsingDot = false,
  });

  @override
  Widget build(BuildContext context) {
    final p = AppTheme.palette;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3.5),
      decoration: BoxDecoration(
        color: color.withValues(alpha: p.isDark ? 0.14 : 0.10),
        borderRadius: BorderRadius.circular(999),
        border: Border.all(color: color.withValues(alpha: p.isDark ? 0.40 : 0.32)),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (pulsingDot) ...[
            Container(
              width: 6,
              height: 6,
              decoration: BoxDecoration(
                color: color,
                shape: BoxShape.circle,
                boxShadow: [BoxShadow(color: color.withValues(alpha: 0.7), blurRadius: 5)],
              ),
            ),
            const SizedBox(width: 5),
          ] else if (icon != null) ...[
            Icon(icon, size: 11.5, color: color),
            const SizedBox(width: 4),
          ],
          Text(
            label,
            style: TextStyle(
              fontSize: 10.5,
              fontWeight: FontWeight.w700,
              color: p.isDark ? color.withValues(alpha: 0.95) : color,
              letterSpacing: 0.2,
            ),
          ),
        ],
      ),
    );
  }
}
