import 'package:desktop_drop/desktop_drop.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:intl/intl.dart';
import 'package:uuid/uuid.dart';
import '../core/app_icons.dart';
import '../core/theme.dart';
import '../models/task_model.dart';
import '../models/session_log.dart';
import '../models/atrey_agent.dart';
import '../services/database_service.dart';
import '../services/vault_service.dart';
import '../services/atrey_agent_service.dart';
import '../widgets/glass_container.dart';
import '../widgets/icon_first_button.dart';
import '../widgets/atrey_card_widget.dart';

enum DualWorkspaceMode {
  split,
  documentOnly,
  logsOnly,
  atreyAssist,
}

class FocusRoom extends StatefulWidget {
  final TaskModel? activeTask;
  final Function(TaskModel) onTaskUpdated;
  final VoidCallback? onBackToHome;
  final DualWorkspaceMode? initialMode;
  final Function(DualWorkspaceMode)? onModeChanged;

  const FocusRoom({
    super.key,
    required this.activeTask,
    required this.onTaskUpdated,
    this.onBackToHome,
    this.initialMode,
    this.onModeChanged,
  });

  @override
  State<FocusRoom> createState() => _FocusRoomState();
}

class _FocusRoomState extends State<FocusRoom> {
  late TextEditingController _docController;
  late TextEditingController _logInputController;
  List<SessionLog> _logs = [];
  DualWorkspaceMode _mode = DualWorkspaceMode.split;
  bool _isDraggingFile = false;
  bool _splitSideShowsAtrey = false;

  // Atrey Assistant Integrated State
  final List<TextEditingController> _goalControllers = [];
  List<AtreyCard> _currentCards = [];
  List<AtreyRun> _historyRuns = [];
  bool _isAtreyRunning = false;
  String _atreyStatusMessage = 'Atrey is ready to assist.';
  bool _showPastHistory = false;
  String? _currentRunId;
  bool _isGoalsPanelCollapsed = false;
  final Set<String> _deepDivingCardIds = {};

  @override
  void initState() {
    super.initState();
    _mode = widget.initialMode ?? DualWorkspaceMode.split;
    _docController = TextEditingController(text: widget.activeTask?.documentContent ?? '');
    _logInputController = TextEditingController();
    _loadTaskContext();
  }

