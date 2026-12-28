import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../core/app_icons.dart';
import '../core/theme.dart';
import '../models/workspace_project.dart';
import '../services/rag_index_service.dart';
import '../services/workspace_mirror_service.dart';
import '../services/workspace_telemetry_service.dart';
import 'lab_brand_mark.dart';

/// 3-Tab Interactive Engineering Dossier (Overview + Checklist | Files & Preview | Manifest Editor).
class ProjectDossierPane extends StatefulWidget {
  final WorkspaceProject project;
  final ValueChanged<WorkspaceProject> onAskAi;
  final ValueChanged<String> onToast;
  final VoidCallback? onClose;

  const ProjectDossierPane({
    super.key,
    required this.project,
    required this.onAskAi,
    required this.onToast,
    this.onClose,
  });

  @override
  State<ProjectDossierPane> createState() => _ProjectDossierPaneState();
}

class _ProjectDossierPaneState extends State<ProjectDossierPane> {
  int _tab = 0; // 0 = Overview, 1 = Files & Preview, 2 = Manifest Editor
  final _newStepCtrl = TextEditingController();

  // Files tab state
  List<FileTreeEntry> _files = [];
  FileTreeEntry? _previewEntry;
  String _previewContent = '';

  // Manifest editor controllers
  late TextEditingController _nameCtrl;
  late TextEditingController _subcatCtrl;
  late TextEditingController _summaryCtrl;
  late TextEditingController _launchCtrl;
  late TextEditingController _tagsCtrl;
  late String _editCategory;
  late String _editStatus;
  late int _editPct;
  bool _saving = false;

  static const _categories = [
    'Flagship & AI Systems',
    'Systems & Linux Ops',
    'Academic & Research',
    'Career & Client',
    'Inbox & Planned',
  ];

  static const _statuses = ['active', 'completed', 'paused', 'planned', 'archived'];

  @override
  void initState() {
    super.initState();
    _initForProject(widget.project);
  }

