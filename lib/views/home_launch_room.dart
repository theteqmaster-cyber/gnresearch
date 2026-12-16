import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:uuid/uuid.dart';
import '../core/app_icons.dart';
import '../core/theme.dart';
import '../models/task_model.dart';
import '../services/database_service.dart';
import '../widgets/glass_container.dart';

class HomeLaunchRoom extends StatefulWidget {
  final Function(TaskModel) onResumeTask;
  final VoidCallback onOpenLibrary;
  final VoidCallback onOpenGallery;

  const HomeLaunchRoom({
    super.key,
    required this.onResumeTask,
    required this.onOpenLibrary,
    required this.onOpenGallery,
  });

  @override
  State<HomeLaunchRoom> createState() => _HomeLaunchRoomState();
}

class _HomeLaunchRoomState extends State<HomeLaunchRoom> {
  final TextEditingController _quickCaptureController = TextEditingController();
  List<TaskModel> _recentTasks = [];
  int _totalTaskCount = 0;

  @override
  void initState() {
    super.initState();
    _loadRecentData();
  }

  @override
  void dispose() {
    _quickCaptureController.dispose();
    super.dispose();
  }

  void _loadRecentData() {
    final recent = DatabaseService.instance.getRecentlyWorkedTasks(limit: 2);
    final count = DatabaseService.instance.getTotalTaskCount();
    setState(() {
      _recentTasks = recent;
      _totalTaskCount = count;
    });
  }

  Future<void> _handleQuickCapture() async {
    final text = _quickCaptureController.text.trim();
    if (text.isEmpty) return;

    final now = DateTime.now();
    final newTask = TaskModel(
      id: const Uuid().v4(),
      title: text,
      status: TaskStatus.inProgress,
      createdAt: now,
      updatedAt: now,
      lastSessionAt: now,
    );

    await DatabaseService.instance.insertTask(newTask);
    _quickCaptureController.clear();
    widget.onResumeTask(newTask);
  }

