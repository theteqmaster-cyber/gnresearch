import 'package:desktop_drop/desktop_drop.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../core/app_icons.dart';
import '../core/theme.dart';
import '../models/workspace_project.dart';
import '../services/workspace_mirror_service.dart';
import '../services/workspace_telemetry_service.dart';
import '../widgets/lab_brand_mark.dart';
import '../widgets/project_dossier_pane.dart';

enum MirrorViewMode { bento, table, kanban }

/// gnresearch v3.1 Unified Workspace Studio — Lab Pulse + Recent Resume + Bento · Table · Kanban + 3-Tab Dossier.
class WorkspaceMirrorRoom extends StatefulWidget {
  final String? initialSelectedFolder;
  final String? initialCategoryFilter;
  final ValueChanged<WorkspaceProject> onExpandProject;
  final VoidCallback onOpenQLinker;
  final ValueChanged<String>? onToast;

  const WorkspaceMirrorRoom({
    super.key,
    this.initialSelectedFolder,
    this.initialCategoryFilter,
    required this.onExpandProject,
    required this.onOpenQLinker,
    this.onToast,
  });

  @override
  State<WorkspaceMirrorRoom> createState() => _WorkspaceMirrorRoomState();
}

class _WorkspaceMirrorRoomState extends State<WorkspaceMirrorRoom> {
  final _searchCtrl = TextEditingController();
  MirrorViewMode _mode = MirrorViewMode.bento;
  String _selectedCategory = 'All';
  String _selectedStatus = 'all';
  String _tableSort = 'updated'; // updated | name | pct | files
  String? _selectedFolder;
  String? _dropHoverFolder;
  bool _showPulse = true;

  @override
  void initState() {
    super.initState();
    _selectedFolder = widget.initialSelectedFolder;
    if (widget.initialCategoryFilter != null && widget.initialCategoryFilter!.isNotEmpty) {
      _selectedCategory = widget.initialCategoryFilter!;
    }
    WorkspaceMirrorService.instance.projects.addListener(_onUpdate);
    WorkspaceTelemetryService.instance.telemetryByFolder.addListener(_onUpdate);
  }

