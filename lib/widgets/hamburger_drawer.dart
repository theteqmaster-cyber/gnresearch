import 'package:flutter/material.dart';
import '../core/app_icons.dart';
import '../core/theme.dart';
import '../services/workspace_mirror_service.dart';
import 'icon_first_button.dart';

enum ActiveRoom {
  mission,
  mirror,
  constellation,
  qlinker,
  chat,
  home,
  focus,
  library,
  gallery,
}

class HamburgerDrawer extends StatelessWidget {
  final ActiveRoom currentRoom;
  final Function(ActiveRoom) onSelectRoom;
  final VoidCallback onClose;
  final int totalProjectCount;
  final int totalChunkCount;
  final int totalTaskCount;

  const HamburgerDrawer({
    super.key,
    required this.currentRoom,
    required this.onSelectRoom,
    required this.onClose,
    required this.totalProjectCount,
    required this.totalChunkCount,
    required this.totalTaskCount,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 274,
      height: double.infinity,
      decoration: BoxDecoration(
        color: AppTheme.ceramicElevated.withValues(alpha: 0.97),
        border: const Border(
          right: BorderSide(color: AppTheme.glassBorderDark, width: 1.0),
        ),
      ),
      padding: const EdgeInsets.symmetric(horizontal: 16.0, vertical: 20.0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Drawer Header
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Row(
                children: [
                  ClipRRect(
                    borderRadius: BorderRadius.circular(8),
                    child: Image.asset(
                      'assets/icons/gnresearch.png',
                      width: 32,
                      height: 32,
                      fit: BoxFit.contain,
                      errorBuilder: (context, error, stackTrace) => Container(
                        width: 32,
                        height: 32,
                        decoration: BoxDecoration(
                          color: AppTheme.accentSlate,
                          borderRadius: BorderRadius.circular(8),
                        ),
                        child: const Center(
                          child: Text(
                            'GN',
                            style: TextStyle(
                              color: Colors.white,
                              fontSize: 12,
                              fontWeight: FontWeight.w700,
                              letterSpacing: 0.5,
                            ),
                          ),
                        ),
                      ),
                    ),
                  ),
                  const SizedBox(width: 10),
                  const Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'gnresearch',
                        style: TextStyle(
                          color: AppTheme.textPrimary,
                          fontSize: 15,
                          fontWeight: FontWeight.w700,
                          letterSpacing: -0.2,
                        ),
                      ),
                      Text(
                        'v2.0 • Live Mirror & RAG',
                        style: TextStyle(
                          color: AppTheme.textMuted,
                          fontSize: 10.5,
                        ),
                      ),
                    ],
                  ),
                ],
              ),
              IconFirstButton(
                icon: AppIcons.close,
                tooltip: 'Close Sidebar',
                size: 32,
                iconSize: 16,
                onTap: onClose,
              ),
            ],
          ),

          const SizedBox(height: 24),

          const Text(
            'R&D COMMAND CENTER',
            style: TextStyle(
              color: AppTheme.textMuted,
              fontSize: 10,
              fontWeight: FontWeight.w700,
              letterSpacing: 0.8,
            ),
          ),
          const SizedBox(height: 8),

          _buildNavItem(
            room: ActiveRoom.mirror,
            title: 'Workspace Mirror',
            subtitle: '$totalProjectCount live folders (Ctrl+M)',
            icon: AppIcons.mirror,
          ),
          _buildNavItem(
            room: ActiveRoom.qlinker,
            title: 'QLinker',
            subtitle: '0 ms quick search & actions (Ctrl+K)',
            icon: AppIcons.qlinker,
          ),
          _buildNavItem(
            room: ActiveRoom.chat,
            title: 'Grounded AI',
            subtitle: '$totalChunkCount BM25 chunks (Ctrl+I)',
            icon: AppIcons.chat,
          ),

          const SizedBox(height: 18),

          const Text(
            'LEGACY SCRATCHPAD',
            style: TextStyle(
              color: AppTheme.textMuted,
              fontSize: 10,
              fontWeight: FontWeight.w700,
              letterSpacing: 0.8,
            ),
          ),
          const SizedBox(height: 8),

          _buildNavItem(
            room: ActiveRoom.focus,
            title: 'Focus Room',
            subtitle: 'Legacy draft & micro-log',
            icon: AppIcons.focus,
          ),
          _buildNavItem(
            room: ActiveRoom.library,
            title: 'Task Library',
            subtitle: '$totalTaskCount legacy tasks',
            icon: AppIcons.library,
          ),
          _buildNavItem(
            room: ActiveRoom.gallery,
            title: 'Vault Gallery',
            subtitle: 'Isolated task assets',
            icon: AppIcons.gallery,
          ),

          const Spacer(),

          const Divider(color: AppTheme.ceramicBorder, height: 22),
          InkWell(
            onTap: () {
              WorkspaceMirrorService.instance
                  .openFolder(WorkspaceMirrorService.instance.workspaceRoot);
            },
            borderRadius: BorderRadius.circular(10),
            hoverColor: Colors.white.withValues(alpha: 0.6),
            child: const Padding(
              padding: EdgeInsets.symmetric(horizontal: 10, vertical: 8),
              child: Row(
                children: [
                  Icon(AppIcons.folderOpen, size: 16, color: AppTheme.textSecondary),
                  SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Open gnresearch Root',
                          style: TextStyle(
                            fontSize: 12.5,
                            fontWeight: FontWeight.w600,
                            color: AppTheme.textPrimary,
                          ),
                        ),
                        Text(
                          '~/Desktop/gnresearch/',
                          style: TextStyle(
                            fontSize: 10.5,
                            color: AppTheme.textMuted,
                          ),
                        ),
                      ],
                    ),
                  ),
                  Icon(AppIcons.external, size: 13, color: AppTheme.textMuted),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildNavItem({
    required ActiveRoom room,
    required String title,
    required String subtitle,
    required IconData icon,
  }) {
    final isSelected = currentRoom == room;

    return Padding(
      padding: const EdgeInsets.only(bottom: 5.0),
      child: InkWell(
        onTap: () {
          onSelectRoom(room);
          onClose();
        },
        borderRadius: BorderRadius.circular(10),
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 140),
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
          decoration: BoxDecoration(
            color: isSelected ? Colors.white : Colors.transparent,
            borderRadius: BorderRadius.circular(10),
            border: isSelected ? Border.all(color: AppTheme.glassBorderDark) : null,
            boxShadow: isSelected
                ? [
                    BoxShadow(
                      color: Colors.black.withValues(alpha: 0.04),
                      blurRadius: 8,
                      offset: const Offset(0, 2),
                    )
                  ]
                : null,
          ),
          child: Row(
            children: [
              Icon(
                icon,
                size: 17,
                color: isSelected ? AppTheme.accentSlate : AppTheme.textSecondary,
              ),
              const SizedBox(width: 11),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      title,
                      style: TextStyle(
                        fontSize: 12.5,
                        fontWeight: isSelected ? FontWeight.w600 : FontWeight.w500,
                        color: isSelected ? AppTheme.textPrimary : AppTheme.textSecondary,
                      ),
                    ),
                    Text(
                      subtitle,
                      style: const TextStyle(
                        fontSize: 10,
                        color: AppTheme.textMuted,
                      ),
                    ),
                  ],
                ),
              ),
              if (isSelected)
                Container(
                  width: 5,
                  height: 5,
                  decoration: const BoxDecoration(
                    color: AppTheme.accentSlate,
                    shape: BoxShape.circle,
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }
}
