import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../core/app_icons.dart';
import '../core/theme.dart';
import '../models/workspace_project.dart';
import '../services/rag_index_service.dart';
import '../services/workspace_mirror_service.dart';
import '../services/workspace_telemetry_service.dart';
import '../widgets/lab_brand_mark.dart';

/// QLinker v3.0 — Raycast/Spotlight Dual-Pane 0ms Offline Command Workbench.
/// Replaces the old mostly-empty chat box with instant ranked matches + live side inspector.
class QLinkerRoom extends StatefulWidget {
  final ValueChanged<WorkspaceProject> onInspectProject;
  final ValueChanged<WorkspaceProject> onAskAiAboutProject;
  final ValueChanged<String>? onToast;

  const QLinkerRoom({
    super.key,
    required this.onInspectProject,
    required this.onAskAiAboutProject,
    this.onToast,
  });

  @override
  State<QLinkerRoom> createState() => _QLinkerRoomState();
}

class _QLinkerRoomState extends State<QLinkerRoom> {
  final _cmdCtrl = TextEditingController();
  final _focusNode = FocusNode();
  int _selectedIdx = 0;
  String _statusLine = '0 ms offline index ready — type any keyword or /verb';

  @override
  void initState() {
    super.initState();
    WorkspaceMirrorService.instance.projects.addListener(_onUpdate);
    WidgetsBinding.instance.addPostFrameCallback((_) => _focusNode.requestFocus());
  }

  @override
  void dispose() {
    WorkspaceMirrorService.instance.projects.removeListener(_onUpdate);
    _cmdCtrl.dispose();
    _focusNode.dispose();
    super.dispose();
  }

  void _onUpdate() {
    if (mounted) setState(() {});
  }