  @override
  void didUpdateWidget(covariant WorkspaceMirrorRoom oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.initialSelectedFolder != null &&
        widget.initialSelectedFolder != oldWidget.initialSelectedFolder) {
      setState(() => _selectedFolder = widget.initialSelectedFolder);
    }
    if (widget.initialCategoryFilter != null &&
        widget.initialCategoryFilter != oldWidget.initialCategoryFilter) {
      setState(() => _selectedCategory = widget.initialCategoryFilter!);
    }
  }

  @override
  void dispose() {
    WorkspaceMirrorService.instance.projects.removeListener(_onUpdate);
    WorkspaceTelemetryService.instance.telemetryByFolder.removeListener(_onUpdate);
    _searchCtrl.dispose();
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

  List<WorkspaceProject> _filteredProjects(List<WorkspaceProject> all) {
    final q = _searchCtrl.text.trim().toLowerCase();
    final out = all.where((pr) {
      if (_selectedCategory != 'All' && pr.category != _selectedCategory) return false;
      if (_selectedStatus != 'all' && pr.status != _selectedStatus) return false;
      if (q.isNotEmpty && !pr.searchableHaystack.contains(q)) return false;
      return true;
    }).toList();

    if (_mode == MirrorViewMode.table) {
      out.sort((a, b) {
        switch (_tableSort) {
          case 'name':
            return a.displayName.toLowerCase().compareTo(b.displayName.toLowerCase());
          case 'pct':
            return b.completionPct.compareTo(a.completionPct);
          case 'files':
            return b.fileCount.compareTo(a.fileCount);
          default:
            return b.lastModified.compareTo(a.lastModified);
        }
      });
    }
    return out;
  }

  Future<void> _showNewProjectDialog() async {
    final p = AppTheme.palette;
    final nameCtrl = TextEditingController();
    final sumCtrl = TextEditingController();
    var category = 'Flagship & AI Systems';

    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setS) => AlertDialog(
          backgroundColor: p.surface,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(16),
            side: BorderSide(color: p.borderStrong),
          ),
          title: Text('Scaffold New Project',
              style: TextStyle(color: p.textPrimary, fontWeight: FontWeight.w800, fontSize: 17)),
          content: SizedBox(
            width: 420,
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                TextField(
                  controller: nameCtrl,
                  autofocus: true,
                  style: TextStyle(color: p.textPrimary, fontSize: 13),
                  decoration: InputDecoration(
                    labelText: 'Folder Name (inside ~/Desktop/gnresearch/)',
                    labelStyle: TextStyle(color: p.textSecondary, fontSize: 12),
                    filled: true,
                    fillColor: p.bg,
                    border: OutlineInputBorder(borderRadius: BorderRadius.circular(9)),
                  ),
                ),
                const SizedBox(height: 12),
                DropdownButtonFormField<String>(
                  initialValue: category,
                  dropdownColor: p.surfaceElevated,
                  style: TextStyle(color: p.textPrimary, fontSize: 12.5),
                  decoration: InputDecoration(
                    labelText: 'Category',
                    labelStyle: TextStyle(color: p.textSecondary, fontSize: 12),
                    filled: true,
                    fillColor: p.bg,
                    border: OutlineInputBorder(borderRadius: BorderRadius.circular(9)),
                  ),
                  items: const [
                    'Flagship & AI Systems',
                    'Systems & Linux Ops',
                    'Academic & Research',
                    'Career & Client',
                    'Inbox & Planned',
                  ].map((c) => DropdownMenuItem(value: c, child: Text(c))).toList(),
                  onChanged: (v) {
                    if (v != null) setS(() => category = v);
                  },
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: sumCtrl,
                  maxLines: 2,
                  style: TextStyle(color: p.textPrimary, fontSize: 12.5),
                  decoration: InputDecoration(
                    labelText: '1-Sentence Goal Summary',
                    labelStyle: TextStyle(color: p.textSecondary, fontSize: 12),
                    filled: true,
                    fillColor: p.bg,
                    border: OutlineInputBorder(borderRadius: BorderRadius.circular(9)),
                  ),
                ),
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(ctx, false),
              child: Text('Cancel', style: TextStyle(color: p.textSecondary)),
            ),
            ElevatedButton(
              onPressed: () => Navigator.pop(ctx, true),
              style: ElevatedButton.styleFrom(
                backgroundColor: p.emerald,
                foregroundColor: Colors.white,
              ),
              child: const Text('Create Folder'),
            ),
          ],
        ),
      ),
    );

    if (ok == true && nameCtrl.text.trim().isNotEmpty) {
      try {
        final created = await WorkspaceMirrorService.instance.scaffoldNewProject(
          folderName: nameCtrl.text.trim(),
          category: category,
          summary: sumCtrl.text.trim(),
        );
        setState(() => _selectedFolder = created.folderName);
        _toast('Created ${created.folderName}/ with .gnresearch.json');
      } catch (e) {
        _toast('Error: $e');
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final p = AppTheme.palette;
    final all = WorkspaceMirrorService.instance.projects.value;
    final filtered = _filteredProjects(all);
    final categories = ['All', ...WorkspaceMirrorService.instance.getCategories()];

    WorkspaceProject? selected;
    if (_selectedFolder != null) {
      for (final pr in all) {
        if (pr.folderName == _selectedFolder) {
          selected = pr;
          break;
        }
      }
    }
    selected ??= filtered.isNotEmpty ? filtered.first : (all.isNotEmpty ? all.first : null);

    final manifestCnt = all.where((x) => x.hasManifest).length;
    final activeCnt = all.where((x) => x.status == 'active').length;
    final completedCnt = all.where((x) => x.status == 'completed').length;
    final launchableCnt = all.where((x) => x.launchCmd.isNotEmpty).length;
    final avgPct = all.isEmpty
        ? 0
        : (all.map((x) => x.completionPct).reduce((a, b) => a + b) / all.length).round();
    final telemetry = WorkspaceTelemetryService.instance.telemetryByFolder.value;
    final dirtyTotal = WorkspaceTelemetryService.instance.totalDirtyFiles.value;
    final liveServices = telemetry.values.where((t) => t.hasLiveService).length;
    final recentTop = (List<WorkspaceProject>.from(all)
          ..sort((a, b) => b.lastModified.compareTo(a.lastModified)))
        .take(4)
        .toList();

    return Padding(
      padding: const EdgeInsets.fromLTRB(22, 16, 22, 16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // HEADER ROW
          Row(
            children: [
              Expanded(
                child: Wrap(
                  spacing: 10,
                  runSpacing: 6,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  children: [
                    Text(
                      'Workspace',
                      style: TextStyle(
                        fontSize: 21,
                        fontWeight: FontWeight.w800,
                        letterSpacing: -0.5,
                        color: p.textPrimary,
                      ),
                    ),
                    LabBadge(
                      label: '${all.length} FOLDERS · $manifestCnt MANIFESTS · $activeCnt ACTIVE',
                      color: p.emerald,
                      pulsingDot: true,
                    ),
                    if (liveServices > 0)
                      LabBadge(
                        label: '$liveServices LIVE',
                        color: p.sky,
                        pulsingDot: true,
                      ),
                    if (dirtyTotal > 0)
                      LabBadge(
                        label: '$dirtyTotal GIT',
                        color: p.amber,
                        icon: AppIcons.git,
                      ),
                  ],
                ),
              ),

              // COLLAPSIBLE LAB PULSE TOGGLE
              Tooltip(
                message: _showPulse ? 'Hide Lab Pulse & Recent Strip' : 'Show Lab Pulse & Recent Strip',
                child: InkWell(
                  onTap: () => setState(() => _showPulse = !_showPulse),
                  borderRadius: BorderRadius.circular(9),
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
                    decoration: BoxDecoration(
                      color: _showPulse ? p.sky.withValues(alpha: 0.14) : p.surface,
                      borderRadius: BorderRadius.circular(9),
                      border: Border.all(color: _showPulse ? p.sky.withValues(alpha: 0.5) : p.border),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(AppIcons.dashboard, size: 13.5, color: _showPulse ? p.sky : p.textMuted),
                        const SizedBox(width: 5),
                        Text(
                          'Pulse',
                          style: TextStyle(
                            fontSize: 11.5,
                            fontWeight: FontWeight.w700,
                            color: _showPulse ? p.textPrimary : p.textSecondary,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 8),

              // 3-MODE VIEW SWITCHER
              Container(
                padding: const EdgeInsets.all(3),
                decoration: BoxDecoration(
                  color: p.surface,
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(color: p.border),
                ),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    _modeBtn(MirrorViewMode.bento, AppIcons.bento, 'Bento'),
                    _modeBtn(MirrorViewMode.table, AppIcons.table, 'Table'),
                    _modeBtn(MirrorViewMode.kanban, AppIcons.columns, 'Kanban'),
                  ],
                ),
              ),
              const SizedBox(width: 8),

              _toolbarIconBtn(AppIcons.copy, 'Copy Live Portfolio Markdown', () {
                final md = WorkspaceMirrorService.instance.buildLivePortfolioMarkdown();
                Clipboard.setData(ClipboardData(text: md));
                _toast('Copied portfolio Markdown (${all.length} projects)');
              }),
              const SizedBox(width: 6),
              _toolbarIconBtn(AppIcons.refresh, 'Rescan Filesystem & Telemetry', () async {
                final list = await WorkspaceMirrorService.instance.rescan();
                await WorkspaceTelemetryService.instance.refresh();
                _toast('Rescanned ${list.length} folders');
              }),
              const SizedBox(width: 8),
              ElevatedButton.icon(
                onPressed: _showNewProjectDialog,
                icon: const Icon(AppIcons.add, size: 15),
                label: const Text('New Project', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w700)),
                style: ElevatedButton.styleFrom(
                  backgroundColor: p.emerald,
                  foregroundColor: Colors.white,
                  padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 10),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                ),
              ),
            ],
          ),

          // UNIFIED COLLAPSIBLE LAB PULSE & CONTINUE WORKING STRIP (replaces separate Mission Control)
          if (_showPulse) ...[
            const SizedBox(height: 12),
            Container(
              padding: const EdgeInsets.fromLTRB(14, 11, 14, 11),
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(14),
                color: p.surface,
                border: Border.all(color: p.border),
                gradient: LinearGradient(
                  begin: Alignment.topLeft,
                  end: Alignment.bottomRight,
                  colors: p.isDark
                      ? [const Color(0xFF10192D), const Color(0xFF0E1422)]
                      : [Colors.white, const Color(0xFFF6F8FC)],
                ),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      _pulseMetric('ACTIVE', '$activeCnt', p.emerald),
                      _pulseDivider(p),
                      _pulseMetric('SHIPPED', '$completedCnt', p.sky),
                      _pulseDivider(p),
                      _pulseMetric('AVG PROGRESS', '$avgPct%', p.violet),
                      _pulseDivider(p),
                      _pulseMetric('RUNNABLE', '$launchableCnt', p.amber),
                      const Spacer(),
                      Text(
                        'CONTINUE WORKING',
                        style: TextStyle(
                          fontSize: 9.5,
                          fontWeight: FontWeight.w800,
                          letterSpacing: 1.0,
                          color: p.textMuted,
                        ),
                      ),
                    ],
                  ),
                  if (recentTop.isNotEmpty) ...[
                    const SizedBox(height: 9),
                    Row(
                      children: recentTop.map((pr) {
                        final cc = p.categoryColor(pr.category);
                        final tel = telemetry[pr.folderName];
                        final isSel = selected?.folderName == pr.folderName;
                        return Expanded(
                          child: Padding(
                            padding: EdgeInsets.only(right: pr == recentTop.last ? 0 : 8),
                            child: InkWell(
                              onTap: () => setState(() {
                                _selectedFolder = pr.folderName;
                                if (_mode == MirrorViewMode.kanban) _mode = MirrorViewMode.bento;
                              }),
                              onDoubleTap: () {
                                setState(() => _selectedFolder = pr.folderName);
                                widget.onExpandProject(pr);
                              },
                              borderRadius: BorderRadius.circular(10),
                              child: Container(
                                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 9),
                                decoration: BoxDecoration(
                                  color: isSel ? cc.withValues(alpha: 0.14) : p.bg.withValues(alpha: 0.72),
                                  borderRadius: BorderRadius.circular(10),
                                  border: Border.all(
                                    color: isSel ? cc.withValues(alpha: 0.65) : p.border,
                                  ),
                                ),
                                child: Row(
                                  children: [
                                    Container(
                                      width: 7,
                                      height: 7,
                                      decoration: BoxDecoration(
                                        color: tel?.hasLiveService == true ? p.emerald : cc,
                                        shape: BoxShape.circle,
                                      ),
                                    ),
                                    const SizedBox(width: 8),
                                    Expanded(
                                      child: Column(
                                        mainAxisSize: MainAxisSize.min,
                                        crossAxisAlignment: CrossAxisAlignment.start,
                                        children: [
                                          Text(
                                            pr.displayName,
                                            maxLines: 1,
                                            overflow: TextOverflow.ellipsis,
                                            style: TextStyle(
                                              fontSize: 11.6,
                                              fontWeight: FontWeight.w700,
                                              height: 1.25,
                                              color: p.textPrimary,
                                            ),
                                          ),
                                          const SizedBox(height: 2),
                                          Text(
                                            '${pr.completionPct}% · ${WorkspaceTelemetryService.formatRelativeTime(pr.lastModified)}',
                                            maxLines: 1,
                                            overflow: TextOverflow.ellipsis,
                                            style: TextStyle(
                                              fontSize: 10,
                                              fontFamily: 'monospace',
                                              height: 1.2,
                                              color: p.textMuted,
                                            ),
                                          ),
                                        ],
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ),
                          ),
                        );
                      }).toList(),
                    ),
                  ],
                ],
              ),
            ),
          ],

          const SizedBox(height: 12),

          // SEARCH + STATUS BAR
          Row(
            children: [
              Expanded(
                child: SizedBox(
                  height: 38,
                  child: TextField(
                    controller: _searchCtrl,
                    onChanged: (_) => setState(() {}),
                    style: TextStyle(fontSize: 12.5, color: p.textPrimary),
                    decoration: InputDecoration(
                      prefixIcon: Icon(AppIcons.search, size: 16, color: p.textMuted),
                      suffixIcon: _searchCtrl.text.isNotEmpty
                          ? IconButton(
                              icon: Icon(AppIcons.close, size: 14, color: p.textMuted),
                              onPressed: () {
                                _searchCtrl.clear();
                                setState(() {});
                              },
                            )
                          : null,
                      hintText: 'Filter across folders, stacks, tags, subfolders, or summaries...',
                      hintStyle: TextStyle(fontSize: 12.5, color: p.textMuted),
                      filled: true,
                      fillColor: p.surface,
                      contentPadding: const EdgeInsets.symmetric(vertical: 0, horizontal: 12),
                      border: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(10),
                        borderSide: BorderSide(color: p.border),
                      ),
                      enabledBorder: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(10),
                        borderSide: BorderSide(color: p.border),
                      ),
                      focusedBorder: OutlineInputBorder(
                        borderRadius: BorderRadius.circular(10),
                        borderSide: BorderSide(color: p.accentPrimary),
                      ),
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 10),
              ...['all', 'active', 'completed', 'paused', 'planned', 'archived'].map((st) {
                final active = _selectedStatus == st;
                final col = st == 'all' ? p.accentPrimary : p.statusColor(st);
                return Padding(
                  padding: const EdgeInsets.only(left: 5),
                  child: InkWell(
                    onTap: () => setState(() => _selectedStatus = st),
                    borderRadius: BorderRadius.circular(8),
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
                      decoration: BoxDecoration(
                        color: active ? col.withValues(alpha: 0.18) : p.surface,
                        borderRadius: BorderRadius.circular(8),
                        border: Border.all(color: active ? col : p.border),
                      ),
                      child: Text(
                        st[0].toUpperCase() + st.substring(1),
                        style: TextStyle(
                          fontSize: 11.5,
                          fontWeight: active ? FontWeight.w700 : FontWeight.w500,
                          color: active ? col : p.textSecondary,
                        ),
                      ),
                    ),
                  ),
                );
              }),
            ],
          ),

          const SizedBox(height: 10),

          // CATEGORY PILLS
          SizedBox(
            height: 32,
            child: ListView.separated(
              scrollDirection: Axis.horizontal,
              itemCount: categories.length,
              separatorBuilder: (_, _) => const SizedBox(width: 6),
              itemBuilder: (_, idx) {
                final cat = categories[idx];
                final active = _selectedCategory == cat;
                final count = cat == 'All'
                    ? all.length
                    : all.where((pr) => pr.category == cat).length;
                final col = cat == 'All' ? p.accentPrimary : p.categoryColor(cat);
                return InkWell(
                  onTap: () => setState(() => _selectedCategory = cat),
                  borderRadius: BorderRadius.circular(999),
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 5),
                    decoration: BoxDecoration(
                      color: active ? col.withValues(alpha: 0.18) : p.surface,
                      borderRadius: BorderRadius.circular(999),
                      border: Border.all(color: active ? col : p.border),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        if (cat != 'All') ...[
                          Container(
                            width: 7,
                            height: 7,
                            decoration: BoxDecoration(color: col, shape: BoxShape.circle),
                          ),
                          const SizedBox(width: 6),
                        ],
                        Text(
                          cat,
                          style: TextStyle(
                            fontSize: 11.5,
                            fontWeight: active ? FontWeight.w700 : FontWeight.w500,
                            color: active ? p.textPrimary : p.textSecondary,
                          ),
                        ),
                        const SizedBox(width: 6),
                        Text(
                          '$count',
                          style: TextStyle(
                            fontSize: 10.5,
                            fontFamily: 'monospace',
                            fontWeight: FontWeight.w700,
                            color: active ? col : p.textMuted,
                          ),
                        ),
                      ],
                    ),
                  ),
                );
              },
            ),
          ),

          const SizedBox(height: 14),

          // MAIN CONTENT AREA
          Expanded(
            child: _mode == MirrorViewMode.kanban
                ? _buildKanbanView(filtered, p)
                : Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Expanded(
                        flex: 6,
                        child: _mode == MirrorViewMode.bento
                            ? _buildBentoGrid(filtered, selected, p)
                            : _buildEngineerTable(filtered, selected, p),
                      ),
                      const SizedBox(width: 14),
                      Expanded(
                        flex: 5,
                        child: selected != null
                            ? ProjectDossierPane(
                                project: selected,
                                onExpand: () => widget.onExpandProject(selected!),
                                onToast: _toast,
                              )
                            : Center(
                                child: Text('Select a project to inspect.',
                                    style: TextStyle(color: p.textMuted)),
                              ),
                      ),
                    ],
                  ),
          ),
        ],
      ),
    );
  }

  Widget _buildBentoGrid(
    List<WorkspaceProject> items,
    WorkspaceProject? selected,
    LabPalette p,
  ) {
    if (items.isEmpty) {
      return Center(
        child: Text('No projects match current filters.',
            style: TextStyle(color: p.textMuted, fontSize: 13)),
      );
    }
    return LayoutBuilder(
      builder: (context, c) {
        final cols = c.maxWidth >= 620 ? 2 : 1;
        return GridView.builder(
          itemCount: items.length,
          gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
            crossAxisCount: cols,
            mainAxisSpacing: 10,
            crossAxisSpacing: 10,
            childAspectRatio: cols == 2 ? 1.48 : 2.35,
          ),
          itemBuilder: (_, idx) {
            final pr = items[idx];
            final isSel = selected?.folderName == pr.folderName;
            final accent = p.categoryColor(pr.category);
            final tel = WorkspaceTelemetryService.instance.forProject(pr.folderName);
            final isDropHover = _dropHoverFolder == pr.folderName;

            return DropTarget(
              onDragEntered: (_) => setState(() => _dropHoverFolder = pr.folderName),
              onDragExited: (_) {
                if (_dropHoverFolder == pr.folderName) {
                  setState(() => _dropHoverFolder = null);
                }
              },
              onDragDone: (details) async {
                setState(() => _dropHoverFolder = null);
                final paths = details.files.map((f) => f.path).toList();
                final n = await WorkspaceMirrorService.instance
                    .dropFilesIntoProject(pr, paths);
                if (n > 0) {
                  _toast('Dropped $n file(s) into ${pr.folderName}/');
                }
              },
              child: InkWell(
                onTap: () => setState(() => _selectedFolder = pr.folderName),
                onDoubleTap: () {
                  setState(() => _selectedFolder = pr.folderName);
                  widget.onExpandProject(pr);
                },
                borderRadius: BorderRadius.circular(14),
                child: AnimatedContainer(
                  duration: const Duration(milliseconds: 140),
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: isDropHover
                        ? p.emerald.withValues(alpha: 0.16)
                        : (isSel ? p.surfaceElevated : p.surface),
                    borderRadius: BorderRadius.circular(14),
                    border: Border.all(
                      color: isDropHover
                          ? p.emerald
                          : (isSel ? accent : p.border),
                      width: (isSel || isDropHover) ? 1.5 : 1.0,
                    ),
                    gradient: LinearGradient(
                      begin: Alignment.topLeft,
                      end: Alignment.bottomRight,
                      colors: [
                        accent.withValues(alpha: isSel ? 0.14 : (p.isDark ? 0.06 : 0.03)),
                        isSel ? p.surfaceElevated : p.surface,
                      ],
                      stops: const [0.0, 0.45],
                    ),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  pr.displayName,
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                  style: TextStyle(
                                    fontSize: 13.2,
                                    fontWeight: FontWeight.w800,
                                    color: p.textPrimary,
                                  ),
                                ),
                                const SizedBox(height: 2),
                                Text(
                                  '${pr.folderName}/ · ${pr.subcategory}',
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
                          CompletionArc(
                            percent: pr.completionPct,
                            color: accent,
                            size: 36,
                            strokeWidth: 3.1,
                          ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      Expanded(
                        child: Text(
                          isDropHover
                              ? 'Release to drop files directly into ${pr.folderName}/'
                              : pr.summary,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(
                            fontSize: 11.6,
                            color: isDropHover ? p.emerald : p.textSecondary,
                            height: 1.4,
                          ),
                        ),
                      ),
                      const SizedBox(height: 6),
                      Row(
                        children: [
                          if (tel.hasLiveService) ...[
                            LabBadge(
                              label: ':${tel.livePort}',
                              color: p.emerald,
                              pulsingDot: true,
                            ),
                            const SizedBox(width: 5),
                          ] else if (tel.gitDirty) ...[
                            LabBadge(
                              label: 'GIT',
                              color: p.amber,
                              icon: AppIcons.git,
                            ),
                            const SizedBox(width: 5),
                          ],
                          Expanded(
                            child: Wrap(
                              spacing: 4,
                              runSpacing: 4,
                              children: pr.effectiveStack.take(3).map((st) {
                                return Container(
                                  padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                  decoration: BoxDecoration(
                                    color: p.bg,
                                    borderRadius: BorderRadius.circular(5),
                                    border: Border.all(color: p.border),
                                  ),
                                  child: Text(
                                    st,
                                    style: TextStyle(
                                      fontSize: 9.8,
                                      fontFamily: 'monospace',
                                      color: p.textSecondary,
                                    ),
                                  ),
                                );
                              }).toList(),
                            ),
                          ),
                          Text(
                            WorkspaceTelemetryService.formatRelativeTime(pr.lastModified),
                            style: TextStyle(
                              fontSize: 10,
                              fontFamily: 'monospace',
                              color: p.textMuted,
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ),
            );
          },
        );
      },
    );
  }

  Widget _buildEngineerTable(
    List<WorkspaceProject> items,
    WorkspaceProject? selected,
    LabPalette p,
  ) {
    return Container(
      decoration: BoxDecoration(
        color: p.surface,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: p.border),
      ),
      clipBehavior: Clip.antiAlias,
      child: Column(
        children: [
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
            decoration: BoxDecoration(
              color: p.surfaceElevated,
              border: Border(bottom: BorderSide(color: p.border)),
            ),
            child: Row(
              children: [
                Expanded(flex: 4, child: _sortHead('PROJECT', 'name', p)),
                Expanded(flex: 2, child: Text('STATUS', style: _thStyle(p))),
                Expanded(flex: 2, child: _sortHead('PROGRESS', 'pct', p)),
                Expanded(flex: 1, child: _sortHead('FILES', 'files', p)),
                Expanded(flex: 2, child: _sortHead('UPDATED', 'updated', p)),
              ],
            ),
          ),
          Expanded(
            child: ListView.builder(
              itemCount: items.length,
              itemBuilder: (_, idx) {
                final pr = items[idx];
                final isSel = selected?.folderName == pr.folderName;
                final accent = p.categoryColor(pr.category);
                return InkWell(
                  onTap: () => setState(() => _selectedFolder = pr.folderName),
                  onDoubleTap: () {
                    setState(() => _selectedFolder = pr.folderName);
                    widget.onExpandProject(pr);
                  },
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                    decoration: BoxDecoration(
                      color: isSel ? accent.withValues(alpha: 0.12) : Colors.transparent,
                      border: Border(
                        bottom: BorderSide(color: p.border.withValues(alpha: 0.6), width: 0.7),
                      ),
                    ),
                    child: Row(
                      children: [
                        Expanded(
                          flex: 4,
                          child: Row(
                            children: [
                              Container(
                                width: 7,
                                height: 7,
                                decoration: BoxDecoration(color: accent, shape: BoxShape.circle),
                              ),
                              const SizedBox(width: 8),
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      pr.displayName,
                                      maxLines: 1,
                                      overflow: TextOverflow.ellipsis,
                                      style: TextStyle(
                                        fontSize: 12.2,
                                        fontWeight: FontWeight.w700,
                                        color: p.textPrimary,
                                      ),
                                    ),
                                    Text(
                                      '${pr.folderName}/',
                                      maxLines: 1,
                                      overflow: TextOverflow.ellipsis,
                                      style: TextStyle(
                                        fontSize: 10,
                                        fontFamily: 'monospace',
                                        color: p.textMuted,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ],
                          ),
                        ),
                        Expanded(
                          flex: 2,
                          child: Align(
                            alignment: Alignment.centerLeft,
                            child: LabBadge(
                              label: pr.status.toUpperCase(),
                              color: p.statusColor(pr.status),
                            ),
                          ),
                        ),
                        Expanded(
                          flex: 2,
                          child: Row(
                            children: [
                              Expanded(
                                child: ClipRRect(
                                  borderRadius: BorderRadius.circular(4),
                                  child: LinearProgressIndicator(
                                    value: pr.completionPct / 100.0,
                                    minHeight: 5,
                                    backgroundColor: p.border,
                                    valueColor: AlwaysStoppedAnimation(accent),
                                  ),
                                ),
                              ),
                              const SizedBox(width: 6),
                              Text(
                                '${pr.completionPct}%',
                                style: TextStyle(
                                  fontSize: 10.5,
                                  fontFamily: 'monospace',
                                  color: p.textSecondary,
                                ),
                              ),
                            ],
                          ),
                        ),
                        Expanded(
                          flex: 1,
                          child: Text(
                            '${pr.fileCount}',
                            style: TextStyle(
                              fontSize: 11.5,
                              fontFamily: 'monospace',
                              color: p.textSecondary,
                            ),
                          ),
                        ),
                        Expanded(
                          flex: 2,
                          child: Text(
                            WorkspaceTelemetryService.formatRelativeTime(pr.lastModified),
                            style: TextStyle(
                              fontSize: 11,
                              fontFamily: 'monospace',
                              color: p.textMuted,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                );
              },
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildKanbanView(List<WorkspaceProject> items, LabPalette p) {
    const cols = [
      ('planned', 'Planned'),
      ('active', 'Active Builds'),
      ('paused', 'Paused'),
      ('completed', 'Completed'),
    ];
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: cols.map((colDef) {
        final stKey = colDef.$1;
        final colTitle = colDef.$2;
        final colColor = p.statusColor(stKey);
        final list = items.where((x) => x.status == stKey).toList();
        return Expanded(
          child: Padding(
            padding: const EdgeInsets.only(right: 10),
            child: DragTarget<WorkspaceProject>(
              onWillAcceptWithDetails: (d) => d.data.status != stKey,
              onAcceptWithDetails: (d) async {
                final pr = d.data;
                await WorkspaceMirrorService.instance.updateProjectManifest(
                  pr,
                  status: stKey,
                  completionPct: stKey == 'completed' ? 100 : pr.completionPct,
                );
                _toast('Moved "${pr.displayName}" → ${colTitle.toUpperCase()}');
              },
              builder: (context, cand, _) {
                final hovering = cand.isNotEmpty;
                return AnimatedContainer(
                  duration: const Duration(milliseconds: 140),
                  decoration: BoxDecoration(
                    color: hovering
                        ? colColor.withValues(alpha: 0.10)
                        : p.surface.withValues(alpha: 0.8),
                    borderRadius: BorderRadius.circular(14),
                    border: Border.all(
                      color: hovering ? colColor : p.border,
                      width: hovering ? 1.6 : 1.0,
                    ),
                  ),
                  child: Column(
                    children: [
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                        decoration: BoxDecoration(
                          border: Border(bottom: BorderSide(color: p.border)),
                        ),
                        child: Row(
                          children: [
                            Container(
                              width: 8,
                              height: 8,
                              decoration: BoxDecoration(color: colColor, shape: BoxShape.circle),
                            ),
                            const SizedBox(width: 8),
                            Expanded(
                              child: Text(
                                colTitle,
                                style: TextStyle(
                                  fontSize: 12.5,
                                  fontWeight: FontWeight.w800,
                                  color: p.textPrimary,
                                ),
                              ),
                            ),
                            LabBadge(label: '${list.length}', color: colColor),
                          ],
                        ),
                      ),
                      Expanded(
                        child: ListView.builder(
                          padding: const EdgeInsets.all(8),
                          itemCount: list.length,
                          itemBuilder: (_, idx) {
                            final pr = list[idx];
                            final accent = p.categoryColor(pr.category);
                            final card = Container(
                              margin: const EdgeInsets.only(bottom: 8),
                              padding: const EdgeInsets.all(11),
                              decoration: BoxDecoration(
                                color: p.surfaceElevated,
                                borderRadius: BorderRadius.circular(11),
                                border: Border.all(color: p.border),
                              ),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Row(
                                    children: [
                                      Expanded(
                                        child: Text(
                                          pr.displayName,
                                          maxLines: 1,
                                          overflow: TextOverflow.ellipsis,
                                          style: TextStyle(
                                            fontSize: 12,
                                            fontWeight: FontWeight.w700,
                                            color: p.textPrimary,
                                          ),
                                        ),
                                      ),
                                      Text(
                                        '${pr.completionPct}%',
                                        style: TextStyle(
                                          fontSize: 10.5,
                                          fontFamily: 'monospace',
                                          fontWeight: FontWeight.w700,
                                          color: accent,
                                        ),
                                      ),
                                    ],
                                  ),
                                  const SizedBox(height: 4),
                                  Text(
                                    pr.summary,
                                    maxLines: 2,
                                    overflow: TextOverflow.ellipsis,
                                    style: TextStyle(
                                      fontSize: 11,
                                      color: p.textSecondary,
                                      height: 1.35,
                                    ),
                                  ),
                                  const SizedBox(height: 7),
                                  Row(
                                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                    children: [
                                      Text(
                                        '${pr.folderName}/',
                                        style: TextStyle(
                                          fontSize: 9.8,
                                          fontFamily: 'monospace',
                                          color: p.textMuted,
                                        ),
                                      ),
                                      InkWell(
                                        onTap: () {
                                          setState(() => _selectedFolder = pr.folderName);
                                          widget.onExpandProject(pr);
                                        },
                                        child: Text(
                                          'Expand ↗',
                                          style: TextStyle(
                                            fontSize: 10.5,
                                            fontWeight: FontWeight.w700,
                                            color: p.sky,
                                          ),
                                        ),
                                      ),
                                    ],
                                  ),
                                ],
                              ),
                            );
                            return Draggable<WorkspaceProject>(
                              data: pr,
                              feedback: Material(
                                color: Colors.transparent,
                                child: SizedBox(width: 240, child: Opacity(opacity: 0.9, child: card)),
                              ),
                              childWhenDragging: Opacity(opacity: 0.3, child: card),
                              child: GestureDetector(
                                onDoubleTap: () {
                                  setState(() => _selectedFolder = pr.folderName);
                                  widget.onExpandProject(pr);
                                },
                                child: card,
                              ),
                            );
                          },
                        ),
                      ),
                    ],
                  ),
                );
              },
            ),
          ),
        );
      }).toList(),
    );
  }

  Widget _modeBtn(MirrorViewMode m, IconData icon, String label) {
    final p = AppTheme.palette;
    final active = _mode == m;
    return InkWell(
      onTap: () => setState(() => _mode = m),
      borderRadius: BorderRadius.circular(7),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
        decoration: BoxDecoration(
          color: active ? p.accentPrimary.withValues(alpha: 0.18) : Colors.transparent,
          borderRadius: BorderRadius.circular(7),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, size: 13.5, color: active ? p.accentPrimary : p.textMuted),
            const SizedBox(width: 5),
            Text(
              label,
              style: TextStyle(
                fontSize: 11.5,
                fontWeight: active ? FontWeight.w700 : FontWeight.w500,
                color: active ? p.textPrimary : p.textSecondary,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _toolbarIconBtn(IconData icon, String tip, VoidCallback onTap) {
    final p = AppTheme.palette;
    return Tooltip(
      message: tip,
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

  TextStyle _thStyle(LabPalette p) => TextStyle(
        fontSize: 9.8,
        fontWeight: FontWeight.w800,
        letterSpacing: 0.8,
        color: p.textMuted,
      );

  Widget _pulseMetric(String label, String value, Color color) {
    final p = AppTheme.palette;
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Text(
          value,
          style: TextStyle(
            fontSize: 13.5,
            fontWeight: FontWeight.w900,
            fontFamily: 'monospace',
            color: color,
          ),
        ),
        const SizedBox(width: 5),
        Text(
          label,
          style: TextStyle(
            fontSize: 9.5,
            fontWeight: FontWeight.w700,
            letterSpacing: 0.7,
            color: p.textMuted,
          ),
        ),
      ],
    );
  }

  Widget _pulseDivider(LabPalette p) => Container(
        width: 1,
        height: 14,
        margin: const EdgeInsets.symmetric(horizontal: 12),
        color: p.border,
      );

  Widget _sortHead(String label, String key, LabPalette p) {
    final active = _tableSort == key;
    return InkWell(
      onTap: () => setState(() => _tableSort = key),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            label,
            style: _thStyle(p).copyWith(color: active ? p.accentPrimary : p.textMuted),
          ),
          if (active) Icon(AppIcons.chevronDown, size: 13, color: p.accentPrimary),
        ],
      ),
    );
  }
}
