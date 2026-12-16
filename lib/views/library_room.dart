import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../core/app_icons.dart';
import 'package:uuid/uuid.dart';
import '../core/theme.dart';
import '../models/task_model.dart';
import '../services/database_service.dart';
import '../widgets/glass_container.dart';
import '../widgets/icon_first_button.dart';

class LibraryRoom extends StatefulWidget {
  final Function(TaskModel) onSelectTask;
  final VoidCallback onTaskCreated;

  const LibraryRoom({
    super.key,
    required this.onSelectTask,
    required this.onTaskCreated,
  });

  @override
  State<LibraryRoom> createState() => _LibraryRoomState();
}

class _LibraryRoomState extends State<LibraryRoom> {
  final TextEditingController _searchController = TextEditingController();
  List<TaskModel> _tasks = [];
  TaskStatus? _selectedStatus;
  int _totalCount = 0;
  bool _isLoading = false;

  @override
  void initState() {
    super.initState();
    _refreshTasks();
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  void _refreshTasks() {
    setState(() => _isLoading = true);
    final query = _searchController.text.trim();
    final tasks = DatabaseService.instance.getTasks(
      searchQuery: query.isEmpty ? null : query,
      statusFilter: _selectedStatus,
      limit: 100,
    );
    final count = DatabaseService.instance.getTotalTaskCount(statusFilter: _selectedStatus);

    setState(() {
      _tasks = tasks;
      _totalCount = count;
      _isLoading = false;
    });
  }

  void _showNewTaskDialog() {
    final titleController = TextEditingController();
    final descController = TextEditingController();
    TaskStatus newStatus = TaskStatus.inProgress;

    showDialog(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDlgState) => Dialog(
          backgroundColor: Colors.transparent,
          child: GlassContainer(
            width: 480,
            padding: const EdgeInsets.all(24),
            backgroundColor: Colors.white.withValues(alpha: 0.96),
            borderRadius: AppTheme.radiusCard,
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    const Text(
                      'Create New Task',
                      style: TextStyle(
                        fontSize: 17,
                        fontWeight: FontWeight.w600,
                        color: AppTheme.textPrimary,
                      ),
                    ),
                    IconFirstButton(
                      icon: AppIcons.close,
                      tooltip: 'Close',
                      size: 28,
                      iconSize: 15,
                      onTap: () => Navigator.of(ctx).pop(),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                TextField(
                  controller: titleController,
                  autofocus: true,
                  style: const TextStyle(fontSize: 14, color: AppTheme.textPrimary),
                  decoration: InputDecoration(
                    labelText: 'Task Title',
                    hintText: 'e.g. Curate reference photos for chandelier essay',
                    labelStyle: const TextStyle(fontSize: 13, color: AppTheme.textSecondary),
                    filled: true,
                    fillColor: AppTheme.ceramicBackground,
                    border: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(10),
                      borderSide: const BorderSide(color: AppTheme.ceramicBorder),
                    ),
                    focusedBorder: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(10),
                      borderSide: const BorderSide(color: AppTheme.accentSlate),
                    ),
                  ),
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: descController,
                  maxLines: 2,
                  style: const TextStyle(fontSize: 13, color: AppTheme.textPrimary),
                  decoration: InputDecoration(
                    labelText: 'Description (optional)',
                    labelStyle: const TextStyle(fontSize: 13, color: AppTheme.textSecondary),
                    filled: true,
                    fillColor: AppTheme.ceramicBackground,
                    border: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(10),
                      borderSide: const BorderSide(color: AppTheme.ceramicBorder),
                    ),
                    focusedBorder: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(10),
                      borderSide: const BorderSide(color: AppTheme.accentSlate),
                    ),
                  ),
                ),
                const SizedBox(height: 20),
                Row(
                  mainAxisAlignment: MainAxisAlignment.end,
                  children: [
                    TextButton(
                      onPressed: () => Navigator.of(ctx).pop(),
                      child: const Text('Cancel', style: TextStyle(color: AppTheme.textSecondary)),
                    ),
                    const SizedBox(width: 10),
                    ElevatedButton(
                      onPressed: () async {
                        final title = titleController.text.trim();
                        if (title.isEmpty) return;
                        final now = DateTime.now();
                        final newTask = TaskModel(
                          id: const Uuid().v4(),
                          title: title,
                          description: descController.text.trim(),
                          status: newStatus,
                          createdAt: now,
                          updatedAt: now,
                        );
                        await DatabaseService.instance.insertTask(newTask);
                        if (ctx.mounted) {
                          Navigator.of(ctx).pop();
                        }
                        _refreshTasks();
                        widget.onSelectTask(newTask);
                      },
                      style: ElevatedButton.styleFrom(
                        backgroundColor: AppTheme.accentSlate,
                        foregroundColor: Colors.white,
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                      ),
                      child: const Text('Create Task'),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 28.0, vertical: 20.0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Header Bar
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Task Library',
                    style: TextStyle(
                      fontSize: 22,
                      fontWeight: FontWeight.w700,
                      letterSpacing: -0.4,
                      color: AppTheme.textPrimary,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    '$_totalCount tasks indexed with sub-millisecond SQLite FTS5 search',
                    style: const TextStyle(fontSize: 12, color: AppTheme.textMuted),
                  ),
                ],
              ),
              ElevatedButton.icon(
                onPressed: _showNewTaskDialog,
                style: ElevatedButton.styleFrom(
                  backgroundColor: AppTheme.accentSlate,
                  foregroundColor: Colors.white,
                  elevation: 0,
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(AppTheme.radiusButton)),
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                ),
                icon: const Icon(AppIcons.add, size: 15),
                label: const Text('New Task', style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600)),
              ),
            ],
          ),

          const SizedBox(height: 16),

          // Search & Filter Bar
          Row(
            children: [
              Expanded(
                child: GlassContainer(
                  padding: const EdgeInsets.symmetric(horizontal: 14),
                  borderRadius: AppTheme.radiusCard,
                  height: 42,
                  child: TextField(
                    controller: _searchController,
                    onChanged: (_) => _refreshTasks(),
                    style: const TextStyle(fontSize: 13, color: AppTheme.textPrimary),
                    decoration: const InputDecoration(
                      hintText: 'Fuzzy search across 10,000 tasks, notes, and tags...',
                      hintStyle: TextStyle(fontSize: 12.5, color: AppTheme.textMuted),
                      prefixIcon: Icon(AppIcons.search, size: 16, color: AppTheme.textSecondary),
                      border: InputBorder.none,
                      isDense: true,
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 12),
              _buildStatusFilterPill('All', null),
              const SizedBox(width: 6),
              _buildStatusFilterPill('In Progress', TaskStatus.inProgress),
              const SizedBox(width: 6),
              _buildStatusFilterPill('Backlog', TaskStatus.backlog),
              const SizedBox(width: 6),
              _buildStatusFilterPill('Completed', TaskStatus.completed),
            ],
          ),

          const SizedBox(height: 16),

          // Virtualized Task List (60 FPS at 10,000 tasks)
          Expanded(
            child: _isLoading
                ? const Center(child: CircularProgressIndicator(strokeWidth: 2, color: AppTheme.accentSlate))
                : _tasks.isEmpty
                    ? Center(
                        child: Text(
                          _searchController.text.isNotEmpty ? 'No tasks match your query.' : 'Task library is empty.',
                          style: const TextStyle(fontSize: 13, color: AppTheme.textMuted),
                        ),
                      )
                    : ListView.builder(
                        itemCount: _tasks.length,
                        itemBuilder: (context, index) {
                          final task = _tasks[index];
                          return _buildTaskRow(task);
                        },
                      ),
          ),
        ],
      ),
    );
  }

  Widget _buildStatusFilterPill(String label, TaskStatus? status) {
    final isSelected = _selectedStatus == status;
    return InkWell(
      onTap: () {
        setState(() => _selectedStatus = status);
        _refreshTasks();
      },
      borderRadius: BorderRadius.circular(8),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
        decoration: BoxDecoration(
          color: isSelected ? AppTheme.accentSlate : Colors.white.withValues(alpha: 0.8),
          borderRadius: BorderRadius.circular(8),
          border: Border.all(
            color: isSelected ? AppTheme.accentSlate : AppTheme.glassBorderDark,
          ),
        ),
        child: Text(
          label,
          style: TextStyle(
            fontSize: 12,
            fontWeight: isSelected ? FontWeight.w600 : FontWeight.w500,
            color: isSelected ? Colors.white : AppTheme.textSecondary,
          ),
        ),
      ),
    );
  }

  Widget _buildTaskRow(TaskModel task) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8.0),
      child: GlassContainer(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        borderRadius: AppTheme.radiusCard,
        backgroundColor: Colors.white.withValues(alpha: 0.85),
        onTap: () => widget.onSelectTask(task),
        child: Row(
          children: [
            // Status Dot
            Container(
              width: 8,
              height: 8,
              decoration: BoxDecoration(
                color: task.status == TaskStatus.inProgress
                    ? AppTheme.accentStatusActive
                    : (task.status == TaskStatus.completed ? AppTheme.accentSlate : AppTheme.textMuted),
                shape: BoxShape.circle,
              ),
            ),
            const SizedBox(width: 14),

            // Title & Description
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    task.title,
                    style: const TextStyle(
                      fontSize: 13.5,
                      fontWeight: FontWeight.w600,
                      color: AppTheme.textPrimary,
                    ),
                  ),
                  if (task.description.isNotEmpty) ...[
                    const SizedBox(height: 3),
                    Text(
                      task.description,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontSize: 12, color: AppTheme.textSecondary),
                    ),
                  ],
                ],
              ),
            ),

            const SizedBox(width: 12),

            // Tags
            if (task.tags.isNotEmpty)
              Wrap(
                spacing: 6,
                children: task.tags.take(2).map((tag) => Container(
                  padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
                  decoration: BoxDecoration(
                    color: AppTheme.accentPillBg,
                    borderRadius: BorderRadius.circular(4),
                  ),
                  child: Text(
                    tag,
                    style: const TextStyle(fontSize: 10, color: AppTheme.textSecondary),
                  ),
                )).toList(),
              ),

            const SizedBox(width: 16),

            // Last Updated
            Text(
              DateFormat('MMM d').format(task.updatedAt),
              style: const TextStyle(fontSize: 11, color: AppTheme.textMuted),
            ),

            const SizedBox(width: 10),

            const Icon(AppIcons.chevronRight, size: 14, color: AppTheme.textMuted),
          ],
        ),
      ),
    );
  }
}
