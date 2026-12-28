import 'package:flutter/material.dart';
import '../core/app_icons.dart';
import '../core/theme.dart';
import 'hamburger_drawer.dart';
import 'lab_brand_mark.dart';

/// Sleek collapsible Left Command Rail (68px compact / 224px expanded).
class CommandRail extends StatelessWidget {
  final ActiveRoom currentRoom;
  final bool expanded;
  final int projectCount;
  final int manifestCount;
  final int chunkCount;
  final bool isWatching;
  final ValueChanged<ActiveRoom> onSelectRoom;
  final VoidCallback onToggleExpanded;
  final VoidCallback onOpenSpotlight;
  final VoidCallback onToggleTheme;
  final VoidCallback onOpenRootFolder;

  const CommandRail({
    super.key,
    required this.currentRoom,
    required this.expanded,
    required this.projectCount,
    required this.manifestCount,
    required this.chunkCount,
    required this.isWatching,
    required this.onSelectRoom,
    required this.onToggleExpanded,
    required this.onOpenSpotlight,
    required this.onToggleTheme,
    required this.onOpenRootFolder,
  });

  @override
  Widget build(BuildContext context) {
    final p = AppTheme.palette;
    return AnimatedContainer(
      duration: const Duration(milliseconds: 200),
      curve: Curves.easeOutCubic,
      width: expanded ? 228 : 68,
      decoration: BoxDecoration(
        color: p.railBg,
        border: Border(right: BorderSide(color: p.border, width: 1)),
      ),
      child: Column(
        children: [
          // Brand Header
          Padding(
            padding: EdgeInsets.fromLTRB(expanded ? 14 : 12, 14, expanded ? 10 : 12, 10),
            child: Row(
              mainAxisAlignment:
                  expanded ? MainAxisAlignment.spaceBetween : MainAxisAlignment.center,
              children: [
                InkWell(
                  onTap: onToggleExpanded,
                  borderRadius: BorderRadius.circular(10),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const LabBrandMark(size: 36),
                      if (expanded) ...[
                        const SizedBox(width: 10),
                        Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'gnresearch',
                              style: TextStyle(
                                fontSize: 14.5,
                                fontWeight: FontWeight.w800,
                                letterSpacing: -0.4,
                                color: p.textPrimary,
                              ),
                            ),
                            Text(
                              'v3.0 • R&D OS',
                              style: TextStyle(
                                fontSize: 10,
                                fontWeight: FontWeight.w600,
                                color: p.accentPrimary,
                              ),
                            ),
                          ],
                        ),
                      ],
                    ],
                  ),
                ),
                if (expanded)
                  IconButton(
                    tooltip: 'Collapse Rail',
                    onPressed: onToggleExpanded,
                    icon: Icon(AppIcons.chevronLeft, size: 17, color: p.textMuted),
                    visualDensity: VisualDensity.compact,
                  ),
              ],
            ),
          ),

          // Spotlight Ctrl+K Quick Button
          Padding(
            padding: EdgeInsets.symmetric(horizontal: expanded ? 12 : 11, vertical: 4),
            child: Tooltip(
              message: 'QLinker Spotlight (Ctrl+K)',
              child: InkWell(
                onTap: onOpenSpotlight,
                borderRadius: BorderRadius.circular(10),
                child: Container(
                  height: 38,
                  padding: EdgeInsets.symmetric(horizontal: expanded ? 11 : 0),
                  decoration: BoxDecoration(
                    color: p.surface,
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(color: p.borderStrong.withValues(alpha: 0.7)),
                  ),
                  child: Row(
                    mainAxisAlignment:
                        expanded ? MainAxisAlignment.spaceBetween : MainAxisAlignment.center,
                    children: [
                      Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(AppIcons.search, size: 15, color: p.accentPrimary),
                          if (expanded) ...[
                            const SizedBox(width: 8),
                            Text(
                              'Quick Jump...',
                              style: TextStyle(fontSize: 12, color: p.textMuted),
                            ),
                          ],
                        ],
                      ),
                      if (expanded)
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 2),
                          decoration: BoxDecoration(
                            color: p.bg,
                            borderRadius: BorderRadius.circular(5),
                            border: Border.all(color: p.border),
                          ),
                          child: Text(
                            '⌘K',
                            style: TextStyle(
                              fontSize: 9.5,
                              fontFamily: 'monospace',
                              fontWeight: FontWeight.w700,
                              color: p.textMuted,
                            ),
                          ),
                        ),
                    ],
                  ),
                ),
              ),
            ),
          ),

          const SizedBox(height: 10),
          if (expanded) _sectionLabel('WORKSPACE', p),

          _railItem(
            room: ActiveRoom.mission,
            icon: AppIcons.dashboard,
            label: 'Mission Control',
            badge: 'Lab',
            accent: p.sky,
          ),
          _railItem(
            room: ActiveRoom.mirror,
            icon: AppIcons.mirror,
            label: 'Workspace Mirror',
            badge: '$projectCount',
            accent: p.emerald,
          ),
          _railItem(
            room: ActiveRoom.constellation,
            icon: AppIcons.constellation,
            label: 'Constellation Map',
            badge: 'Graph',
            accent: p.violet,
          ),
          _railItem(
            room: ActiveRoom.qlinker,
            icon: AppIcons.qlinker,
            label: 'QLinker Engine',
            badge: '0ms',
            accent: p.amber,
          ),
          _railItem(
            room: ActiveRoom.chat,
            icon: AppIcons.chat,
            label: 'Grounded AI',
            badge: '$chunkCount',
            accent: p.accentPrimary,
          ),

          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
            child: Divider(color: p.border, height: 1),
          ),

          if (expanded) _sectionLabel('SCRATCHPAD', p),
          _railItem(
            room: ActiveRoom.focus,
            icon: AppIcons.focus,
            label: 'Focus Room',
            accent: p.textSecondary,
          ),
          _railItem(
            room: ActiveRoom.library,
            icon: AppIcons.library,
            label: 'Task Library',
            accent: p.textSecondary,
          ),
          _railItem(
            room: ActiveRoom.gallery,
            icon: AppIcons.gallery,
            label: 'Vault Gallery',
            accent: p.textSecondary,
          ),

          const Spacer(),

          // Bottom Telemetry & Utility Controls
          Padding(
            padding: EdgeInsets.symmetric(horizontal: expanded ? 12 : 10, vertical: 10),
            child: Column(
              children: [
                if (expanded)
                  Container(
                    width: double.infinity,
                    margin: const EdgeInsets.only(bottom: 8),
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                    decoration: BoxDecoration(
                      color: p.surface,
                      borderRadius: BorderRadius.circular(10),
                      border: Border.all(color: p.border),
                    ),
                    child: Row(
                      children: [
                        Container(
                          width: 7,
                          height: 7,
                          decoration: BoxDecoration(
                            color: isWatching ? p.emerald : p.amber,
                            shape: BoxShape.circle,
                            boxShadow: [
                              BoxShadow(
                                color: (isWatching ? p.emerald : p.amber)
                                    .withValues(alpha: 0.65),
                                blurRadius: 6,
                              ),
                            ],
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            '$manifestCount/$projectCount manifests live',
                            style: TextStyle(
                              fontSize: 10.5,
                              fontWeight: FontWeight.w600,
                              color: p.textSecondary,
                            ),
                            overflow: TextOverflow.ellipsis,
                          ),
                        ),
                      ],
                    ),
                  ),
                Row(
                  mainAxisAlignment: expanded
                      ? MainAxisAlignment.spaceBetween
                      : MainAxisAlignment.center,
                  children: [
                    _utilityIcon(
                      icon: p.isDark ? AppIcons.sun : AppIcons.moon,
                      tooltip: p.isDark ? 'Switch to Warm Paper' : 'Switch to Obsidian Lab',
                      onTap: onToggleTheme,
                    ),
                    if (expanded) ...[
                      _utilityIcon(
                        icon: AppIcons.folderOpen,
                        tooltip: 'Open ~/Desktop/gnresearch/',
                        onTap: onOpenRootFolder,
                      ),
                      _utilityIcon(
                        icon: AppIcons.chevronLeft,
                        tooltip: 'Collapse Rail',
                        onTap: onToggleExpanded,
                      ),
                    ],
                  ],
                ),
                if (!expanded) ...[
                  const SizedBox(height: 6),
                  _utilityIcon(
                    icon: AppIcons.chevronRight,
                    tooltip: 'Expand Command Rail',
                    onTap: onToggleExpanded,
                  ),
                ],
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _sectionLabel(String text, LabPalette p) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.fromLTRB(16, 2, 12, 6),
      child: Text(
        text,
        style: TextStyle(
          fontSize: 9.5,
          fontWeight: FontWeight.w800,
          letterSpacing: 1.1,
          color: p.textMuted,
        ),
      ),
    );
  }

  Widget _railItem({
    required ActiveRoom room,
    required IconData icon,
    required String label,
    String? badge,
    required Color accent,
  }) {
    final p = AppTheme.palette;
    final active = currentRoom == room;
    return Padding(
      padding: EdgeInsets.symmetric(horizontal: expanded ? 10 : 10, vertical: 2),
      child: Tooltip(
        message: expanded ? '' : label,
        child: InkWell(
          onTap: () => onSelectRoom(room),
          borderRadius: BorderRadius.circular(10),
          child: AnimatedContainer(
            duration: const Duration(milliseconds: 150),
            height: 40,
            padding: EdgeInsets.symmetric(horizontal: expanded ? 10 : 0),
            decoration: BoxDecoration(
              color: active ? accent.withValues(alpha: p.isDark ? 0.16 : 0.12) : Colors.transparent,
              borderRadius: BorderRadius.circular(10),
              border: Border.all(
                color: active
                    ? accent.withValues(alpha: p.isDark ? 0.45 : 0.35)
                    : Colors.transparent,
              ),
            ),
            child: Row(
              mainAxisAlignment:
                  expanded ? MainAxisAlignment.start : MainAxisAlignment.center,
              children: [
                if (active && expanded)
                  Container(
                    width: 3,
                    height: 16,
                    margin: const EdgeInsets.only(right: 8),
                    decoration: BoxDecoration(
                      color: accent,
                      borderRadius: BorderRadius.circular(2),
                    ),
                  ),
                Icon(
                  icon,
                  size: 18,
                  color: active ? accent : p.textSecondary,
                ),
                if (expanded) ...[
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      label,
                      style: TextStyle(
                        fontSize: 12.5,
                        fontWeight: active ? FontWeight.w700 : FontWeight.w500,
                        color: active ? p.textPrimary : p.textSecondary,
                      ),
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                  if (badge != null)
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                      decoration: BoxDecoration(
                        color: active ? accent.withValues(alpha: 0.22) : p.surface,
                        borderRadius: BorderRadius.circular(6),
                      ),
                      child: Text(
                        badge,
                        style: TextStyle(
                          fontSize: 9.5,
                          fontWeight: FontWeight.w700,
                          fontFamily: 'monospace',
                          color: active ? accent : p.textMuted,
                        ),
                      ),
                    ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _utilityIcon({
    required IconData icon,
    required String tooltip,
    required VoidCallback onTap,
  }) {
    final p = AppTheme.palette;
    return Tooltip(
      message: tooltip,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(9),
        child: Container(
          width: 34,
          height: 34,
          decoration: BoxDecoration(
            color: p.surface,
            borderRadius: BorderRadius.circular(9),
            border: Border.all(color: p.border),
          ),
          child: Icon(icon, size: 15, color: p.textSecondary),
        ),
      ),
    );
  }
}