  @override
  void didUpdateWidget(covariant FocusRoom oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.initialMode != null && widget.initialMode != _mode) {
      _mode = widget.initialMode!;
    }
    if (oldWidget.activeTask?.id != widget.activeTask?.id) {
      _docController.text = widget.activeTask?.documentContent ?? '';
      _loadTaskContext();
    }
  }

  @override
  void dispose() {
    _docController.dispose();
    _logInputController.dispose();
    for (var c in _goalControllers) {
      c.dispose();
    }
    super.dispose();
  }

  void _loadTaskContext() {
    if (widget.activeTask == null) return;
    final taskId = widget.activeTask!.id;

    // Load logs
    final logs = DatabaseService.instance.getSessionLogs(taskId);

    // Load Atrey Current Run & History (Task-Isolated)
    final currentRun = DatabaseService.instance.getCurrentAtreyRun(taskId);
    final history = DatabaseService.instance.getAtreyHistoryRuns(taskId);

    setState(() {
      _logs = logs;
      _currentCards = currentRun?.cards ?? [];
      _currentRunId = currentRun?.id;
      _historyRuns = history.where((r) => !r.isCurrent).toList();
    });

    _initializeTaskGoals();
  }

  void _initializeTaskGoals() {
    for (var c in _goalControllers) {
      c.dispose();
    }
    _goalControllers.clear();

    final title = widget.activeTask?.title.toLowerCase() ?? '';
    if (title.contains('chandelier')) {
      _goalControllers.add(TextEditingController(text: 'Identify historical eras for antique chandeliers and their stylistic signatures.'));
      _goalControllers.add(TextEditingController(text: 'Examine Ormolu casting metallurgy and Bohemian crystal lapidary cutting.'));
      _goalControllers.add(TextEditingController(text: 'Establish authentication markers and methods to detect reproductions.'));
      _goalControllers.add(TextEditingController(text: 'Structure essay outline and assemble primary museum bibliography.'));
    } else {
      _goalControllers.add(TextEditingController(text: 'Map core requirements and historical antecedents.'));
      _goalControllers.add(TextEditingController(text: 'Investigate technical execution details and key materials.'));
      _goalControllers.add(TextEditingController(text: 'Synthesize actionable conclusions into essay structure.'));
    }
  }

  void _saveDocument() {
    if (widget.activeTask == null) return;
    final updated = widget.activeTask!.copyWith(
      documentContent: _docController.text,
      updatedAt: DateTime.now(),
    );
    DatabaseService.instance.updateTask(updated);
    widget.onTaskUpdated(updated);
  }

  void _addLogEntry() {
    final text = _logInputController.text.trim();
    if (text.isEmpty || widget.activeTask == null) return;

    final log = SessionLog(
      id: const Uuid().v4(),
      taskId: widget.activeTask!.id,
      timestamp: DateTime.now(),
      message: text,
    );

    DatabaseService.instance.addSessionLog(log);
    _logInputController.clear();

    final updated = widget.activeTask!.copyWith(
      lastSessionAt: log.timestamp,
      updatedAt: DateTime.now(),
    );
    widget.onTaskUpdated(updated);

    setState(() {
      _logs = DatabaseService.instance.getSessionLogs(widget.activeTask!.id);
    });
  }

  Future<void> _handleFileDrop(DropDoneDetails details) async {
    if (widget.activeTask == null) return;
    final List<String> newPaths = List.from(widget.activeTask!.assetPaths);

    for (final file in details.files) {
      final savedPath = await VaultService.instance.copyAssetToTask(widget.activeTask!.id, file.path);
      if (savedPath.isNotEmpty && !newPaths.contains(savedPath)) {
        newPaths.add(savedPath);
      }
    }

    final updated = widget.activeTask!.copyWith(assetPaths: newPaths);
    await DatabaseService.instance.updateTask(updated);
    widget.onTaskUpdated(updated);
  }

  // --- Atrey Live Groq Runner & Auto-Save History ---

  Future<void> _runAtreyLive() async {
    final objectives = _goalControllers.map((c) => c.text.trim()).where((t) => t.isNotEmpty).toList();
    if (objectives.isEmpty || widget.activeTask == null) return;

    setState(() {
      _isAtreyRunning = true;
      _atreyStatusMessage = 'Atrey collective: Calling Groq LPU engine for live synthesis...';
    });

    final task = widget.activeTask!;
    final cards = await AtreyAgentService.instance.executeResearch(
      taskTitle: task.title,
      goalObjectives: objectives,
    );

    final now = DateTime.now();
    final runId = const Uuid().v4();
    final firstGoalSnippet = objectives.first.length > 35 ? '${objectives.first.substring(0, 35)}...' : objectives.first;

    final newRun = AtreyRun(
      id: runId,
      taskId: task.id,
      taskTitle: task.title,
      runTitle: firstGoalSnippet,
      cards: cards,
      createdAt: now,
      isCurrent: true,
    );

    // Auto-save to SQLite and Task Vault on disk
    await DatabaseService.instance.saveAtreyRun(newRun);

    // Refresh history
    final history = DatabaseService.instance.getAtreyHistoryRuns(task.id);

    setState(() {
      _currentCards = cards;
      _currentRunId = runId;
      _historyRuns = history.where((r) => !r.isCurrent).toList();
      _isAtreyRunning = false;
      _atreyStatusMessage = 'Atrey synthesis complete: ${cards.length} modular cards auto-saved.';
    });
  }

  Future<void> _handleDigDeeper(AtreyCard sourceCard, [String? subQuestion]) async {
    if (widget.activeTask == null) return;

    setState(() {
      _deepDivingCardIds.add(sourceCard.id);
      _atreyStatusMessage = 'Atrey: Querying Groq LPU for in-depth breakdown on "${sourceCard.headline}"...';
    });

    final inDepth = await AtreyAgentService.instance.fetchDeepDiveContent(
      taskTitle: widget.activeTask!.title,
      sourceCard: sourceCard,
      specificAngle: subQuestion,
    );

    setState(() {
      _deepDivingCardIds.remove(sourceCard.id);
      if (inDepth != null && inDepth.isNotEmpty) {
        sourceCard.detailedContent = inDepth;
        sourceCard.isExpanded = true;
        _atreyStatusMessage = 'In-depth analysis loaded and auto-saved for Goal 0${sourceCard.goalNumber}.';
      } else {
        _atreyStatusMessage = 'Could not fetch deep dive from Groq LPU. Check network or key limits.';
      }
    });

    if (_currentRunId != null) {
      await DatabaseService.instance.updateAtreyCards(_currentRunId!, _currentCards);
    }
  }

  void _pinCardToDocument(AtreyCard card) {
    if (widget.activeTask == null) return;

    setState(() {
      card.isPinned = !card.isPinned;
    });

    if (card.isPinned) {
      final inDepth = card.detailedContent.trim().isNotEmpty
          ? '\n\n**In-Depth Analysis & Evidence:**\n${card.detailedContent}\n'
          : '\n';
      final appendText = '\n\n### ${card.headline}\n${card.summary}$inDepth';
      _docController.text = _docController.text + appendText;
      _saveDocument();

      if (_currentRunId != null) {
        DatabaseService.instance.updateAtreyCards(_currentRunId!, _currentCards);
      }

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Pinned "${card.headline}" directly into Document Canvas.'),
          behavior: SnackBarBehavior.floating,
          duration: const Duration(seconds: 2),
        ),
      );
    } else {
      if (_currentRunId != null) {
        DatabaseService.instance.updateAtreyCards(_currentRunId!, _currentCards);
      }
    }
  }

  Future<void> _restorePastRun(AtreyRun run) async {
    if (widget.activeTask == null) return;

    await DatabaseService.instance.restoreRunAsCurrent(widget.activeTask!.id, run.id);
    final history = DatabaseService.instance.getAtreyHistoryRuns(widget.activeTask!.id);

    setState(() {
      _currentCards = run.cards;
      _currentRunId = run.id;
      _historyRuns = history.where((r) => !r.isCurrent).toList();
      _showPastHistory = false;
      _atreyStatusMessage = 'Restored past run "${run.runTitle}" to current workspace.';
    });
  }

  @override
  Widget build(BuildContext context) {
    final task = widget.activeTask;

    if (task == null) {
      return Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: const [
            Icon(AppIcons.focus, size: 40, color: AppTheme.textMuted),
            SizedBox(height: 14),
            Text(
              'No active task selected',
              style: TextStyle(fontSize: 16, fontWeight: FontWeight.w600, color: AppTheme.textPrimary),
            ),
            SizedBox(height: 6),
            Text(
              'Select a task from the Library or Quick Launch to enter the Focus Room.',
              style: TextStyle(fontSize: 13, color: AppTheme.textSecondary),
            ),
          ],
        ),
      );
    }

    return CallbackShortcuts(
      bindings: {
        const SingleActivator(LogicalKeyboardKey.digit1, control: true): () {
          setState(() => _mode = DualWorkspaceMode.split);
        },
        const SingleActivator(LogicalKeyboardKey.digit2, control: true): () {
          setState(() => _mode = DualWorkspaceMode.documentOnly);
        },
        const SingleActivator(LogicalKeyboardKey.digit3, control: true): () {
          setState(() => _mode = DualWorkspaceMode.logsOnly);
        },
        const SingleActivator(LogicalKeyboardKey.digit4, control: true): () {
          setState(() => _mode = DualWorkspaceMode.atreyAssist);
        },
        const SingleActivator(LogicalKeyboardKey.keyJ, control: true): () {
          setState(() => _splitSideShowsAtrey = !_splitSideShowsAtrey);
        },
        const SingleActivator(LogicalKeyboardKey.keyR, control: true): () {
          if (!_isAtreyRunning) _runAtreyLive();
        },
      },
      child: Focus(
        autofocus: true,
        child: DropTarget(
          onDragEntered: (_) => setState(() => _isDraggingFile = true),
          onDragExited: (_) => setState(() => _isDraggingFile = false),
          onDragDone: (details) {
            setState(() => _isDraggingFile = false);
            _handleFileDrop(details);
          },
          child: Stack(
            children: [
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 28.0, vertical: 20.0),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    // Top Task Header Bar
                    _buildTaskHeader(task),

                    const SizedBox(height: 14),

                    // Attached Assets Strip
                    _buildAssetStrip(task),

                    const SizedBox(height: 14),

                    // Main Unified Workspace Body
                    Expanded(
                      child: _buildWorkspaceBody(task),
                    ),
                  ],
                ),
              ),

              if (_isDraggingFile)
                Positioned.fill(
                  child: Container(
                    color: AppTheme.accentSlate.withValues(alpha: 0.12),
                    child: Center(
                      child: GlassContainer(
                        padding: const EdgeInsets.symmetric(horizontal: 28, vertical: 20),
                        child: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: const [
                            Icon(AppIcons.paperclip, size: 22, color: AppTheme.accentSlate),
                            SizedBox(width: 12),
                            Text(
                              'Drop file to attach into task vault',
                              style: TextStyle(fontSize: 14, fontWeight: FontWeight.w600, color: AppTheme.textPrimary),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildTaskHeader(TaskModel task) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  if (widget.onBackToHome != null) ...[
                    InkWell(
                      onTap: widget.onBackToHome,
                      borderRadius: BorderRadius.circular(6),
                      child: Container(
                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                        decoration: BoxDecoration(
                          color: Colors.white,
                          borderRadius: BorderRadius.circular(6),
                          border: Border.all(color: AppTheme.glassBorderDark),
                        ),
                        child: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: const [
                            Icon(AppIcons.home, size: 12, color: AppTheme.accentSlate),
                            SizedBox(width: 5),
                            Text(
                              'Home',
                              style: TextStyle(
                                fontSize: 10,
                                fontWeight: FontWeight.w700,
                                letterSpacing: 0.5,
                                color: AppTheme.accentSlate,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                    const SizedBox(width: 8),
                  ],
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
                    decoration: BoxDecoration(
                      color: AppTheme.accentPillBg,
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Text(
                      task.status.label.toUpperCase(),
                      style: const TextStyle(
                        fontSize: 10,
                        fontWeight: FontWeight.w700,
                        letterSpacing: 0.8,
                        color: AppTheme.textSecondary,
                      ),
                    ),
                  ),
                  const SizedBox(width: 10),
                  if (task.lastSessionAt != null)
                    Text(
                      'Last worked: ${DateFormat('MMM d, HH:mm').format(task.lastSessionAt!)}',
                      style: const TextStyle(fontSize: 11, color: AppTheme.textMuted),
                    ),
                ],
              ),
              const SizedBox(height: 8),
              Text(
                task.title,
                style: const TextStyle(
                  fontSize: 22,
                  fontWeight: FontWeight.w700,
                  letterSpacing: -0.4,
                  color: AppTheme.textPrimary,
                ),
              ),
            ],
          ),
        ),

        // Workspace Mode Selector (Integrated Document, Log, Atrey, Split)
        Container(
          padding: const EdgeInsets.all(3),
          decoration: BoxDecoration(
            color: AppTheme.ceramicElevated,
            borderRadius: BorderRadius.circular(10),
            border: Border.all(color: AppTheme.ceramicBorder),
          ),
          child: Row(
            children: [
              _modeButton(DualWorkspaceMode.split, AppIcons.columns, 'Split View (Ctrl+1)'),
              _modeButton(DualWorkspaceMode.documentOnly, AppIcons.document, 'Document Canvas (Ctrl+2)'),
              _modeButton(DualWorkspaceMode.logsOnly, AppIcons.history, 'Session Micro-Log (Ctrl+3)'),
              _modeButton(DualWorkspaceMode.atreyAssist, AppIcons.atrey, 'Atrey Assistant (Ctrl+4)'),
            ],
          ),
        ),
      ],
    );
  }

  Widget _modeButton(DualWorkspaceMode mode, IconData icon, String tooltip) {
    final isSelected = _mode == mode;
    return IconFirstButton(
      icon: icon,
      tooltip: tooltip,
      isActive: isSelected,
      size: 32,
      iconSize: 15,
      onTap: () {
        setState(() => _mode = mode);
        widget.onModeChanged?.call(mode);
      },
    );
  }

  Widget _buildAssetStrip(TaskModel task) {
    return GlassContainer(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
      borderRadius: AppTheme.radiusCard,
      child: Row(
        children: [
          const Icon(AppIcons.paperclip, size: 15, color: AppTheme.textSecondary),
          const SizedBox(width: 8),
          const Text(
            'Assets:',
            style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: AppTheme.textSecondary),
          ),
          const SizedBox(width: 10),
          if (task.assetPaths.isEmpty)
            const Expanded(
              child: Text(
                'Drop images, PDFs, or files here to bind to this task',
                style: TextStyle(fontSize: 11.5, color: AppTheme.textMuted),
              ),
            )
          else
            Expanded(
              child: SizedBox(
                height: 28,
                child: ListView.builder(
                  scrollDirection: Axis.horizontal,
                  itemCount: task.assetPaths.length,
                  itemBuilder: (context, index) {
                    final path = task.assetPaths[index];
                    final name = path.split('/').last;
                    return Padding(
                      padding: const EdgeInsets.only(right: 8.0),
                      child: InkWell(
                        onTap: () => VaultService.instance.openInDefaultApp(path),
                        onLongPress: () => VaultService.instance.revealInFileManager(path),
                        borderRadius: BorderRadius.circular(6),
                        child: Container(
                          padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
                          decoration: BoxDecoration(
                            color: Colors.white,
                            borderRadius: BorderRadius.circular(6),
                            border: Border.all(color: AppTheme.glassBorderDark),
                          ),
                          child: Row(
                            children: [
                              const Icon(AppIcons.document, size: 12, color: AppTheme.textSecondary),
                              const SizedBox(width: 6),
                              Text(
                                name,
                                style: const TextStyle(fontSize: 11.5, color: AppTheme.textPrimary),
                              ),
                            ],
                          ),
                        ),
                      ),
                    );
                  },
                ),
              ),
            ),
          IconFirstButton(
            icon: AppIcons.external,
            tooltip: 'Open Task Vault in Linux',
            size: 28,
            iconSize: 14,
            onTap: () => VaultService.instance.revealInFileManager(
              VaultService.instance.getTaskDirectory(task.id).path,
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildWorkspaceBody(TaskModel task) {
    switch (_mode) {
      case DualWorkspaceMode.documentOnly:
        return _buildDocumentEditor();
      case DualWorkspaceMode.logsOnly:
        return _buildSessionLogTimeline();
      case DualWorkspaceMode.atreyAssist:
        return _buildAtreyIntegratedWorkspace();
      case DualWorkspaceMode.split:
        return Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(flex: 3, child: _buildDocumentEditor()),
            const SizedBox(width: 16),
            Expanded(
              flex: 2,
              child: Column(
                children: [
                  Container(
                    margin: const EdgeInsets.only(bottom: 8),
                    padding: const EdgeInsets.all(3),
                    decoration: BoxDecoration(
                      color: AppTheme.ceramicElevated,
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(color: AppTheme.ceramicBorder),
                    ),
                    child: Row(
                      children: [
                        Expanded(
                          child: InkWell(
                            onTap: () => setState(() => _splitSideShowsAtrey = false),
                            borderRadius: BorderRadius.circular(6),
                            child: Container(
                              padding: const EdgeInsets.symmetric(vertical: 5),
                              decoration: BoxDecoration(
                                color: !_splitSideShowsAtrey ? Colors.white : Colors.transparent,
                                borderRadius: BorderRadius.circular(6),
                              ),
                              child: Center(
                                child: Row(
                                  mainAxisSize: MainAxisSize.min,
                                  children: [
                                    Icon(
                                      AppIcons.history,
                                      size: 13,
                                      color: !_splitSideShowsAtrey ? AppTheme.accentSlate : AppTheme.textMuted,
                                    ),
                                    const SizedBox(width: 6),
                                    Text(
                                      'Session Micro-Logs',
                                      style: TextStyle(
                                        fontSize: 11,
                                        fontWeight: FontWeight.w600,
                                        color: !_splitSideShowsAtrey ? AppTheme.textPrimary : AppTheme.textMuted,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ),
                          ),
                        ),
                        Expanded(
                          child: InkWell(
                            onTap: () => setState(() => _splitSideShowsAtrey = true),
                            borderRadius: BorderRadius.circular(6),
                            child: Container(
                              padding: const EdgeInsets.symmetric(vertical: 5),
                              decoration: BoxDecoration(
                                color: _splitSideShowsAtrey ? Colors.white : Colors.transparent,
                                borderRadius: BorderRadius.circular(6),
                              ),
                              child: Center(
                                child: Row(
                                  mainAxisSize: MainAxisSize.min,
                                  children: [
                                    Icon(
                                      AppIcons.atrey,
                                      size: 13,
                                      color: _splitSideShowsAtrey ? AppTheme.accentSlate : AppTheme.textMuted,
                                    ),
                                    const SizedBox(width: 6),
                                    Text(
                                      'Atrey Cards (${_currentCards.length})',
                                      style: TextStyle(
                                        fontSize: 11,
                                        fontWeight: FontWeight.w600,
                                        color: _splitSideShowsAtrey ? AppTheme.textPrimary : AppTheme.textMuted,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                  Expanded(
                    child: _splitSideShowsAtrey
                        ? _buildAtreySplitSidePanel()
                        : _buildSessionLogTimeline(),
                  ),
                ],
              ),
            ),
          ],
        );
    }
  }

  Widget _buildAtreySplitSidePanel() {
    return GlassContainer(
      padding: const EdgeInsets.all(14),
      borderRadius: AppTheme.radiusCard,
      backgroundColor: Colors.white.withValues(alpha: 0.92),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Row(
                children: [
                  const Icon(AppIcons.atrey, size: 14, color: AppTheme.accentSlate),
                  const SizedBox(width: 6),
                  const Text(
                    'Atrey Assistant Cards',
                    style: TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: AppTheme.textPrimary),
                  ),
                ],
              ),
              Row(
                children: [
                  if (_historyRuns.isNotEmpty) ...[
                    InkWell(
                      onTap: () => setState(() => _showPastHistory = !_showPastHistory),
                      borderRadius: BorderRadius.circular(6),
                      child: Container(
                        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 3),
                        decoration: BoxDecoration(
                          color: _showPastHistory ? AppTheme.accentSlate : AppTheme.ceramicBackground,
                          borderRadius: BorderRadius.circular(6),
                        ),
                        child: Text(
                          '${_historyRuns.length} Past',
                          style: TextStyle(
                            fontSize: 10,
                            fontWeight: FontWeight.w600,
                            color: _showPastHistory ? Colors.white : AppTheme.textSecondary,
                          ),
                        ),
                      ),
                    ),
                    const SizedBox(width: 6),
                  ],
                  ElevatedButton(
                    onPressed: _isAtreyRunning ? null : _runAtreyLive,
                    style: ElevatedButton.styleFrom(
                      backgroundColor: AppTheme.accentSlate,
                      foregroundColor: Colors.white,
                      elevation: 0,
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                    ),
                    child: _isAtreyRunning
                        ? const SizedBox(
                            width: 12,
                            height: 12,
                            child: CircularProgressIndicator(strokeWidth: 1.5, color: Colors.white),
                          )
                        : const Text('Run Groq LPU', style: TextStyle(fontSize: 10.5, fontWeight: FontWeight.w600)),
                  ),
                ],
              ),
            ],
          ),
          const SizedBox(height: 10),
          const Divider(height: 1, color: AppTheme.ceramicBorder),
          const SizedBox(height: 10),
          Expanded(
            child: _currentCards.isEmpty
                ? Center(
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Icon(AppIcons.atrey, size: 28, color: AppTheme.textMuted),
                        const SizedBox(height: 8),
                        const Text('No Atrey cards generated yet.', style: TextStyle(fontSize: 12, color: AppTheme.textMuted)),
                        const SizedBox(height: 8),
                        TextButton(
                          onPressed: _runAtreyLive,
                          child: const Text('Synthesize via Groq AI', style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600)),
                        ),
                      ],
                    ),
                  )
                : ListView.builder(
                    itemCount: _currentCards.length,
                    itemBuilder: (context, index) {
                      final card = _currentCards[index];
                      return Padding(
                        padding: const EdgeInsets.only(bottom: 12.0),
                        child: AtreyCardWidget(
                          card: card,
                          isDiggingDeeper: _deepDivingCardIds.contains(card.id),
                          onDigDeeper: ([prompt]) => _handleDigDeeper(card, prompt),
                          onPinToDoc: () => _pinCardToDocument(card),
                        ),
                      );
                    },
                  ),
          ),
        ],
      ),
    );
  }

  Widget _buildDocumentEditor() {
    return GlassContainer(
      padding: const EdgeInsets.all(18),
      borderRadius: AppTheme.radiusCard,
      backgroundColor: Colors.white.withValues(alpha: 0.92),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Row(
                children: [
                  Icon(AppIcons.document, size: 15, color: AppTheme.textSecondary),
                  SizedBox(width: 8),
                  Text(
                    'Document Canvas (Auto-saved)',
                    style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600, color: AppTheme.textPrimary),
                  ),
                ],
              ),
              Text(
                '${_docController.text.split(' ').where((w) => w.isNotEmpty).length} words',
                style: const TextStyle(fontSize: 11, color: AppTheme.textMuted),
              ),
            ],
          ),
          const SizedBox(height: 12),
          const Divider(height: 1, color: AppTheme.ceramicBorder),
          const SizedBox(height: 12),
          Expanded(
            child: TextField(
              controller: _docController,
              maxLines: null,
              expands: true,
              style: const TextStyle(
                fontSize: 13.5,
                height: 1.6,
                color: AppTheme.textPrimary,
              ),
              decoration: const InputDecoration(
                hintText: 'Start writing notes, outlines, or essay drafts freely...',
                hintStyle: TextStyle(color: AppTheme.textMuted, fontSize: 13),
                border: InputBorder.none,
              ),
              onChanged: (_) => _saveDocument(),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSessionLogTimeline() {
    return GlassContainer(
      padding: const EdgeInsets.all(18),
      borderRadius: AppTheme.radiusCard,
      backgroundColor: Colors.white.withValues(alpha: 0.92),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Row(
            children: [
              Icon(AppIcons.history, size: 15, color: AppTheme.textSecondary),
              SizedBox(width: 8),
              Text(
                'Session Micro-Log',
                style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600, color: AppTheme.textPrimary),
              ),
            ],
          ),
          const SizedBox(height: 12),

          // Log quick input
          Row(
            children: [
              Expanded(
                child: Container(
                  height: 36,
                  padding: const EdgeInsets.symmetric(horizontal: 12),
                  decoration: BoxDecoration(
                    color: AppTheme.ceramicBackground,
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: AppTheme.ceramicBorder),
                  ),
                  child: TextField(
                    controller: _logInputController,
                    onSubmitted: (_) => _addLogEntry(),
                    style: const TextStyle(fontSize: 12.5, color: AppTheme.textPrimary),
                    decoration: const InputDecoration(
                      hintText: 'Record milestone (press Enter)...',
                      hintStyle: TextStyle(fontSize: 12, color: AppTheme.textMuted),
                      border: InputBorder.none,
                      isDense: true,
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 8),
              IconFirstButton(
                icon: AppIcons.add,
                tooltip: 'Add Log Entry',
                size: 34,
                iconSize: 16,
                onTap: _addLogEntry,
              ),
            ],
          ),

          const SizedBox(height: 14),
          const Divider(height: 1, color: AppTheme.ceramicBorder),
          const SizedBox(height: 12),

          // Log entries list
          Expanded(
            child: _logs.isEmpty
                ? const Center(
                    child: Text(
                      'No session logs recorded yet.',
                      style: TextStyle(fontSize: 12, color: AppTheme.textMuted),
                    ),
                  )
                : ListView.builder(
                    itemCount: _logs.length,
                    itemBuilder: (context, index) {
                      final log = _logs[index];
                      return Padding(
                        padding: const EdgeInsets.only(bottom: 12.0),
                        child: Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              DateFormat('HH:mm').format(log.timestamp),
                              style: const TextStyle(
                                fontSize: 11,
                                fontWeight: FontWeight.w600,
                                color: AppTheme.textMuted,
                              ),
                            ),
                            const SizedBox(width: 10),
                            Container(
                              width: 6,
                              height: 6,
                              margin: const EdgeInsets.only(top: 5),
                              decoration: const BoxDecoration(
                                color: AppTheme.accentSlate,
                                shape: BoxShape.circle,
                              ),
                            ),
                            const SizedBox(width: 10),
                            Expanded(
                              child: Text(
                                log.message,
                                style: const TextStyle(
                                  fontSize: 12.5,
                                  color: AppTheme.textPrimary,
                                  height: 1.4,
                                ),
                              ),
                            ),
                          ],
                        ),
                      );
                    },
                  ),
          ),
        ],
      ),
    );
  }

  // --- Integrated Atrey Assistant Workspace ---

  Widget _buildAtreyIntegratedWorkspace() {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Left Column: Goals Input Panel
        if (_isGoalsPanelCollapsed)
          SizedBox(
            width: 44,
            child: GlassContainer(
              padding: const EdgeInsets.symmetric(vertical: 12),
              borderRadius: AppTheme.radiusCard,
              backgroundColor: Colors.white.withValues(alpha: 0.92),
              child: Column(
                children: [
                  IconFirstButton(
                    icon: AppIcons.arrowRight,
                    tooltip: 'Expand Goals Panel',
                    size: 30,
                    iconSize: 15,
                    onTap: () => setState(() => _isGoalsPanelCollapsed = false),
                  ),
                  const SizedBox(height: 16),
                  const RotatedBox(
                    quarterTurns: 3,
                    child: Text(
                      'GOALS (MAX 4)',
                      style: TextStyle(
                        fontSize: 10,
                        fontWeight: FontWeight.w700,
                        letterSpacing: 1.2,
                        color: AppTheme.textMuted,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          )
        else
          SizedBox(
            width: 340,
            child: GlassContainer(
              padding: const EdgeInsets.all(18),
              borderRadius: AppTheme.radiusCard,
              backgroundColor: Colors.white.withValues(alpha: 0.92),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      const Row(
                        children: [
                          Icon(AppIcons.atrey, size: 16, color: AppTheme.accentSlate),
                          SizedBox(width: 8),
                          Text(
                            'Atrey Goals (Max 4)',
                            style: TextStyle(
                              fontSize: 12.5,
                              fontWeight: FontWeight.w700,
                              color: AppTheme.textPrimary,
                            ),
                          ),
                        ],
                      ),
                      Row(
                        children: [
                          if (_goalControllers.length < 4)
                            IconFirstButton(
                              icon: AppIcons.add,
                              tooltip: 'Add Goal',
                              size: 26,
                              iconSize: 14,
                              onTap: () => setState(() => _goalControllers.add(TextEditingController())),
                            ),
                          const SizedBox(width: 4),
                          IconFirstButton(
                            icon: AppIcons.chevronLeft,
                            tooltip: 'Collapse Goals to Maximize Card Reading Space',
                            size: 26,
                            iconSize: 14,
                            onTap: () => setState(() => _isGoalsPanelCollapsed = true),
                          ),
                        ],
                      ),
                    ],
                  ),

                const SizedBox(height: 10),

                // Goals list
                Expanded(
                  child: ListView.builder(
                    itemCount: _goalControllers.length,
                    itemBuilder: (context, index) {
                      return Padding(
                        padding: const EdgeInsets.only(bottom: 8.0),
                        child: Container(
                          padding: const EdgeInsets.all(10),
                          decoration: BoxDecoration(
                            color: AppTheme.ceramicBackground,
                            borderRadius: BorderRadius.circular(8),
                            border: Border.all(color: AppTheme.ceramicBorder),
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Row(
                                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                children: [
                                  Text(
                                    'GOAL 0${index + 1}',
                                    style: const TextStyle(
                                      fontSize: 10,
                                      fontWeight: FontWeight.w700,
                                      color: AppTheme.textSecondary,
                                      letterSpacing: 0.5,
                                    ),
                                  ),
                                  if (_goalControllers.length > 1)
                                    InkWell(
                                      onTap: () {
                                        setState(() {
                                          final c = _goalControllers.removeAt(index);
                                          c.dispose();
                                        });
                                      },
                                      child: const Icon(AppIcons.remove, size: 13, color: AppTheme.textMuted),
                                    ),
                                ],
                              ),
                              const SizedBox(height: 4),
                              TextField(
                                controller: _goalControllers[index],
                                maxLines: 2,
                                style: const TextStyle(fontSize: 12, color: AppTheme.textPrimary),
                                decoration: const InputDecoration(
                                  hintText: 'Enter specific goal...',
                                  hintStyle: TextStyle(fontSize: 11.5, color: AppTheme.textMuted),
                                  border: InputBorder.none,
                                  isDense: true,
                                  contentPadding: EdgeInsets.zero,
                                ),
                              ),
                            ],
                          ),
                        ),
                      );
                    },
                  ),
                ),

                const SizedBox(height: 10),
                const Divider(height: 1, color: AppTheme.ceramicBorder),
                const SizedBox(height: 10),

                // Execute Button
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton.icon(
                    onPressed: _isAtreyRunning ? null : _runAtreyLive,
                    style: ElevatedButton.styleFrom(
                      backgroundColor: AppTheme.accentSlate,
                      foregroundColor: Colors.white,
                      elevation: 0,
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                      padding: const EdgeInsets.symmetric(vertical: 11),
                    ),
                    icon: _isAtreyRunning
                        ? const SizedBox(
                            width: 13,
                            height: 13,
                            child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                          )
                        : const Icon(AppIcons.play, size: 14),
                    label: Text(
                      _isAtreyRunning ? 'Atrey Synthesizing (Groq)...' : 'Run Atrey via Groq LPU',
                      style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),

        const SizedBox(width: 16),

        // Right Column: Active Cards & Past Cooked-Up History
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // Top Bar: Status + Past History Toggle
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(8),
                  border: Border.all(color: AppTheme.glassBorderDark),
                ),
                child: Row(
                  children: [
                    Icon(
                      _isAtreyRunning ? AppIcons.loader : AppIcons.atrey,
                      size: 14,
                      color: _isAtreyRunning ? AppTheme.accentStatusActive : AppTheme.accentSlate,
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        _atreyStatusMessage,
                        style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w500, color: AppTheme.textPrimary),
                      ),
                    ),
                    if (_historyRuns.isNotEmpty)
                      InkWell(
                        onTap: () => setState(() => _showPastHistory = !_showPastHistory),
                        borderRadius: BorderRadius.circular(6),
                        child: Container(
                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                          decoration: BoxDecoration(
                            color: _showPastHistory ? AppTheme.accentSlate : AppTheme.ceramicBackground,
                            borderRadius: BorderRadius.circular(6),
                          ),
                          child: Row(
                            children: [
                              Icon(
                                AppIcons.history,
                                size: 12,
                                color: _showPastHistory ? Colors.white : AppTheme.textSecondary,
                              ),
                              const SizedBox(width: 6),
                              Text(
                                '${_historyRuns.length} Past Runs',
                                style: TextStyle(
                                  fontSize: 11,
                                  fontWeight: FontWeight.w600,
                                  color: _showPastHistory ? Colors.white : AppTheme.textSecondary,
                                ),
                              ),
                            ],
                          ),
                        ),
                      ),
                  ],
                ),
              ),

              const SizedBox(height: 12),

              // Past History Accordion View (if toggled)
              if (_showPastHistory) ...[
                Container(
                  padding: const EdgeInsets.all(12),
                  margin: const EdgeInsets.only(bottom: 12),
                  decoration: BoxDecoration(
                    color: Colors.white.withValues(alpha: 0.95),
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(color: AppTheme.ceramicBorder),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'PAST COOKED-UP HISTORY (Auto-Saved in Vault)',
                        style: TextStyle(
                          fontSize: 10.5,
                          fontWeight: FontWeight.w700,
                          letterSpacing: 0.6,
                          color: AppTheme.textMuted,
                        ),
                      ),
                      const SizedBox(height: 8),
                      ..._historyRuns.map((run) => Padding(
                            padding: const EdgeInsets.only(bottom: 6.0),
                            child: InkWell(
                              onTap: () => _restorePastRun(run),
                              borderRadius: BorderRadius.circular(6),
                              child: Container(
                                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                                decoration: BoxDecoration(
                                  color: AppTheme.ceramicBackground,
                                  borderRadius: BorderRadius.circular(6),
                                ),
                                child: Row(
                                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                  children: [
                                    Expanded(
                                      child: Text(
                                        '${run.runTitle} (${run.cards.length} cards)',
                                        style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w500, color: AppTheme.textPrimary),
                                      ),
                                    ),
                                    Text(
                                      DateFormat('MMM d, HH:mm').format(run.createdAt),
                                      style: const TextStyle(fontSize: 10.5, color: AppTheme.textMuted),
                                    ),
                                    const SizedBox(width: 8),
                                    const Icon(AppIcons.arrowRight, size: 12, color: AppTheme.accentSlate),
                                  ],
                                ),
                              ),
                            ),
                          )),
                    ],
                  ),
                ),
              ],

              // Current Cards List
              Expanded(
                child: _currentCards.isEmpty
                    ? Center(
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: const [
                            Icon(AppIcons.library, size: 36, color: AppTheme.textMuted),
                            SizedBox(height: 12),
                            Text(
                              'Awaiting Atrey execution',
                              style: TextStyle(fontSize: 15, fontWeight: FontWeight.w600, color: AppTheme.textPrimary),
                            ),
                            SizedBox(height: 4),
                            Text(
                              'Define up to 4 goals on the left and run Atrey via Groq LPU.',
                              style: TextStyle(fontSize: 12, color: AppTheme.textSecondary),
                            ),
                          ],
                        ),
                      )
                    : ListView.builder(
                        itemCount: _currentCards.length,
                        itemBuilder: (context, index) {
                          final card = _currentCards[index];
                          return AtreyCardWidget(
                            card: card,
                            isDiggingDeeper: _deepDivingCardIds.contains(card.id),
                            onPinToDoc: () => _pinCardToDocument(card),
                            onDigDeeper: ([subQ]) => _handleDigDeeper(card, subQ),
                          );
                        },
                      ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}
