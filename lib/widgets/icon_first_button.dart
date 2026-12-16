import 'package:flutter/material.dart';
import '../core/theme.dart';

class IconFirstButton extends StatefulWidget {
  final IconData icon;
  final String tooltip;
  final VoidCallback onTap;
  final bool isActive;
  final double size;
  final double iconSize;
  final Color? activeColor;
  final Color? iconColor;

  const IconFirstButton({
    super.key,
    required this.icon,
    required this.tooltip,
    required this.onTap,
    this.isActive = false,
    this.size = 40.0,
    this.iconSize = 19.0,
    this.activeColor,
    this.iconColor,
  });

  @override
  State<IconFirstButton> createState() => _IconFirstButtonState();
}

class _IconFirstButtonState extends State<IconFirstButton> {
  bool _isHovered = false;

  @override
  Widget build(BuildContext context) {
    final effectiveColor = widget.isActive
        ? (widget.activeColor ?? AppTheme.accentSlate)
        : (_isHovered ? AppTheme.textPrimary : (widget.iconColor ?? AppTheme.textSecondary));

    final effectiveBg = widget.isActive
        ? AppTheme.accentPillBg
        : (_isHovered ? Colors.white.withValues(alpha: 0.85) : Colors.transparent);

    return Tooltip(
      message: widget.tooltip,
      waitDuration: const Duration(milliseconds: 300),
      textStyle: const TextStyle(
        fontSize: 12,
        color: AppTheme.textPrimary,
        fontWeight: FontWeight.w500,
      ),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(8),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.08),
            blurRadius: 10,
            offset: const Offset(0, 3),
          )
        ],
        border: Border.all(color: AppTheme.glassBorderDark),
      ),
      child: MouseRegion(
        onEnter: (_) => setState(() => _isHovered = true),
        onExit: (_) => setState(() => _isHovered = false),
        cursor: SystemMouseCursors.click,
        child: GestureDetector(
          onTap: widget.onTap,
          child: AnimatedContainer(
            duration: const Duration(milliseconds: 160),
            width: widget.size,
            height: widget.size,
            decoration: BoxDecoration(
              color: effectiveBg,
              borderRadius: BorderRadius.circular(AppTheme.radiusButton),
              border: widget.isActive
                  ? Border.all(color: AppTheme.ceramicBorder, width: 1.0)
                  : (_isHovered
                      ? Border.all(color: AppTheme.glassBorderDark, width: 1.0)
                      : null),
            ),
            child: Center(
              child: Icon(
                widget.icon,
                size: widget.iconSize,
                color: effectiveColor,
              ),
            ),
          ),
        ),
      ),
    );
  }
}
