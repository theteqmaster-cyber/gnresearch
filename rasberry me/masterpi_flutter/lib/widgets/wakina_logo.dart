import 'dart:math' as math;
import 'package:flutter/material.dart';

/// Pure geometric vector Signal Monogram logo for Wakina (zero raster assets).
class WakinaLogo extends StatelessWidget {
  final double size;
  final bool showFrame;

  const WakinaLogo({super.key, this.size = 38, this.showFrame = true});

  @override
  Widget build(BuildContext context) {
    final mark = CustomPaint(
      size: Size.square(showFrame ? size * 0.72 : size),
      painter: _WakinaSignalPainter(),
    );
    if (!showFrame) return mark;
    return Container(
      width: size,
      height: size,
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(size * 0.28),
        gradient: const LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [Color(0xFF0E172A), Color(0xFF070A12)],
        ),
        border: Border.all(color: const Color(0xFF38BDF8).withValues(alpha: 0.4)),
        boxShadow: [
          BoxShadow(
            color: const Color(0xFF38BDF8).withValues(alpha: 0.2),
            blurRadius: 16,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      alignment: Alignment.center,
      child: mark,
    );
  }
}

class _WakinaSignalPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final s = size.width / 120.0;
    final rect = Offset.zero & size;
    final grad = const LinearGradient(
      begin: Alignment.topLeft,
      end: Alignment.bottomRight,
      colors: [Color(0xFF38BDF8), Color(0xFF818CF8), Color(0xFFA855F7)],
    ).createShader(rect);

    // Outer signal arc above apex
    final arcPaint = Paint()
      ..shader = grad
      ..style = PaintingStyle.stroke
      ..strokeWidth = 3.2 * s
      ..strokeCap = StrokeCap.round
      ..color = Colors.white.withValues(alpha: 0.75);
    canvas.drawArc(
      Rect.fromCircle(center: Offset(60 * s, 35 * s), radius: 19 * s),
      -math.pi * 0.74,
      math.pi * 0.48,
      false,
      arcPaint,
    );

    // Floating apex hub node
    final nodePaint = Paint()
      ..shader = grad
      ..style = PaintingStyle.stroke
      ..strokeWidth = 3.0 * s;
    canvas.drawCircle(Offset(60 * s, 29 * s), 3.7 * s, nodePaint);

    // Inner harmonic echo lines
    final echoPaint = Paint()
      ..shader = grad
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2.6 * s
      ..strokeCap = StrokeCap.round
      ..color = Colors.white.withValues(alpha: 0.45);
    canvas.drawLine(Offset(30 * s, 34 * s), Offset(38 * s, 61 * s), echoPaint);
    canvas.drawLine(Offset(90 * s, 34 * s), Offset(82 * s, 61 * s), echoPaint);

    // Main geometric W monogram
    final mainPaint = Paint()
      ..shader = grad
      ..style = PaintingStyle.stroke
      ..strokeWidth = 6.6 * s
      ..strokeCap = StrokeCap.round
      ..strokeJoin = StrokeJoin.round;
    final path = Path()
      ..moveTo(18 * s, 34 * s)
      ..lineTo(36 * s, 88 * s)
      ..lineTo(60 * s, 46 * s)
      ..lineTo(84 * s, 88 * s)
      ..lineTo(102 * s, 34 * s);
    canvas.drawPath(path, mainPaint);
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

/// Smooth pulsing skeleton shimmer box for loading states.
class WakinaShimmer extends StatefulWidget {
  final double height;
  final double? width;
  final double radius;

  const WakinaShimmer({super.key, this.height = 68, this.width, this.radius = 14});

  @override
  State<WakinaShimmer> createState() => _WakinaShimmerState();
}

class _WakinaShimmerState extends State<WakinaShimmer> with SingleTickerProviderStateMixin {
  late final AnimationController _ctrl = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 1100),
  )..repeat(reverse: true);

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _ctrl,
      builder: (_, _) => Container(
        height: widget.height,
        width: widget.width ?? double.infinity,
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(widget.radius),
          color: Color.lerp(
            const Color(0xFF10182B),
            const Color(0xFF1A2642),
            _ctrl.value,
          ),
        ),
      ),
    );
  }
}
