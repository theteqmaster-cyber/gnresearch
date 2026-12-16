import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:intl/intl.dart';
import '../core/app_icons.dart';
import '../core/theme.dart';
import '../models/workspace_project.dart';
import '../services/rag_index_service.dart';
import '../services/workspace_mirror_service.dart';
import '../widgets/glass_container.dart';
import '../widgets/icon_first_button.dart';

/// Live Real-Time Workspace Mirror (Ulwazi Zero-Copy Local Library pattern).
/// Mirrors categories, subcategories, projects, and subfolders directly from ~/Desktop/gnresearch.
class WorkspaceMirrorRoom extends StatefulWidget {
  final String? initialSelectedFolder;
  final Function(WorkspaceProject) onAskAiAboutProject;
  final VoidCallback onOpenQLinker;

  const WorkspaceMirrorRoom({
    super.key,
    this.initialSelectedFolder,
    required this.onAskAiAboutProject,
    required this.onOpenQLinker,
  });

  @override
  State<WorkspaceMirrorRoom> createState() => _WorkspaceMirrorRoomState();
}

class _WorkspaceMirrorRoomState extends State<WorkspaceMirrorRoom> {
  final TextEditingController _searchCtrl = TextEditingController();
  String _selectedCategory = 'All';
  String _selectedSubcategory = 'All';
  String _selectedStatus = 'all';
  String? _selectedFolder;
  bool _isRescanning = false;

  @override
  void initState() {
    super.initState();
    _selectedFolder = widget.initialSelectedFolder;
    WorkspaceMirrorService.instance.projects.addListener(_onProjectsChanged);
  }