  void _toast(String msg) {
    if (widget.onToast != null) {
      widget.onToast!(msg);
    } else if (mounted) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));
    }
  }

  List<(WorkspaceProject, String)> _evaluateQuery(String raw) {
    final all = WorkspaceMirrorService.instance.projects.value;
    final q = raw.trim();
    final low = q.toLowerCase();

    if (q.isEmpty) {
      return all.map((p) => (p, p.hasManifest ? '${p.completionPct}%' : 'LIVE')).toList();
    }
    if (low == '/active') {
      return all
          .where((p) => p.status == 'active')
          .map((p) => (p, 'ACTIVE'))
          .toList();
    }
    if (low == '/launch' || low == '/launchables') {
      return all
          .where((p) => p.launchCmd.isNotEmpty)
          .map((p) => (p, 'RUNNABLE'))
          .toList();
    }
    if (low == '/missing') {
      return all
          .where((p) => !p.hasManifest)
          .map((p) => (p, 'NO MANIFEST'))
          .toList();
    }
    if (low == '/completed') {
      return all
          .where((p) => p.status == 'completed')
          .map((p) => (p, '100%'))
          .toList();
    }
    if (low.startsWith('/stack:')) {
      final term = low.substring('/stack:'.length).trim();
      return all
          .where((p) => p.effectiveStack.any((s) => s.toLowerCase().contains(term)))
          .map((p) => (p, term.toUpperCase()))
          .toList();
    }
    if (low.startsWith('/new ')) {
      return const [];
    }

    final tokens = low
        .split(RegExp(r'[\s_\-/]+'))
        .where((e) => e.isNotEmpty)
        .toList();
    final scored = <(WorkspaceProject, int)>[];
    for (final pr in all) {
      final hay = pr.searchableHaystack;
      bool hit = true;
      int sc = 0;
      for (final t in tokens) {
        if (!hay.contains(t)) {
          hit = false;
          break;
        }
        if (pr.folderName.toLowerCase().contains(t) ||
            pr.displayName.toLowerCase().contains(t)) {
          sc += 6;
        } else if (pr.effectiveStack.any((s) => s.toLowerCase().contains(t)) ||
            pr.tags.any((tg) => tg.toLowerCase().contains(t))) {
          sc += 3;
        } else {
          sc += 1;
        }
      }
      if (hit) scored.add((pr, sc));
    }
    scored.sort((a, b) => b.$2.compareTo(a.$2));
    return scored.map((e) => (e.$1, '${e.$1.completionPct}%')).toList();
  }

  Future<void> _executeCommand(List<(WorkspaceProject, String)> matches) async {
    final raw = _cmdCtrl.text.trim();
    final low = raw.toLowerCase();

    if (low == '/rescan') {
      final list = await WorkspaceMirrorService.instance.rescan();
      RagIndexService.instance.rebuildFromProjects(list);
      await WorkspaceTelemetryService.instance.refresh();
      _cmdCtrl.clear();
      setState(() => _statusLine = 'Rescanned ${list.length} workspace folders in 0ms');
      _toast('Workspace mirror rescanned (${list.length} folders)');
      return;
    }

    if (low.startsWith('/new ') && raw.length > 5) {
      final name = raw.substring(5).trim();
      try {
        final created = await WorkspaceMirrorService.instance.scaffoldNewProject(
          folderName: name,
        );
        RagIndexService.instance
            .rebuildFromProjects(WorkspaceMirrorService.instance.projects.value);
        _cmdCtrl.clear();
        setState(() => _statusLine = 'Scaffolded ~/Desktop/gnresearch/${created.folderName}/');
        _toast('Created ${created.folderName}/ with .gnresearch.json');
        widget.onInspectProject(created);
      } catch (e) {
        _toast('Could not create folder: $e');
      }
      return;
    }

    if (matches.isNotEmpty) {
      final idx = _selectedIdx.clamp(0, matches.length - 1);
      widget.onInspectProject(matches[idx].$1);
    }
  }

  void _setQuery(String q, String status) {
    _cmdCtrl.text = q;
    _cmdCtrl.selection = TextSelection.collapsed(offset: q.length);
    setState(() {
      _selectedIdx = 0;
      _statusLine = status;
    });
    _focusNode.requestFocus();
  }

  @override
  Widget build(BuildContext context) {
    final p = AppTheme.palette;
    final all = WorkspaceMirrorService.instance.projects.value;
    final matches = _evaluateQuery(_cmdCtrl.text);
    final safeIdx = matches.isEmpty ? 0 : _selectedIdx.clamp(0, matches.length - 1);
    final highlighted = matches.isNotEmpty ? matches[safeIdx].$1 : null;
    final isNewCmd = _cmdCtrl.text.trim().toLowerCase().startsWith('/new ');

    return Padding(
      padding: const EdgeInsets.fromLTRB(22, 18, 22, 18),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // HEADER
          Row(
            children: [
              Container(
                width: 34,
                height: 34,
                decoration: BoxDecoration(
                  color: p.amber.withValues(alpha: 0.16),
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(color: p.amber.withValues(alpha: 0.45)),
                ),
                child: Icon(AppIcons.qlinker, size: 18, color: p.amber),
              ),
              const SizedBox(width: 11),
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'QLinker Command Workbench',
                    style: TextStyle(
                      fontSize: 19,
                      fontWeight: FontWeight.w800,
                      letterSpacing: -0.4,
                      color: p.textPrimary,
                    ),
                  ),
                  Text(
                    _statusLine,
                    style: TextStyle(fontSize: 11.5, color: p.textMuted),
                  ),
                ],
              ),
              const Spacer(),
              LabBadge(
                label: '${matches.length} / ${all.length} MATCHED · 0 MS',
                color: p.amber,
                icon: AppIcons.zap,
              ),
            ],
          ),

          const SizedBox(height: 14),

          // HERO COMMAND BAR (with Arrow Up/Down + Enter keyboard control)
          CallbackShortcuts(
            bindings: {
              const SingleActivator(LogicalKeyboardKey.arrowDown): () {
                if (matches.isNotEmpty) {
                  setState(() => _selectedIdx = (_selectedIdx + 1) % matches.length);
                }
              },
              const SingleActivator(LogicalKeyboardKey.arrowUp): () {
                if (matches.isNotEmpty) {
                  setState(() => _selectedIdx =
                      (_selectedIdx - 1 + matches.length) % matches.length);
                }
              },
            },
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
              decoration: BoxDecoration(
                color: p.surface,
                borderRadius: BorderRadius.circular(14),
                border: Border.all(color: p.accentPrimary.withValues(alpha: 0.55), width: 1.3),
                boxShadow: [
                  BoxShadow(
                    color: p.accentPrimary.withValues(alpha: p.isDark ? 0.10 : 0.06),
                    blurRadius: 18,
                    offset: const Offset(0, 6),
                  ),
                ],
              ),
              child: Row(
                children: [
                  Icon(AppIcons.search, size: 19, color: p.accentPrimary),
                  const SizedBox(width: 10),
                  Expanded(
                    child: TextField(
                      controller: _cmdCtrl,
                      focusNode: _focusNode,
                      onChanged: (_) => setState(() => _selectedIdx = 0),
                      onSubmitted: (_) => _executeCommand(matches),
                      style: TextStyle(
                        fontSize: 14.5,
                        fontWeight: FontWeight.w500,
                        color: p.textPrimary,
                      ),
                      decoration: InputDecoration(
                        border: InputBorder.none,
                        hintText:
                            'Search any project, stack, tag — or try /active, /launch, /missing, /stack:python, /new my-lab',
                        hintStyle: TextStyle(fontSize: 13.5, color: p.textMuted),
                      ),
                    ),
                  ),
                  if (_cmdCtrl.text.isNotEmpty)
                    IconButton(
                      onPressed: () => _setQuery('', 'Showing all ${all.length} mirrored folders'),
                      icon: Icon(AppIcons.close, size: 16, color: p.textMuted),
                      visualDensity: VisualDensity.compact,
                    ),
                  ElevatedButton(
                    onPressed: () => _executeCommand(matches),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: p.accentPrimary,
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(9)),
                    ),
                    child: Text(
                      isNewCmd ? 'Create Folder' : 'Inspect ↵',
                      style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700),
                    ),
                  ),
                ],
              ),
            ),
          ),

          const SizedBox(height: 10),

          // QUICK VERB CHIPS
          Wrap(
            spacing: 7,
            runSpacing: 7,
            children: [
              _verbChip('All (${all.length})', '', 'Showing all mirrored folders', p.textSecondary),
              _verbChip('/active', '/active', 'Filtered: active builds', p.emerald),
              _verbChip('/launch', '/launch', 'Filtered: runnable apps with launch_cmd', p.sky),
              _verbChip('/missing', '/missing', 'Filtered: folders missing .gnresearch.json', p.amber),
              _verbChip('/stack:python', '/stack:python', 'Filtered: Python projects', p.violet),
              _verbChip('/stack:flutter', '/stack:flutter', 'Filtered: Flutter / Dart projects', p.sky),
              _verbChip('/completed', '/completed', 'Filtered: shipped / completed', p.emerald),
              InkWell(
                onTap: () {
                  _cmdCtrl.text = '/rescan';
                  _executeCommand(matches);
                },
                borderRadius: BorderRadius.circular(8),
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                  decoration: BoxDecoration(
                    color: p.surface,
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: p.border),
                  ),
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(AppIcons.refresh, size: 12, color: p.textSecondary),
                      const SizedBox(width: 5),
                      Text(
                        '/rescan',
                        style: TextStyle(
                          fontSize: 11,
                          fontFamily: 'monospace',
                          fontWeight: FontWeight.w700,
                          color: p.textSecondary,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),

          const SizedBox(height: 14),

          // DUAL-PANE WORKBENCH: LEFT RANKED MATCHES | RIGHT LIVE PREVIEW
          Expanded(
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // LEFT: INSTANT RESULTS LIST
                Expanded(
                  flex: 5,
                  child: Container(
                    decoration: BoxDecoration(
                      color: p.surface,
                      borderRadius: BorderRadius.circular(14),
                      border: Border.all(color: p.border),
                    ),
                    clipBehavior: Clip.antiAlias,
                    child: isNewCmd
                        ? Center(
                            child: Padding(
                              padding: const EdgeInsets.all(24),
                              child: Column(
                                mainAxisSize: MainAxisSize.min,
                                children: [
                                  Icon(AppIcons.add, size: 32, color: p.emerald),
                                  const SizedBox(height: 10),
                                  Text(
                                    'Press Enter to scaffold "${_cmdCtrl.text.trim().substring(5).trim()}"',
                                    textAlign: TextAlign.center,
                                    style: TextStyle(
                                      fontSize: 14,
                                      fontWeight: FontWeight.w700,
                                      color: p.textPrimary,
                                    ),
                                  ),
                                  const SizedBox(height: 6),
                                  Text(
                                    'Creates the directory inside ~/Desktop/gnresearch/ with a valid .gnresearch.json manifest.',
                                    textAlign: TextAlign.center,
                                    style: TextStyle(fontSize: 12, color: p.textMuted),
                                  ),
                                ],
                              ),
                            ),
                          )
                        : matches.isEmpty
                            ? Center(
                                child: Padding(
                                  padding: const EdgeInsets.all(24),
                                  child: Column(
                                    mainAxisSize: MainAxisSize.min,
                                    children: [
                                      Text(
                                        'No folders matched "${_cmdCtrl.text.trim()}".',
                                        style: TextStyle(
                                          fontSize: 13.5,
                                          fontWeight: FontWeight.w700,
                                          color: p.textPrimary,
                                        ),
                                      ),
                                      const SizedBox(height: 10),
                                      ElevatedButton.icon(
                                        onPressed: () => _setQuery(
                                            '/new ${_cmdCtrl.text.trim()}',
                                            'Press Enter to scaffold new folder'),
                                        icon: const Icon(AppIcons.add, size: 14),
                                        label: Text('Scaffold "${_cmdCtrl.text.trim()}"'),
                                        style: ElevatedButton.styleFrom(
                                          backgroundColor: p.emerald,
                                          foregroundColor: Colors.white,
                                        ),
                                      ),
                                    ],
                                  ),
                                ),
                              )
                            : ListView.builder(
                                padding: const EdgeInsets.all(8),
                                itemCount: matches.length,
                                itemBuilder: (_, idx) {
                                  final (pr, badge) = matches[idx];
                                  final selected = idx == safeIdx;
                                  final accent = p.categoryColor(pr.category);
                                  return InkWell(
                                    onTap: () => setState(() => _selectedIdx = idx),
                                    onDoubleTap: () => widget.onInspectProject(pr),
                                    borderRadius: BorderRadius.circular(10),
                                    child: AnimatedContainer(
                                      duration: const Duration(milliseconds: 110),
                                      margin: const EdgeInsets.only(bottom: 5),
                                      padding: const EdgeInsets.symmetric(
                                          horizontal: 12, vertical: 10),
                                      decoration: BoxDecoration(
                                        color: selected
                                            ? accent.withValues(alpha: p.isDark ? 0.16 : 0.10)
                                            : Colors.transparent,
                                        borderRadius: BorderRadius.circular(10),
                                        border: Border.all(
                                          color: selected
                                              ? accent.withValues(alpha: 0.55)
                                              : Colors.transparent,
                                        ),
                                      ),
                                      child: Row(
                                        children: [
                                          Container(
                                            width: 4,
                                            height: 30,
                                            decoration: BoxDecoration(
                                              color: accent,
                                              borderRadius: BorderRadius.circular(2),
                                            ),
                                          ),
                                          const SizedBox(width: 10),
                                          Expanded(
                                            child: Column(
                                              crossAxisAlignment: CrossAxisAlignment.start,
                                              children: [
                                                Text(
                                                  pr.displayName,
                                                  maxLines: 1,
                                                  overflow: TextOverflow.ellipsis,
                                                  style: TextStyle(
                                                    fontSize: 12.8,
                                                    fontWeight: FontWeight.w700,
                                                    color: p.textPrimary,
                                                  ),
                                                ),
                                                Text(
                                                  '${pr.folderName}/ · ${pr.effectiveStack.take(3).join(", ")}',
                                                  maxLines: 1,
                                                  overflow: TextOverflow.ellipsis,
                                                  style: TextStyle(
                                                    fontSize: 10.5,
                                                    fontFamily: 'monospace',
                                                    color: p.textMuted,
                                                  ),
                                                ),
                                              ],
                                            ),
                                          ),
                                          const SizedBox(width: 8),
                                          LabBadge(label: badge, color: accent),
                                        ],
                                      ),
                                    ),
                                  );
                                },
                              ),
                  ),
                ),

                const SizedBox(width: 14),

                // RIGHT: LIVE INSTANT PROJECT PREVIEW & QUICK ACTIONS
                Expanded(
                  flex: 6,
                  child: highlighted == null
                      ? Container(
                          decoration: BoxDecoration(
                            color: p.surface,
                            borderRadius: BorderRadius.circular(14),
                            border: Border.all(color: p.border),
                          ),
                          child: Center(
                            child: Text('Select a match to inspect & launch.',
                                style: TextStyle(color: p.textMuted)),
                          ),
                        )
                      : _buildLivePreview(highlighted, p),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildLivePreview(WorkspaceProject pr, LabPalette p) {
    final accent = p.categoryColor(pr.category);
    final tel = WorkspaceTelemetryService.instance.forProject(pr.folderName);

    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: p.surface,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: p.border),
        gradient: LinearGradient(
          begin: Alignment.topRight,
          end: Alignment.bottomLeft,
          colors: [
            accent.withValues(alpha: p.isDark ? 0.12 : 0.06),
            p.surface,
          ],
          stops: const [0.0, 0.45],
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              CompletionArc(percent: pr.completionPct, color: accent, size: 52, strokeWidth: 4),
              const SizedBox(width: 14),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      pr.displayName,
                      style: TextStyle(
                        fontSize: 18,
                        fontWeight: FontWeight.w800,
                        color: p.textPrimary,
                        letterSpacing: -0.3,
                      ),
                    ),
                    const SizedBox(height: 3),
                    Text(
                      '~/Desktop/gnresearch/${pr.folderName}/',
                      style: TextStyle(
                        fontSize: 11,
                        fontFamily: 'monospace',
                        color: p.textMuted,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Wrap(
            spacing: 7,
            runSpacing: 6,
            children: [
              LabBadge(label: pr.category, color: accent),
              LabBadge(label: pr.status.toUpperCase(), color: p.statusColor(pr.status)),
              if (tel.hasLiveService)
                LabBadge(label: 'LIVE :${tel.livePort}', color: p.emerald, pulsingDot: true),
              if (tel.gitDirty)
                LabBadge(label: '${tel.gitChangedCount} MODIFIED', color: p.amber, icon: AppIcons.git),
              LabBadge(
                label:
                    '${pr.fileCount} files · ${WorkspaceTelemetryService.formatRelativeTime(pr.lastModified)}',
                color: p.textSecondary,
              ),
            ],
          ),

          const SizedBox(height: 16),

          Expanded(
            child: SingleChildScrollView(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    pr.summary,
                    style: TextStyle(fontSize: 13.2, color: p.textPrimary, height: 1.5),
                  ),
                  if (pr.solution.isNotEmpty) ...[
                    const SizedBox(height: 12),
                    Text(
                      'ARCHITECTURE / SOLUTION',
                      style: TextStyle(
                        fontSize: 9.8,
                        fontWeight: FontWeight.w800,
                        letterSpacing: 0.9,
                        color: p.sky,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      pr.solution,
                      style: TextStyle(fontSize: 12.2, color: p.textSecondary, height: 1.48),
                    ),
                  ],
                  if (pr.impact.isNotEmpty) ...[
                    const SizedBox(height: 12),
                    Text(
                      'VERIFIED OUTCOME',
                      style: TextStyle(
                        fontSize: 9.8,
                        fontWeight: FontWeight.w800,
                        letterSpacing: 0.9,
                        color: p.emerald,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      pr.impact,
                      style: TextStyle(fontSize: 12.2, color: p.textSecondary, height: 1.48),
                    ),
                  ],
                  if (pr.effectiveStack.isNotEmpty) ...[
                    const SizedBox(height: 14),
                    Wrap(
                      spacing: 6,
                      runSpacing: 6,
                      children: pr.effectiveStack
                          .map((s) => Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                decoration: BoxDecoration(
                                  color: p.bg,
                                  borderRadius: BorderRadius.circular(7),
                                  border: Border.all(color: p.border),
                                ),
                                child: Text(
                                  s,
                                  style: TextStyle(
                                    fontSize: 11,
                                    fontFamily: 'monospace',
                                    color: p.textPrimary,
                                  ),
                                ),
                              ))
                          .toList(),
                    ),
                  ],
                ],
              ),
            ),
          ),

          const SizedBox(height: 14),
          Divider(color: p.border, height: 1),
          const SizedBox(height: 12),

          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              ElevatedButton.icon(
                onPressed: () => widget.onInspectProject(pr),
                icon: const Icon(AppIcons.mirror, size: 15),
                label: const Text('Open Full Dossier'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: accent,
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(9)),
                ),
              ),
              if (pr.launchCmd.isNotEmpty)
                ElevatedButton.icon(
                  onPressed: () async {
                    final ok = await WorkspaceMirrorService.instance.runLaunchCommand(pr);
                    _toast(ok ? 'Launched ${pr.displayName}' : 'Launch failed');
                  },
                  icon: const Icon(AppIcons.play, size: 15),
                  label: const Text('Launch App'),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: p.emerald,
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(9)),
                  ),
                ),
              OutlinedButton.icon(
                onPressed: () => WorkspaceMirrorService.instance.openInTerminal(pr.dirPath),
                icon: Icon(AppIcons.terminal, size: 14, color: p.textPrimary),
                label: Text('Terminal', style: TextStyle(color: p.textPrimary)),
                style: OutlinedButton.styleFrom(
                  side: BorderSide(color: p.borderStrong),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(9)),
                ),
              ),
              OutlinedButton.icon(
                onPressed: () => WorkspaceMirrorService.instance.openFolder(pr.dirPath),
                icon: Icon(AppIcons.folderOpen, size: 14, color: p.textPrimary),
                label: Text('Folder', style: TextStyle(color: p.textPrimary)),
                style: OutlinedButton.styleFrom(
                  side: BorderSide(color: p.borderStrong),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(9)),
                ),
              ),
              OutlinedButton.icon(
                onPressed: () => widget.onAskAiAboutProject(pr),
                icon: Icon(AppIcons.chat, size: 14, color: p.sky),
                label: Text('Ask AI', style: TextStyle(color: p.sky)),
                style: OutlinedButton.styleFrom(
                  side: BorderSide(color: p.sky.withValues(alpha: 0.5)),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(9)),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _verbChip(String label, String cmd, String status, Color color) {
    final p = AppTheme.palette;
    final active = _cmdCtrl.text.trim().toLowerCase() == cmd.toLowerCase();
    return InkWell(
      onTap: () => _setQuery(cmd, status),
      borderRadius: BorderRadius.circular(8),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
        decoration: BoxDecoration(
          color: active ? color.withValues(alpha: 0.18) : p.surface,
          borderRadius: BorderRadius.circular(8),
          border: Border.all(color: active ? color : p.border),
        ),
        child: Text(
          label,
          style: TextStyle(
            fontSize: 11,
            fontFamily: cmd.startsWith('/') ? 'monospace' : null,
            fontWeight: active ? FontWeight.w800 : FontWeight.w600,
            color: active ? color : p.textSecondary,
          ),
        ),
      ),
    );
  }
}