  @override
  void didUpdateWidget(covariant ProjectDossierPane oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.project.folderName != widget.project.folderName ||
        oldWidget.project.manifestUpdatedAt != widget.project.manifestUpdatedAt) {
      _initForProject(widget.project);
    }
  }

  void _initForProject(WorkspaceProject pr) {
    _nameCtrl = TextEditingController(text: pr.displayName);
    _subcatCtrl = TextEditingController(text: pr.subcategory);
    _summaryCtrl = TextEditingController(text: pr.summary);
    _launchCtrl = TextEditingController(text: pr.launchCmd);
    _tagsCtrl = TextEditingController(text: pr.tags.join(', '));
    _editCategory = _categories.contains(pr.category) ? pr.category : _categories.first;
    _editStatus = _statuses.contains(pr.status) ? pr.status : 'active';
    _editPct = pr.completionPct;
    _files = WorkspaceTelemetryService.instance.listProjectFiles(pr.dirPath);
    _previewEntry = null;
    _previewContent = '';
    for (final f in _files) {
      if (!f.isDirectory &&
          (f.name.toLowerCase() == 'readme.md' || f.name == '.gnresearch.json')) {
        _selectFile(f);
        break;
      }
    }
  }

  void _selectFile(FileTreeEntry entry) {
    if (entry.isDirectory) return;
    _previewEntry = entry;
    _previewContent = WorkspaceTelemetryService.instance.readSafePreview(entry.fullPath);
    if (mounted) setState(() {});
  }

  @override
  void dispose() {
    _newStepCtrl.dispose();
    _nameCtrl.dispose();
    _subcatCtrl.dispose();
    _summaryCtrl.dispose();
    _launchCtrl.dispose();
    _tagsCtrl.dispose();
    super.dispose();
  }

  Future<void> _completeStep(int index) async {
    final steps = List<String>.from(widget.project.nextSteps);
    if (index < 0 || index >= steps.length) return;
    final doneText = steps.removeAt(index);
    await WorkspaceMirrorService.instance.updateProjectManifest(
      widget.project,
      nextSteps: steps,
      completionPct: (widget.project.completionPct + 5).clamp(0, 100),
    );
    RagIndexService.instance
        .rebuildFromProjects(WorkspaceMirrorService.instance.projects.value);
    widget.onToast('Checked off: "$doneText"');
  }

  Future<void> _addStep() async {
    final txt = _newStepCtrl.text.trim();
    if (txt.isEmpty) return;
    final steps = [...widget.project.nextSteps, txt];
    _newStepCtrl.clear();
    await WorkspaceMirrorService.instance.updateProjectManifest(
      widget.project,
      nextSteps: steps,
    );
    RagIndexService.instance
        .rebuildFromProjects(WorkspaceMirrorService.instance.projects.value);
    widget.onToast('Added next step to .gnresearch.json');
  }

  Future<void> _saveManifest() async {
    setState(() => _saving = true);
    try {
      final tags = _tagsCtrl.text
          .split(',')
          .map((e) => e.trim().toLowerCase())
          .where((e) => e.isNotEmpty)
          .toList();
      await WorkspaceMirrorService.instance.updateProjectManifest(
        widget.project,
        name: _nameCtrl.text,
        category: _editCategory,
        subcategory: _subcatCtrl.text,
        status: _editStatus,
        completionPct: _editPct,
        summary: _summaryCtrl.text,
        launchCmd: _launchCtrl.text,
        tags: tags,
      );
      RagIndexService.instance
          .rebuildFromProjects(WorkspaceMirrorService.instance.projects.value);
      widget.onToast('Saved .gnresearch.json for ${widget.project.folderName}');
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final p = AppTheme.palette;
    final pr = widget.project;
    final accent = p.categoryColor(pr.category);
    final tel = WorkspaceTelemetryService.instance.forProject(pr.folderName);

    return Container(
      decoration: BoxDecoration(
        color: p.surface,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: p.border),
      ),
      clipBehavior: Clip.antiAlias,
      child: Column(
        children: [
          // HERO DOSSIER HEADER
          Container(
            padding: const EdgeInsets.fromLTRB(18, 16, 16, 14),
            decoration: BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
                colors: [
                  accent.withValues(alpha: p.isDark ? 0.16 : 0.10),
                  p.surface,
                ],
              ),
              border: Border(bottom: BorderSide(color: p.border)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    CompletionArc(percent: pr.completionPct, color: accent, size: 48, strokeWidth: 4),
                    const SizedBox(width: 13),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            children: [
                              Expanded(
                                child: Text(
                                  pr.displayName,
                                  style: TextStyle(
                                    fontSize: 16.5,
                                    fontWeight: FontWeight.w800,
                                    letterSpacing: -0.3,
                                    color: p.textPrimary,
                                  ),
                                ),
                              ),
                              if (widget.onClose != null)
                                IconButton(
                                  onPressed: widget.onClose,
                                  icon: Icon(AppIcons.close, size: 16, color: p.textMuted),
                                  visualDensity: VisualDensity.compact,
                                ),
                            ],
                          ),
                          const SizedBox(height: 3),
                          Text(
                            '${pr.folderName}/ · ${pr.category} › ${pr.subcategory}',
                            style: TextStyle(
                              fontSize: 11,
                              fontFamily: 'monospace',
                              color: p.textMuted,
                            ),
                            overflow: TextOverflow.ellipsis,
                          ),
                          const SizedBox(height: 8),
                          Wrap(
                            spacing: 6,
                            runSpacing: 5,
                            children: [
                              LabBadge(
                                label: pr.status.toUpperCase(),
                                color: p.statusColor(pr.status),
                              ),
                              if (tel.hasLiveService)
                                LabBadge(
                                  label: 'LIVE :${tel.livePort}',
                                  color: p.emerald,
                                  pulsingDot: true,
                                ),
                              if (tel.gitDirty)
                                LabBadge(
                                  label: '${tel.gitChangedCount} MODIFIED',
                                  color: p.amber,
                                  icon: AppIcons.git,
                                ),
                              LabBadge(
                                label: '${pr.fileCount} FILES · ${pr.totalSubfolders} DIRS',
                                color: p.textSecondary,
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 14),

                // Primary Quick Actions
                Wrap(
                  spacing: 7,
                  runSpacing: 7,
                  children: [
                    _actionPill(
                      icon: AppIcons.chat,
                      label: 'Ask Grounded AI',
                      color: p.sky,
                      filled: true,
                      onTap: () => widget.onAskAi(pr),
                    ),
                    if (pr.launchCmd.isNotEmpty)
                      _actionPill(
                        icon: AppIcons.play,
                        label: 'Launch',
                        color: p.emerald,
                        filled: true,
                        onTap: () async {
                          final ok = await WorkspaceMirrorService.instance.runLaunchCommand(pr);
                          widget.onToast(ok
                              ? 'Running ${pr.launchCmd}'
                              : 'Failed to launch ${pr.launchCmd}');
                        },
                      ),
                    _actionPill(
                      icon: AppIcons.folderOpen,
                      label: 'Folder',
                      color: p.textSecondary,
                      filled: false,
                      onTap: () => WorkspaceMirrorService.instance.openFolder(pr.dirPath),
                    ),
                    _actionPill(
                      icon: AppIcons.terminal,
                      label: 'Terminal',
                      color: p.textSecondary,
                      filled: false,
                      onTap: () => WorkspaceMirrorService.instance.openInTerminal(pr.dirPath),
                    ),
                  ],
                ),
              ],
            ),
          ),

          // 3-TAB BAR
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            decoration: BoxDecoration(
              color: p.surfaceElevated,
              border: Border(bottom: BorderSide(color: p.border)),
            ),
            child: Row(
              children: [
                _tabBtn(0, AppIcons.document, 'Overview'),
                const SizedBox(width: 6),
                _tabBtn(1, AppIcons.code, 'Files (${_files.length})'),
                const SizedBox(width: 6),
                _tabBtn(2, AppIcons.edit, 'Manifest'),
              ],
            ),
          ),

          // TAB BODY
          Expanded(
            child: IndexedStack(
              index: _tab,
              children: [
                _buildOverviewTab(pr, accent, p),
                _buildFilesTab(p),
                _buildManifestTab(p, accent),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildOverviewTab(WorkspaceProject pr, Color accent, LabPalette p) {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _dossierCard('SUMMARY', pr.summary, accent, p),
          if (pr.problem.isNotEmpty) ...[
            const SizedBox(height: 10),
            _dossierCard('PROBLEM', pr.problem, p.rose, p),
          ],
          if (pr.solution.isNotEmpty) ...[
            const SizedBox(height: 10),
            _dossierCard('SOLUTION ARCHITECTURE', pr.solution, p.sky, p),
          ],
          if (pr.impact.isNotEmpty) ...[
            const SizedBox(height: 10),
            _dossierCard('VERIFIED IMPACT', pr.impact, p.emerald, p),
          ],

          // Tech Stack & Tags
          if (pr.effectiveStack.isNotEmpty) ...[
            const SizedBox(height: 14),
            Text(
              'TECH STACK',
              style: TextStyle(
                fontSize: 10,
                fontWeight: FontWeight.w800,
                letterSpacing: 0.9,
                color: p.textMuted,
              ),
            ),
            const SizedBox(height: 7),
            Wrap(
              spacing: 6,
              runSpacing: 6,
              children: pr.effectiveStack
                  .map((s) => Container(
                        padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
                        decoration: BoxDecoration(
                          color: p.surfaceElevated,
                          borderRadius: BorderRadius.circular(7),
                          border: Border.all(color: p.borderStrong.withValues(alpha: 0.7)),
                        ),
                        child: Text(
                          s,
                          style: TextStyle(
                            fontSize: 11,
                            fontWeight: FontWeight.w600,
                            fontFamily: 'monospace',
                            color: p.textPrimary,
                          ),
                        ),
                      ))
                  .toList(),
            ),
          ],

          // INTERACTIVE NEXT STEPS CHECKLIST
          const SizedBox(height: 16),
          Container(
            padding: const EdgeInsets.all(13),
            decoration: BoxDecoration(
              color: p.surfaceElevated,
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: p.border),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      'NEXT STEPS CHECKLIST',
                      style: TextStyle(
                        fontSize: 10,
                        fontWeight: FontWeight.w800,
                        letterSpacing: 0.9,
                        color: p.accentPrimary,
                      ),
                    ),
                    Text(
                      'Writes live to .gnresearch.json',
                      style: TextStyle(fontSize: 10, color: p.textMuted),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                if (pr.nextSteps.isEmpty)
                  Text(
                    'No pending next steps — add one below.',
                    style: TextStyle(fontSize: 12, color: p.textMuted),
                  ),
                ...List.generate(pr.nextSteps.length, (i) {
                  return Padding(
                    padding: const EdgeInsets.only(bottom: 6),
                    child: InkWell(
                      onTap: () => _completeStep(i),
                      borderRadius: BorderRadius.circular(8),
                      child: Padding(
                        padding: const EdgeInsets.symmetric(vertical: 4, horizontal: 4),
                        child: Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Icon(AppIcons.checkOutline, size: 16, color: p.emerald),
                            const SizedBox(width: 8),
                            Expanded(
                              child: Text(
                                pr.nextSteps[i],
                                style: TextStyle(
                                  fontSize: 12.2,
                                  color: p.textPrimary,
                                  height: 1.35,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  );
                }),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: _newStepCtrl,
                        onSubmitted: (_) => _addStep(),
                        style: TextStyle(fontSize: 12, color: p.textPrimary),
                        decoration: InputDecoration(
                          isDense: true,
                          hintText: 'Add milestone or next task...',
                          hintStyle: TextStyle(fontSize: 12, color: p.textMuted),
                          filled: true,
                          fillColor: p.bg,
                          contentPadding:
                              const EdgeInsets.symmetric(horizontal: 10, vertical: 9),
                          border: OutlineInputBorder(
                            borderRadius: BorderRadius.circular(8),
                            borderSide: BorderSide(color: p.border),
                          ),
                          enabledBorder: OutlineInputBorder(
                            borderRadius: BorderRadius.circular(8),
                            borderSide: BorderSide(color: p.border),
                          ),
                        ),
                      ),
                    ),
                    const SizedBox(width: 7),
                    ElevatedButton(
                      onPressed: _addStep,
                      style: ElevatedButton.styleFrom(
                        backgroundColor: p.emerald,
                        foregroundColor: Colors.white,
                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                      ),
                      child: const Text('+ Add', style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w700)),
                    ),
                  ],
                ),
              ],
            ),
          ),

          if (pr.launchCmd.isNotEmpty) ...[
            const SizedBox(height: 14),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
              decoration: BoxDecoration(
                color: p.codeBg,
                borderRadius: BorderRadius.circular(9),
                border: Border.all(color: p.border),
              ),
              child: Row(
                children: [
                  Icon(AppIcons.terminal, size: 14, color: p.emerald),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      pr.launchCmd,
                      style: TextStyle(
                        fontSize: 11.5,
                        fontFamily: 'monospace',
                        color: p.codeText,
                      ),
                    ),
                  ),
                  IconButton(
                    tooltip: 'Copy Launch Command',
                    onPressed: () {
                      Clipboard.setData(ClipboardData(text: pr.launchCmd));
                      widget.onToast('Copied launch command');
                    },
                    icon: Icon(AppIcons.copy, size: 14, color: p.textMuted),
                    visualDensity: VisualDensity.compact,
                  ),
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildFilesTab(LabPalette p) {
    return Column(
      children: [
        Expanded(
          flex: 5,
          child: _files.isEmpty
              ? Center(
                  child: Text('Folder is currently empty.',
                      style: TextStyle(fontSize: 12.5, color: p.textMuted)),
                )
              : ListView.builder(
                  padding: const EdgeInsets.all(8),
                  itemCount: _files.length,
                  itemBuilder: (_, idx) {
                    final e = _files[idx];
                    final selected = _previewEntry?.fullPath == e.fullPath;
                    return InkWell(
                      onTap: () => e.isDirectory
                          ? WorkspaceMirrorService.instance.openFolder(e.fullPath)
                          : _selectFile(e),
                      borderRadius: BorderRadius.circular(7),
                      child: Container(
                        padding: EdgeInsets.fromLTRB(10.0 + (e.depth * 14.0), 6, 10, 6),
                        decoration: BoxDecoration(
                          color: selected
                              ? p.accentPrimary.withValues(alpha: 0.14)
                              : Colors.transparent,
                          borderRadius: BorderRadius.circular(7),
                        ),
                        child: Row(
                          children: [
                            Icon(
                              e.isDirectory ? AppIcons.folderOpen : AppIcons.document,
                              size: 14,
                              color: e.isDirectory ? p.amber : p.sky,
                            ),
                            const SizedBox(width: 8),
                            Expanded(
                              child: Text(
                                e.name,
                                style: TextStyle(
                                  fontSize: 12,
                                  fontFamily: 'monospace',
                                  fontWeight: selected ? FontWeight.w700 : FontWeight.w500,
                                  color: selected ? p.textPrimary : p.textSecondary,
                                ),
                                overflow: TextOverflow.ellipsis,
                              ),
                            ),
                            if (!e.isDirectory)
                              Text(
                                WorkspaceTelemetryService.formatBytes(e.sizeBytes),
                                style: TextStyle(
                                  fontSize: 10,
                                  fontFamily: 'monospace',
                                  color: p.textMuted,
                                ),
                              ),
                          ],
                        ),
                      ),
                    );
                  },
                ),
        ),
        Divider(color: p.border, height: 1),
        // LIVE IN-APP FILE PREVIEW
        Expanded(
          flex: 6,
          child: Container(
            width: double.infinity,
            color: p.codeBg,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
                  decoration: BoxDecoration(
                    color: p.surfaceElevated,
                    border: Border(bottom: BorderSide(color: p.border)),
                  ),
                  child: Row(
                    children: [
                      Icon(AppIcons.code, size: 13.5, color: p.sky),
                      const SizedBox(width: 7),
                      Expanded(
                        child: Text(
                          _previewEntry?.relativePath ?? 'Select a file above to preview',
                          style: TextStyle(
                            fontSize: 11.5,
                            fontFamily: 'monospace',
                            fontWeight: FontWeight.w700,
                            color: p.textPrimary,
                          ),
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                      if (_previewEntry != null) ...[
                        TextButton.icon(
                          onPressed: () {
                            Clipboard.setData(ClipboardData(text: _previewEntry!.fullPath));
                            widget.onToast('Copied path');
                          },
                          icon: Icon(AppIcons.copy, size: 12, color: p.textSecondary),
                          label: Text('Path', style: TextStyle(fontSize: 11, color: p.textSecondary)),
                          style: TextButton.styleFrom(
                            padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                            minimumSize: Size.zero,
                          ),
                        ),
                        TextButton.icon(
                          onPressed: () =>
                              WorkspaceMirrorService.instance.openFile(_previewEntry!.fullPath),
                          icon: Icon(AppIcons.external, size: 12, color: p.sky),
                          label: Text('Open', style: TextStyle(fontSize: 11, color: p.sky)),
                          style: TextButton.styleFrom(
                            padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                            minimumSize: Size.zero,
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
                Expanded(
                  child: SingleChildScrollView(
                    padding: const EdgeInsets.all(12),
                    child: SelectableText(
                      _previewContent.isEmpty
                          ? 'Click any README, script, JSON manifest, or source file above for instant preview.'
                          : _previewContent,
                      style: TextStyle(
                        fontSize: 11.5,
                        fontFamily: 'monospace',
                        height: 1.5,
                        color: p.codeText,
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildManifestTab(LabPalette p, Color accent) {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _fieldLabel('Display Name', p),
          _textInput(_nameCtrl, 'Project Name', p),
          const SizedBox(height: 12),

          Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    _fieldLabel('Category', p),
                    DropdownButtonFormField<String>(
                      initialValue: _editCategory,
                      dropdownColor: p.surfaceElevated,
                      style: TextStyle(fontSize: 12, color: p.textPrimary),
                      decoration: _inputDeco('', p),
                      items: _categories
                          .map((c) => DropdownMenuItem(value: c, child: Text(c)))
                          .toList(),
                      onChanged: (v) {
                        if (v != null) setState(() => _editCategory = v);
                      },
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    _fieldLabel('Subcategory', p),
                    _textInput(_subcatCtrl, 'e.g. Multi-Agent Kernel', p),
                  ],
                ),
              ),
            ],
          ),

          const SizedBox(height: 12),
          _fieldLabel('Status', p),
          Wrap(
            spacing: 6,
            runSpacing: 6,
            children: _statuses.map((st) {
              final active = _editStatus == st;
              final col = p.statusColor(st);
              return InkWell(
                onTap: () => setState(() => _editStatus = st),
                borderRadius: BorderRadius.circular(8),
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                  decoration: BoxDecoration(
                    color: active ? col.withValues(alpha: 0.20) : p.bg,
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: active ? col : p.border),
                  ),
                  child: Text(
                    st.toUpperCase(),
                    style: TextStyle(
                      fontSize: 10.5,
                      fontWeight: FontWeight.w800,
                      color: active ? col : p.textSecondary,
                    ),
                  ),
                ),
              );
            }).toList(),
          ),

          const SizedBox(height: 14),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              _fieldLabel('Completion Progress', p),
              Text(
                '$_editPct%',
                style: TextStyle(
                  fontSize: 12.5,
                  fontFamily: 'monospace',
                  fontWeight: FontWeight.w800,
                  color: accent,
                ),
              ),
            ],
          ),
          Slider(
            value: _editPct.toDouble(),
            min: 0,
            max: 100,
            divisions: 20,
            activeColor: accent,
            onChanged: (v) => setState(() => _editPct = v.round()),
          ),

          const SizedBox(height: 8),
          _fieldLabel('Summary (1–2 crisp sentences for BM25 index)', p),
          _textInput(_summaryCtrl, 'What this project is...', p, maxLines: 3),

          const SizedBox(height: 12),
          _fieldLabel('Launch Command (optional)', p),
          _textInput(_launchCtrl, './run.sh', p),

          const SizedBox(height: 12),
          _fieldLabel('Tags (comma-separated)', p),
          _textInput(_tagsCtrl, 'flutter, linux, ai-agents', p),

          const SizedBox(height: 18),
          SizedBox(
            width: double.infinity,
            child: ElevatedButton.icon(
              onPressed: _saving ? null : _saveManifest,
              icon: Icon(AppIcons.check, size: 16),
              label: Text(_saving ? 'Saving...' : 'Save .gnresearch.json & Re-Index'),
              style: ElevatedButton.styleFrom(
                backgroundColor: p.emerald,
                foregroundColor: Colors.white,
                padding: const EdgeInsets.symmetric(vertical: 12),
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _dossierCard(String label, String text, Color accent, LabPalette p) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(13),
      decoration: BoxDecoration(
        color: p.surfaceElevated,
        borderRadius: BorderRadius.circular(11),
        border: Border(
          left: BorderSide(color: accent, width: 3),
          top: BorderSide(color: p.border),
          right: BorderSide(color: p.border),
          bottom: BorderSide(color: p.border),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            label,
            style: TextStyle(
              fontSize: 9.5,
              fontWeight: FontWeight.w800,
              letterSpacing: 1.0,
              color: accent,
            ),
          ),
          const SizedBox(height: 5),
          SelectableText(
            text,
            style: TextStyle(fontSize: 12.5, color: p.textPrimary, height: 1.5),
          ),
        ],
      ),
    );
  }

  Widget _tabBtn(int idx, IconData icon, String label) {
    final p = AppTheme.palette;
    final active = _tab == idx;
    return InkWell(
      onTap: () => setState(() => _tab = idx),
      borderRadius: BorderRadius.circular(8),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 6),
        decoration: BoxDecoration(
          color: active ? p.accentPrimary.withValues(alpha: 0.16) : Colors.transparent,
          borderRadius: BorderRadius.circular(8),
          border: Border.all(
            color: active ? p.accentPrimary.withValues(alpha: 0.45) : Colors.transparent,
          ),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, size: 13.5, color: active ? p.accentPrimary : p.textMuted),
            const SizedBox(width: 6),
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

  Widget _actionPill({
    required IconData icon,
    required String label,
    required Color color,
    required bool filled,
    required VoidCallback onTap,
  }) {
    final p = AppTheme.palette;
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(9),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 7),
        decoration: BoxDecoration(
          color: filled ? color : p.surfaceElevated,
          borderRadius: BorderRadius.circular(9),
          border: Border.all(color: filled ? color : p.borderStrong),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, size: 14, color: filled ? Colors.white : color),
            const SizedBox(width: 6),
            Text(
              label,
              style: TextStyle(
                fontSize: 11.5,
                fontWeight: FontWeight.w700,
                color: filled ? Colors.white : p.textPrimary,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _fieldLabel(String s, LabPalette p) => Padding(
        padding: const EdgeInsets.only(bottom: 5),
        child: Text(
          s,
          style: TextStyle(
            fontSize: 10.5,
            fontWeight: FontWeight.w700,
            color: p.textSecondary,
          ),
        ),
      );

  InputDecoration _inputDeco(String hint, LabPalette p) => InputDecoration(
        isDense: true,
        hintText: hint,
        hintStyle: TextStyle(fontSize: 12, color: p.textMuted),
        filled: true,
        fillColor: p.bg,
        contentPadding: const EdgeInsets.symmetric(horizontal: 10, vertical: 10),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(8),
          borderSide: BorderSide(color: p.border),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(8),
          borderSide: BorderSide(color: p.border),
        ),
      );

  Widget _textInput(TextEditingController c, String hint, LabPalette p, {int maxLines = 1}) {
    return TextField(
      controller: c,
      maxLines: maxLines,
      style: TextStyle(fontSize: 12.2, color: p.textPrimary),
      decoration: _inputDeco(hint, p),
    );
  }
}