  @override
  void didUpdateWidget(covariant WorkspaceMirrorRoom oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.initialSelectedFolder != null &&
        widget.initialSelectedFolder != oldWidget.initialSelectedFolder) {
      setState(() => _selectedFolder = widget.initialSelectedFolder);
    }
  }

  @override
  void dispose() {
    WorkspaceMirrorService.instance.projects.removeListener(_onProjectsChanged);
    _searchCtrl.dispose();
    super.dispose();
  }

  void _onProjectsChanged() {
    if (!mounted) return;
    RagIndexService.instance
        .rebuildFromProjects(WorkspaceMirrorService.instance.projects.value);
    setState(() {});
  }

  Future<void> _handleRescan() async {
    setState(() => _isRescanning = true);
    final list = await WorkspaceMirrorService.instance.rescan();
    RagIndexService.instance.rebuildFromProjects(list);
    if (mounted) setState(() => _isRescanning = false);
  }

  List<WorkspaceProject> _filteredProjects(List<WorkspaceProject> all) {
    final q = _searchCtrl.text.trim().toLowerCase();
    final tokens = q.split(RegExp(r'[\s_\-/]+')).where((e) => e.isNotEmpty).toList();

    return all.where((pr) {
      if (_selectedCategory != 'All' && pr.category != _selectedCategory) {
        return false;
      }
      if (_selectedSubcategory != 'All' && pr.subcategory != _selectedSubcategory) {
        return false;
      }
      if (_selectedStatus != 'all' && pr.status != _selectedStatus) {
        return false;
      }
      if (tokens.isNotEmpty) {
        final hay = pr.searchableHaystack;
        for (final t in tokens) {
          if (!hay.contains(t)) return false;
        }
      }
      return true;
    }).toList();
  }

  void _showNewProjectDialog() {
    final nameCtrl = TextEditingController();
    final subCtrl = TextEditingController(text: 'New Prototype');
    final sumCtrl = TextEditingController();
    String category = 'Flagship & AI Systems';

    showDialog(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setDlg) => Dialog(
          backgroundColor: Colors.transparent,
          child: GlassContainer(
            width: 470,
            padding: const EdgeInsets.all(22),
            backgroundColor: Colors.white.withValues(alpha: 0.97),
            borderRadius: AppTheme.radiusCard,
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    const Text(
                      'Scaffold New Project Folder',
                      style: TextStyle(
                        fontSize: 16,
                        fontWeight: FontWeight.w700,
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
                const SizedBox(height: 6),
                const Text(
                  'Creates a real directory in ~/Desktop/gnresearch/ with a starter .gnresearch.json ready for Antigravity.',
                  style: TextStyle(fontSize: 11.5, color: AppTheme.textMuted),
                ),
                const SizedBox(height: 16),
                _dialogField(nameCtrl, 'Folder Name', 'e.g. edge voice lab'),
                const SizedBox(height: 10),
                DropdownButtonFormField<String>(
                  initialValue: category,
                  decoration: InputDecoration(
                    labelText: 'Category',
                    labelStyle: const TextStyle(fontSize: 12, color: AppTheme.textSecondary),
                    filled: true,
                    fillColor: AppTheme.ceramicBackground,
                    border: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(10),
                      borderSide: const BorderSide(color: AppTheme.ceramicBorder),
                    ),
                    contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                  ),
                  items: const [
                    'Flagship & AI Systems',
                    'Systems & Linux Ops',
                    'Academic & Research',
                    'Career & Client',
                    'Inbox & Planned',
                  ]
                      .map((c) => DropdownMenuItem(value: c, child: Text(c, style: const TextStyle(fontSize: 13))))
                      .toList(),
                  onChanged: (v) {
                    if (v != null) setDlg(() => category = v);
                  },
                ),
                const SizedBox(height: 10),
                _dialogField(subCtrl, 'Subcategory', 'e.g. Wireless Display, ML Pipeline'),
                const SizedBox(height: 10),
                _dialogField(sumCtrl, 'Goal Summary (optional)', 'One sentence describing what you want to build...', maxLines: 2),
                const SizedBox(height: 18),
                Row(
                  mainAxisAlignment: MainAxisAlignment.end,
                  children: [
                    TextButton(
                      onPressed: () => Navigator.of(ctx).pop(),
                      child: const Text('Cancel', style: TextStyle(color: AppTheme.textSecondary)),
                    ),
                    const SizedBox(width: 8),
                    ElevatedButton(
                      onPressed: () async {
                        if (nameCtrl.text.trim().isEmpty) return;
                        final created = await WorkspaceMirrorService.instance.scaffoldNewProject(
                          folderName: nameCtrl.text.trim(),
                          category: category,
                          subcategory: subCtrl.text.trim().isEmpty ? 'General' : subCtrl.text.trim(),
                          summary: sumCtrl.text.trim(),
                        );
                        if (ctx.mounted) Navigator.of(ctx).pop();
                        if (mounted) {
                          setState(() => _selectedFolder = created.folderName);
                        }
                      },
                      style: ElevatedButton.styleFrom(
                        backgroundColor: AppTheme.accentSlate,
                        foregroundColor: Colors.white,
                        elevation: 0,
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                      ),
                      child: const Text('Create Folder'),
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

  Widget _dialogField(TextEditingController ctrl, String label, String hint, {int maxLines = 1}) {
    return TextField(
      controller: ctrl,
      maxLines: maxLines,
      style: const TextStyle(fontSize: 13, color: AppTheme.textPrimary),
      decoration: InputDecoration(
        labelText: label,
        hintText: hint,
        labelStyle: const TextStyle(fontSize: 12, color: AppTheme.textSecondary),
        hintStyle: const TextStyle(fontSize: 12, color: AppTheme.textMuted),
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
        contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      ),
    );
  }

  void _copyPortfolioSnapshot() {
    final md = WorkspaceMirrorService.instance.buildLivePortfolioMarkdown();
    Clipboard.setData(ClipboardData(text: md));
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text('Copied live Markdown portfolio snapshot to clipboard.'),
        duration: Duration(seconds: 2),
      ),
    );
  }

  Color _statusColor(String status) {
    switch (status) {
      case 'active':
        return AppTheme.accentStatusActive;
      case 'completed':
        return AppTheme.accentSlate;
      case 'paused':
        return AppTheme.accentStatusPaused;
      default:
        return AppTheme.accentStatusBacklog;
    }
  }

  @override
  Widget build(BuildContext context) {
    final all = WorkspaceMirrorService.instance.projects.value;
    final filtered = _filteredProjects(all);
    final categories = ['All', ...WorkspaceMirrorService.instance.getCategories()];
    final subcategories = [
      'All',
      ...WorkspaceMirrorService.instance
          .getSubcategories(_selectedCategory == 'All' ? null : _selectedCategory),
    ];

    if (!subcategories.contains(_selectedSubcategory)) {
      _selectedSubcategory = 'All';
    }

    WorkspaceProject? selectedProject;
    if (_selectedFolder != null) {
      for (final pr in all) {
        if (pr.folderName == _selectedFolder) {
          selectedProject = pr;
          break;
        }
      }
    }
    selectedProject ??= filtered.isNotEmpty ? filtered.first : null;

    final manifestCount = all.where((p) => p.hasManifest).length;
    final activeCount = all.where((p) => p.status == 'active').length;

    return Padding(
      padding: const EdgeInsets.fromLTRB(24, 16, 24, 16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // --- HEADER BAR ---
          Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        const Text(
                          'Workspace Mirror',
                          style: TextStyle(
                            fontSize: 21,
                            fontWeight: FontWeight.w700,
                            letterSpacing: -0.4,
                            color: AppTheme.textPrimary,
                          ),
                        ),
                        const SizedBox(width: 12),
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 3),
                          decoration: BoxDecoration(
                            color: AppTheme.accentStatusActive.withValues(alpha: 0.12),
                            borderRadius: BorderRadius.circular(20),
                            border: Border.all(
                              color: AppTheme.accentStatusActive.withValues(alpha: 0.3),
                            ),
                          ),
                          child: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Container(
                                width: 6,
                                height: 6,
                                decoration: const BoxDecoration(
                                  color: AppTheme.accentStatusActive,
                                  shape: BoxShape.circle,
                                ),
                              ),
                              const SizedBox(width: 6),
                              Text(
                                'LIVE • ${all.length} FOLDERS • $manifestCount MANIFESTS • $activeCount ACTIVE',
                                style: const TextStyle(
                                  fontSize: 10,
                                  fontWeight: FontWeight.w700,
                                  letterSpacing: 0.5,
                                  color: AppTheme.accentStatusActive,
                                ),
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 3),
                    Text(
                      'Real-time zero-copy mirror of ${WorkspaceMirrorService.instance.workspaceRoot}',
                      style: const TextStyle(fontSize: 11.5, color: AppTheme.textMuted),
                    ),
                  ],
                ),
              ),
              IconFirstButton(
                icon: AppIcons.copy,
                tooltip: 'Copy Live Portfolio Snapshot (Markdown)',
                size: 34,
                iconSize: 16,
                onTap: _copyPortfolioSnapshot,
              ),
              const SizedBox(width: 6),
              IconFirstButton(
                icon: AppIcons.refresh,
                tooltip: 'Rescan Filesystem Now',
                size: 34,
                iconSize: 16,
                onTap: _isRescanning ? () {} : _handleRescan,
              ),
              const SizedBox(width: 8),
              OutlinedButton.icon(
                onPressed: widget.onOpenQLinker,
                style: OutlinedButton.styleFrom(
                  foregroundColor: AppTheme.accentSlate,
                  side: const BorderSide(color: AppTheme.ceramicBorder),
                  backgroundColor: Colors.white.withValues(alpha: 0.8),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(9)),
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                ),
                icon: const Icon(AppIcons.qlinker, size: 15),
                label: const Text('QLinker (Ctrl+K)', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
              ),
              const SizedBox(width: 8),
              ElevatedButton.icon(
                onPressed: _showNewProjectDialog,
                style: ElevatedButton.styleFrom(
                  backgroundColor: AppTheme.accentSlate,
                  foregroundColor: Colors.white,
                  elevation: 0,
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(9)),
                  padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 10),
                ),
                icon: const Icon(AppIcons.add, size: 15),
                label: const Text('New Project', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
              ),
            ],
          ),

          const SizedBox(height: 12),

          // --- SEARCH + STATUS ROW ---
          Row(
            children: [
              Expanded(
                child: GlassContainer(
                  height: 38,
                  padding: const EdgeInsets.symmetric(horizontal: 12),
                  borderRadius: 10,
                  backgroundColor: Colors.white.withValues(alpha: 0.92),
                  child: Row(
                    children: [
                      const Icon(AppIcons.search, size: 15, color: AppTheme.textMuted),
                      const SizedBox(width: 8),
                      Expanded(
                        child: TextField(
                          controller: _searchCtrl,
                          onChanged: (_) => setState(() {}),
                          style: const TextStyle(fontSize: 12.5, color: AppTheme.textPrimary),
                          decoration: const InputDecoration(
                            hintText: 'Instant filter across folders, stacks, tags, subfolders, and summaries...',
                            hintStyle: TextStyle(fontSize: 12, color: AppTheme.textMuted),
                            border: InputBorder.none,
                            isDense: true,
                          ),
                        ),
                      ),
                      if (_searchCtrl.text.isNotEmpty)
                        InkWell(
                          onTap: () {
                            _searchCtrl.clear();
                            setState(() {});
                          },
                          child: const Icon(AppIcons.close, size: 14, color: AppTheme.textMuted),
                        ),
                    ],
                  ),
                ),
              ),
              const SizedBox(width: 10),
              for (final (key, lbl) in [
                ('all', 'All'),
                ('active', 'Active'),
                ('completed', 'Completed'),
                ('planned', 'Planned'),
              ])
                Padding(
                  padding: const EdgeInsets.only(left: 5),
                  child: _filterPill(
                    label: lbl,
                    selected: _selectedStatus == key,
                    onTap: () => setState(() => _selectedStatus = key),
                  ),
                ),
            ],
          ),

          const SizedBox(height: 10),

          // --- REAL-TIME CATEGORIES & SUBCATEGORIES STRIP ---
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: Row(
              children: [
                for (final cat in categories)
                  Padding(
                    padding: const EdgeInsets.only(right: 6),
                    child: _categoryChip(
                      label: cat,
                      count: cat == 'All'
                          ? all.length
                          : all.where((p) => p.category == cat).length,
                      selected: _selectedCategory == cat,
                      onTap: () => setState(() {
                        _selectedCategory = cat;
                        _selectedSubcategory = 'All';
                      }),
                    ),
                  ),
              ],
            ),
          ),

          if (_selectedCategory != 'All' && subcategories.length > 2) ...[
            const SizedBox(height: 6),
            SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              child: Row(
                children: [
                  const Text(
                    'SUBCATEGORY:',
                    style: TextStyle(
                      fontSize: 9.5,
                      fontWeight: FontWeight.w700,
                      letterSpacing: 0.7,
                      color: AppTheme.textMuted,
                    ),
                  ),
                  const SizedBox(width: 8),
                  for (final sub in subcategories)
                    Padding(
                      padding: const EdgeInsets.only(right: 5),
                      child: _filterPill(
                        label: sub,
                        selected: _selectedSubcategory == sub,
                        compact: true,
                        onTap: () => setState(() => _selectedSubcategory = sub),
                      ),
                    ),
                ],
              ),
            ),
          ],

          const SizedBox(height: 12),

          // --- MASTER-DETAIL SPLIT WORKSPACE ---
          Expanded(
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // Left/Center: Project Cards List
                Expanded(
                  flex: 6,
                  child: filtered.isEmpty
                      ? Center(
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              const Icon(AppIcons.folderOpen, size: 34, color: AppTheme.textMuted),
                              const SizedBox(height: 10),
                              const Text(
                                'No folders match the current filters.',
                                style: TextStyle(fontSize: 13.5, fontWeight: FontWeight.w600, color: AppTheme.textPrimary),
                              ),
                              const SizedBox(height: 6),
                              TextButton(
                                onPressed: () => setState(() {
                                  _selectedCategory = 'All';
                                  _selectedSubcategory = 'All';
                                  _selectedStatus = 'all';
                                  _searchCtrl.clear();
                                }),
                                child: const Text('Reset Filters'),
                              ),
                            ],
                          ),
                        )
                      : ListView.builder(
                          itemCount: filtered.length,
                          padding: const EdgeInsets.only(right: 8, bottom: 16),
                          itemBuilder: (context, idx) {
                            final pr = filtered[idx];
                            final isSel = selectedProject?.folderName == pr.folderName;
                            return _buildProjectCard(pr, isSel);
                          },
                        ),
                ),

                const SizedBox(width: 12),

                // Right: Live Project Inspector Panel
                Expanded(
                  flex: 5,
                  child: selectedProject == null
                      ? const GlassContainer(
                          child: Center(
                            child: Text(
                              'Select a project folder to inspect live details.',
                              style: TextStyle(fontSize: 12.5, color: AppTheme.textMuted),
                            ),
                          ),
                        )
                      : _buildInspectorPanel(selectedProject),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _categoryChip({
    required String label,
    required int count,
    required bool selected,
    required VoidCallback onTap,
  }) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(8),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 6),
        decoration: BoxDecoration(
          color: selected ? AppTheme.accentSlate : Colors.white.withValues(alpha: 0.8),
          borderRadius: BorderRadius.circular(8),
          border: Border.all(
            color: selected ? AppTheme.accentSlate : AppTheme.ceramicBorder,
          ),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              label,
              style: TextStyle(
                fontSize: 11.5,
                fontWeight: selected ? FontWeight.w600 : FontWeight.w500,
                color: selected ? Colors.white : AppTheme.textSecondary,
              ),
            ),
            const SizedBox(width: 6),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 1),
              decoration: BoxDecoration(
                color: selected
                    ? Colors.white.withValues(alpha: 0.2)
                    : AppTheme.accentPillBg,
                borderRadius: BorderRadius.circular(6),
              ),
              child: Text(
                '$count',
                style: TextStyle(
                  fontSize: 10,
                  fontWeight: FontWeight.w700,
                  color: selected ? Colors.white : AppTheme.textSecondary,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _filterPill({
    required String label,
    required bool selected,
    required VoidCallback onTap,
    bool compact = false,
  }) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(7),
      child: Container(
        padding: EdgeInsets.symmetric(
          horizontal: compact ? 9 : 11,
          vertical: compact ? 4 : 8,
        ),
        decoration: BoxDecoration(
          color: selected ? AppTheme.accentSlate : Colors.white.withValues(alpha: 0.78),
          borderRadius: BorderRadius.circular(7),
          border: Border.all(
            color: selected ? AppTheme.accentSlate : AppTheme.ceramicBorder,
          ),
        ),
        child: Text(
          label,
          style: TextStyle(
            fontSize: compact ? 10.5 : 11.5,
            fontWeight: selected ? FontWeight.w600 : FontWeight.w500,
            color: selected ? Colors.white : AppTheme.textSecondary,
          ),
        ),
      ),
    );
  }

  Widget _buildProjectCard(WorkspaceProject pr, bool isSelected) {
    final sColor = _statusColor(pr.status);
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: InkWell(
        onTap: () => setState(() => _selectedFolder = pr.folderName),
        borderRadius: BorderRadius.circular(12),
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 140),
          padding: const EdgeInsets.symmetric(horizontal: 15, vertical: 12),
          decoration: BoxDecoration(
            color: isSelected ? Colors.white : Colors.white.withValues(alpha: 0.78),
            borderRadius: BorderRadius.circular(12),
            border: Border.all(
              color: isSelected ? AppTheme.accentSlate : AppTheme.ceramicBorder,
              width: isSelected ? 1.5 : 1.0,
            ),
            boxShadow: isSelected
                ? [
                    BoxShadow(
                      color: Colors.black.withValues(alpha: 0.05),
                      blurRadius: 10,
                      offset: const Offset(0, 3),
                    )
                  ]
                : null,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Container(
                    width: 8,
                    height: 8,
                    decoration: BoxDecoration(color: sColor, shape: BoxShape.circle),
                  ),
                  const SizedBox(width: 9),
                  Expanded(
                    child: Text(
                      pr.displayName,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(
                        fontSize: 14,
                        fontWeight: FontWeight.w700,
                        color: AppTheme.textPrimary,
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                    decoration: BoxDecoration(
                      color: pr.hasManifest
                          ? AppTheme.accentStatusActive.withValues(alpha: 0.1)
                          : AppTheme.accentStatusPaused.withValues(alpha: 0.12),
                      borderRadius: BorderRadius.circular(5),
                    ),
                    child: Text(
                      pr.hasManifest ? '${pr.completionPct}%' : 'LIVE ONLY',
                      style: TextStyle(
                        fontSize: 10,
                        fontWeight: FontWeight.w700,
                        color: pr.hasManifest
                            ? AppTheme.accentStatusActive
                            : AppTheme.accentStatusPaused,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 4),
              Text(
                '${pr.folderName}/  •  ${pr.category} › ${pr.subcategory}',
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(fontSize: 11, color: AppTheme.textMuted),
              ),
              const SizedBox(height: 6),
              Text(
                pr.summary,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(fontSize: 12, color: AppTheme.textSecondary, height: 1.38),
              ),
              const SizedBox(height: 8),
              Row(
                children: [
                  Expanded(
                    child: Wrap(
                      spacing: 5,
                      runSpacing: 4,
                      children: pr.effectiveStack.take(4).map((tech) {
                        return Container(
                          padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                          decoration: BoxDecoration(
                            color: AppTheme.accentPillBg,
                            borderRadius: BorderRadius.circular(5),
                          ),
                          child: Text(
                            tech,
                            style: const TextStyle(
                              fontSize: 10,
                              fontWeight: FontWeight.w600,
                              color: AppTheme.textSecondary,
                            ),
                          ),
                        );
                      }).toList(),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Text(
                    '${pr.totalSubfolders} dirs • ${pr.fileCount} files • ${DateFormat('MMM d').format(pr.lastModified)}',
                    style: const TextStyle(fontSize: 10.5, color: AppTheme.textMuted),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildInspectorPanel(WorkspaceProject pr) {
    return GlassContainer(
      padding: const EdgeInsets.all(18),
      borderRadius: AppTheme.radiusCard,
      backgroundColor: Colors.white.withValues(alpha: 0.94),
      child: SingleChildScrollView(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Title + Status
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        pr.displayName,
                        style: const TextStyle(
                          fontSize: 17,
                          fontWeight: FontWeight.w700,
                          color: AppTheme.textPrimary,
                          letterSpacing: -0.3,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        '${pr.folderName}/  •  ${pr.category} › ${pr.subcategory}',
                        style: const TextStyle(fontSize: 11.5, color: AppTheme.textMuted),
                      ),
                    ],
                  ),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                  decoration: BoxDecoration(
                    color: _statusColor(pr.status).withValues(alpha: 0.12),
                    borderRadius: BorderRadius.circular(6),
                  ),
                  child: Text(
                    '${pr.status.toUpperCase()} • ${pr.completionPct}%',
                    style: TextStyle(
                      fontSize: 10,
                      fontWeight: FontWeight.w700,
                      color: _statusColor(pr.status),
                    ),
                  ),
                ),
              ],
            ),

            const SizedBox(height: 10),

            // Progress bar
            ClipRRect(
              borderRadius: BorderRadius.circular(4),
              child: LinearProgressIndicator(
                value: pr.completionPct / 100.0,
                minHeight: 5,
                backgroundColor: AppTheme.ceramicElevated,
                valueColor: AlwaysStoppedAnimation<Color>(_statusColor(pr.status)),
              ),
            ),

            const SizedBox(height: 12),

            // Ulwazi-style Quick Action Row (Zero-copy native hooks)
            Wrap(
              spacing: 7,
              runSpacing: 7,
              children: [
                ElevatedButton.icon(
                  onPressed: () => widget.onAskAiAboutProject(pr),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: AppTheme.accentSlate,
                    foregroundColor: Colors.white,
                    elevation: 0,
                    padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 8),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                  ),
                  icon: const Icon(AppIcons.chat, size: 14),
                  label: const Text('Ask Grounded AI', style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600)),
                ),
                if (pr.launchCmd.isNotEmpty)
                  ElevatedButton.icon(
                    onPressed: () async {
                      final ok = await WorkspaceMirrorService.instance.runLaunchCommand(pr);
                      if (mounted) {
                        ScaffoldMessenger.of(context).showSnackBar(
                          SnackBar(
                            content: Text(ok
                                ? 'Launched "${pr.displayName}" (${pr.launchCmd})'
                                : 'Failed to run ${pr.launchCmd}'),
                            duration: const Duration(seconds: 2),
                          ),
                        );
                      }
                    },
                    style: ElevatedButton.styleFrom(
                      backgroundColor: AppTheme.accentStatusActive,
                      foregroundColor: Colors.white,
                      elevation: 0,
                      padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 8),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                    ),
                    icon: const Icon(AppIcons.play, size: 14),
                    label: const Text('Launch', style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600)),
                  ),
                OutlinedButton.icon(
                  onPressed: () => WorkspaceMirrorService.instance.openFolder(pr.dirPath),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: AppTheme.textPrimary,
                    side: const BorderSide(color: AppTheme.ceramicBorder),
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                  ),
                  icon: const Icon(AppIcons.folderOpen, size: 14),
                  label: const Text('Folder', style: TextStyle(fontSize: 11.5)),
                ),
                OutlinedButton.icon(
                  onPressed: () => WorkspaceMirrorService.instance.openInTerminal(pr.dirPath),
                  style: OutlinedButton.styleFrom(
                    foregroundColor: AppTheme.textPrimary,
                    side: const BorderSide(color: AppTheme.ceramicBorder),
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                  ),
                  icon: const Icon(AppIcons.terminal, size: 14),
                  label: const Text('Terminal', style: TextStyle(fontSize: 11.5)),
                ),
              ],
            ),

            const Divider(color: AppTheme.ceramicBorder, height: 24),

            // Manifest Intelligence Section
            _inspectorSection('SUMMARY', pr.summary),
            if (pr.problem.isNotEmpty) _inspectorSection('PROBLEM', pr.problem),
            if (pr.solution.isNotEmpty) _inspectorSection('SOLUTION', pr.solution),
            if (pr.impact.isNotEmpty) _inspectorSection('IMPACT & STATUS', pr.impact),

            if (pr.nextSteps.isNotEmpty) ...[
              const Text(
                'NEXT STEPS',
                style: TextStyle(
                  fontSize: 10,
                  fontWeight: FontWeight.w700,
                  letterSpacing: 0.8,
                  color: AppTheme.textMuted,
                ),
              ),
              const SizedBox(height: 5),
              for (final step in pr.nextSteps)
                Padding(
                  padding: const EdgeInsets.only(bottom: 4),
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text('•  ', style: TextStyle(fontWeight: FontWeight.w700, color: AppTheme.accentSlate)),
                      Expanded(
                        child: Text(step, style: const TextStyle(fontSize: 12, color: AppTheme.textPrimary)),
                      ),
                    ],
                  ),
                ),
              const SizedBox(height: 10),
            ],

            // Live Subfolders Mirror
            if (pr.subfolders.isNotEmpty) ...[
              Text(
                'LIVE SUBFOLDERS (${pr.subfolders.length})',
                style: const TextStyle(
                  fontSize: 10,
                  fontWeight: FontWeight.w700,
                  letterSpacing: 0.8,
                  color: AppTheme.textMuted,
                ),
              ),
              const SizedBox(height: 6),
              Wrap(
                spacing: 6,
                runSpacing: 6,
                children: pr.subfolders.map((sub) {
                  return InkWell(
                    onTap: () => WorkspaceMirrorService.instance.openFolder(sub.path),
                    borderRadius: BorderRadius.circular(7),
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 5),
                      decoration: BoxDecoration(
                        color: AppTheme.ceramicBackground,
                        borderRadius: BorderRadius.circular(7),
                        border: Border.all(color: AppTheme.ceramicBorder),
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          const Icon(AppIcons.gallery, size: 12, color: AppTheme.textSecondary),
                          const SizedBox(width: 5),
                          Text(
                            '${sub.name}/',
                            style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600, color: AppTheme.textPrimary),
                          ),
                          const SizedBox(width: 4),
                          Text(
                            '(${sub.directFileCount})',
                            style: const TextStyle(fontSize: 10, color: AppTheme.textMuted),
                          ),
                        ],
                      ),
                    ),
                  );
                }).toList(),
              ),
              const SizedBox(height: 14),
            ],

            // Live Reference Docs (Ulwazi zero-copy open via xdg-open)
            if (pr.keyDocs.isNotEmpty) ...[
              Text(
                'KEY FILES & DOCS (${pr.keyDocs.length})',
                style: const TextStyle(
                  fontSize: 10,
                  fontWeight: FontWeight.w700,
                  letterSpacing: 0.8,
                  color: AppTheme.textMuted,
                ),
              ),
              const SizedBox(height: 6),
              for (final doc in pr.keyDocs.take(10))
                Padding(
                  padding: const EdgeInsets.only(bottom: 4),
                  child: InkWell(
                    onTap: () => WorkspaceMirrorService.instance.openFile(doc.fullPath),
                    borderRadius: BorderRadius.circular(7),
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
                      decoration: BoxDecoration(
                        color: AppTheme.ceramicBackground.withValues(alpha: 0.7),
                        borderRadius: BorderRadius.circular(7),
                      ),
                      child: Row(
                        children: [
                          const Icon(AppIcons.document, size: 13, color: AppTheme.textSecondary),
                          const SizedBox(width: 8),
                          Expanded(
                            child: Text(
                              doc.relativePath,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(fontSize: 11.5, color: AppTheme.textPrimary),
                            ),
                          ),
                          const SizedBox(width: 6),
                          const Icon(AppIcons.external, size: 12, color: AppTheme.textMuted),
                        ],
                      ),
                    ),
                  ),
                ),
            ],
          ],
        ),
      ),
    );
  }

  Widget _inspectorSection(String title, String body) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 11),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            title,
            style: const TextStyle(
              fontSize: 10,
              fontWeight: FontWeight.w700,
              letterSpacing: 0.8,
              color: AppTheme.textMuted,
            ),
          ),
          const SizedBox(height: 3),
          Text(
            body,
            style: const TextStyle(fontSize: 12.5, color: AppTheme.textPrimary, height: 1.45),
          ),
        ],
      ),
    );
  }
}