  @override
  Widget build(BuildContext context) {
    return SingleChildScrollView(
      padding: const EdgeInsets.symmetric(horizontal: 36.0, vertical: 32.0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Greeting & Context
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'gnresearch',
                    style: TextStyle(
                      fontSize: 28,
                      fontWeight: FontWeight.w700,
                      letterSpacing: -0.6,
                      color: AppTheme.textPrimary,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    'Division of Research & Development • Active Vault Ready',
                    style: TextStyle(fontSize: 13, color: AppTheme.textMuted),
                  ),
                ],
              ),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                decoration: BoxDecoration(
                  color: AppTheme.accentPillBg,
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Text(
                  '$_totalTaskCount TASKS IN VAULT',
                  style: const TextStyle(
                    fontSize: 10.5,
                    fontWeight: FontWeight.w700,
                    letterSpacing: 0.8,
                    color: AppTheme.textSecondary,
                  ),
                ),
              ),
            ],
          ),

          const SizedBox(height: 28),

          // Quick Capture Bar
          GlassContainer(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
            borderRadius: AppTheme.radiusCard,
            backgroundColor: Colors.white.withValues(alpha: 0.95),
            child: Row(
              children: [
                const Icon(AppIcons.add, size: 20, color: AppTheme.accentSlate),
                const SizedBox(width: 12),
                Expanded(
                  child: TextField(
                    controller: _quickCaptureController,
                    onSubmitted: (_) => _handleQuickCapture(),
                    style: const TextStyle(fontSize: 14, color: AppTheme.textPrimary),
                    decoration: const InputDecoration(
                      hintText: 'Quick Capture: What must you do next? (Press Enter to launch)...',
                      hintStyle: TextStyle(fontSize: 13.5, color: AppTheme.textMuted),
                      border: InputBorder.none,
                      isDense: true,
                    ),
                  ),
                ),
                ElevatedButton(
                  onPressed: _handleQuickCapture,
                  style: ElevatedButton.styleFrom(
                    backgroundColor: AppTheme.accentSlate,
                    foregroundColor: Colors.white,
                    elevation: 0,
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
                  ),
                  child: const Text('Capture & Open', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                ),
              ],
            ),
          ),

          const SizedBox(height: 36),

          // Resume Recent Work (Last 2 tasks)
          const Text(
            'RESUME RECENT WORK',
            style: TextStyle(
              fontSize: 11,
              fontWeight: FontWeight.w700,
              letterSpacing: 0.8,
              color: AppTheme.textMuted,
            ),
          ),
          const SizedBox(height: 14),

          if (_recentTasks.isEmpty)
            GlassContainer(
              padding: const EdgeInsets.all(24),
              child: const Text(
                'No tasks recorded yet. Use the quick capture bar above to create your first task.',
                style: TextStyle(fontSize: 13, color: AppTheme.textSecondary),
              ),
            )
          else
            Row(
              children: _recentTasks.map((task) => Expanded(
                child: Padding(
                  padding: const EdgeInsets.only(right: 14.0),
                  child: _buildRecentTaskCard(task),
                ),
              )).toList(),
            ),

          const SizedBox(height: 36),

          // Quick Links
          const Text(
            'QUICK ACCESS',
            style: TextStyle(
              fontSize: 11,
              fontWeight: FontWeight.w700,
              letterSpacing: 0.8,
              color: AppTheme.textMuted,
            ),
          ),
          const SizedBox(height: 14),

          Row(
            children: [
              _buildQuickLinkPill(
                icon: AppIcons.library,
                label: 'Task Library',
                sublabel: 'Browse all $_totalTaskCount tasks',
                onTap: widget.onOpenLibrary,
              ),
              const SizedBox(width: 14),
              _buildQuickLinkPill(
                icon: AppIcons.gallery,
                label: 'Asset Gallery',
                sublabel: 'View all attached files',
                onTap: widget.onOpenGallery,
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildRecentTaskCard(TaskModel task) {
    final recentLogs = DatabaseService.instance.getSessionLogs(task.id);
    final lastLog = recentLogs.isNotEmpty ? recentLogs.first.message : 'Workspace standing by.';
    final currentAtreyRun = DatabaseService.instance.getCurrentAtreyRun(task.id);
    final atreyCount = currentAtreyRun?.cards.length ?? 0;

    return GlassContainer(
      padding: const EdgeInsets.all(20),
      borderRadius: AppTheme.radiusCard,
      backgroundColor: Colors.white.withValues(alpha: 0.92),
      onTap: () => widget.onResumeTask(task),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                decoration: BoxDecoration(
                  color: AppTheme.accentPillBg,
                  borderRadius: BorderRadius.circular(6),
                ),
                child: Text(
                  task.status.label.toUpperCase(),
                  style: const TextStyle(
                    fontSize: 9.5,
                    fontWeight: FontWeight.w700,
                    letterSpacing: 0.6,
                    color: AppTheme.textSecondary,
                  ),
                ),
              ),
              if (task.lastSessionAt != null)
                Text(
                  DateFormat('MMM d, HH:mm').format(task.lastSessionAt!),
                  style: const TextStyle(fontSize: 11, color: AppTheme.textMuted),
                ),
            ],
          ),

          const SizedBox(height: 12),

          Text(
            task.title,
            maxLines: 2,
            overflow: TextOverflow.ellipsis,
            style: const TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.w700,
              letterSpacing: -0.3,
              color: AppTheme.textPrimary,
            ),
          ),

          const SizedBox(height: 10),

          // Last Log Milestone Snippet
          Container(
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(
              color: AppTheme.ceramicBackground,
              borderRadius: BorderRadius.circular(8),
            ),
            child: Row(
              children: [
                const Icon(AppIcons.history, size: 13, color: AppTheme.textSecondary),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    lastLog,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontSize: 11.5, color: AppTheme.textSecondary),
                  ),
                ),
              ],
            ),
          ),

          const SizedBox(height: 12),

          // Atrey Status Indicator
          Row(
            children: [
              Icon(
                AppIcons.atrey,
                size: 13,
                color: atreyCount > 0 ? AppTheme.accentStatusActive : AppTheme.textMuted,
              ),
              const SizedBox(width: 6),
              Text(
                atreyCount > 0
                    ? '$atreyCount Atrey cards active in memory'
                    : 'Atrey assistant standing by',
                style: TextStyle(
                  fontSize: 11,
                  fontWeight: FontWeight.w500,
                  color: atreyCount > 0 ? AppTheme.accentStatusActive : AppTheme.textMuted,
                ),
              ),
            ],
          ),

          const SizedBox(height: 14),

          // Resume Button
          Align(
            alignment: Alignment.centerRight,
            child: ElevatedButton.icon(
              onPressed: () => widget.onResumeTask(task),
              style: ElevatedButton.styleFrom(
                backgroundColor: AppTheme.accentSlate,
                foregroundColor: Colors.white,
                elevation: 0,
                padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
              ),
              icon: const Text(
                'Resume Task',
                style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600),
              ),
              label: const Icon(AppIcons.arrowRight, size: 14),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildQuickLinkPill({
    required IconData icon,
    required String label,
    required String sublabel,
    required VoidCallback onTap,
  }) {
    return Expanded(
      child: GlassContainer(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
        borderRadius: AppTheme.radiusCard,
        backgroundColor: Colors.white.withValues(alpha: 0.85),
        onTap: onTap,
        child: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(8),
              decoration: BoxDecoration(
                color: AppTheme.accentPillBg,
                borderRadius: BorderRadius.circular(8),
              ),
              child: Icon(icon, size: 18, color: AppTheme.accentSlate),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    label,
                    style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600, color: AppTheme.textPrimary),
                  ),
                  Text(
                    sublabel,
                    style: const TextStyle(fontSize: 11, color: AppTheme.textMuted),
                  ),
                ],
              ),
            ),
            const Icon(AppIcons.chevronRight, size: 14, color: AppTheme.textMuted),
          ],
        ),
      ),
    );
  }
}
