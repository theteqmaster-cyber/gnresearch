import 'dart:ui';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../core/app_icons.dart';
import '../core/theme.dart';
import '../models/workspace_project.dart';
import '../services/workspace_mirror_service.dart';
import 'hamburger_drawer.dart';
import 'lab_brand_mark.dart';

/// Floating Blurred Ctrl+K QLinker Spotlight Overlay summonable from anywhere inside gnresearch.
class SpotlightOverlay extends StatefulWidget {
  final VoidCallback onClose;
  final ValueChanged<WorkspaceProject> onSelectProject;
  final ValueChanged<WorkspaceProject> onAskAi;
  final ValueChanged<ActiveRoom> onJumpRoom;

  const SpotlightOverlay({
    super.key,
    required this.onClose,
    required this.onSelectProject,
    required this.onAskAi,
    required this.onJumpRoom,
  });

  @override
  State<SpotlightOverlay> createState() => _SpotlightOverlayState();
}

class _SpotlightOverlayState extends State<SpotlightOverlay> {
  final _ctrl = TextEditingController();
  final _focus = FocusNode();
  int _idx = 0;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _focus.requestFocus());
  }

  @override
  void dispose() {
    _ctrl.dispose();
    _focus.dispose();
    super.dispose();
  }

  List<_SpotItem> _results() {
    final q = _ctrl.text.trim().toLowerCase();
    final items = <_SpotItem>[];

    // Quick Room Commands when query starts with '>' or empty
    final rooms = [
      ('Mission Control', 'Bento workspace overview (Ctrl+1)', ActiveRoom.mission, AppIcons.dashboard),
      ('Workspace Mirror', 'Bento, Table & Kanban mirror (Ctrl+2)', ActiveRoom.mirror, AppIcons.mirror),
      ('Constellation Map', 'Interactive 2D project graph (Ctrl+3)', ActiveRoom.constellation, AppIcons.constellation),
      ('QLinker Workbench', 'Full dual-pane offline command engine (Ctrl+4)', ActiveRoom.qlinker, AppIcons.qlinker),
      ('Grounded AI Studio', 'Rich Markdown RAG architect (Ctrl+5)', ActiveRoom.chat, AppIcons.chat),
    ];

    if (q.startsWith('>')) {
      final sub = q.substring(1).trim();
      for (final r in rooms) {
        if (sub.isEmpty || r.$1.toLowerCase().contains(sub)) {
          items.add(_SpotItem.room(r.$1, r.$2, r.$3, r.$4));
        }
      }
      return items;
    }

    final projects = WorkspaceMirrorService.instance.projects.value;
    final scored = <(WorkspaceProject, int)>[];
    for (final pr in projects) {
      if (q.isEmpty) {
        scored.add((pr, 1));
      } else if (pr.searchableHaystack.contains(q)) {
        final boost = (pr.displayName.toLowerCase().contains(q) ||
                pr.folderName.toLowerCase().contains(q))
            ? 5
            : 1;
        scored.add((pr, boost));
      }
    }
    scored.sort((a, b) => b.$2.compareTo(a.$2));
    for (final s in scored.take(8)) {
      items.add(_SpotItem.project(s.$1));
    }

    if (q.isNotEmpty) {
      for (final r in rooms) {
        if (r.$1.toLowerCase().contains(q)) {
          items.add(_SpotItem.room(r.$1, r.$2, r.$3, r.$4));
        }
      }
    }
    return items;
  }

  void _activate(_SpotItem item) {
    widget.onClose();
    if (item.room != null) {
      widget.onJumpRoom(item.room!);
    } else if (item.project != null) {
      widget.onSelectProject(item.project!);
    }
  }

  @override
  Widget build(BuildContext context) {
    final p = AppTheme.palette;
    final items = _results();
    final safeIdx = items.isEmpty ? 0 : _idx.clamp(0, items.length - 1);

    return Positioned.fill(
      child: GestureDetector(
        onTap: widget.onClose,
        child: BackdropFilter(
          filter: ImageFilter.blur(sigmaX: 10, sigmaY: 10),
          child: Container(
            color: Colors.black.withValues(alpha: p.isDark ? 0.58 : 0.30),
            alignment: const Alignment(0, -0.35),
            padding: const EdgeInsets.all(24),
            child: GestureDetector(
              onTap: () {},
              child: CallbackShortcuts(
                bindings: {
                  const SingleActivator(LogicalKeyboardKey.escape): widget.onClose,
                  const SingleActivator(LogicalKeyboardKey.arrowDown): () {
                    if (items.isNotEmpty) setState(() => _idx = (_idx + 1) % items.length);
                  },
                  const SingleActivator(LogicalKeyboardKey.arrowUp): () {
                    if (items.isNotEmpty) {
                      setState(() => _idx = (_idx - 1 + items.length) % items.length);
                    }
                  },
                },
                child: Container(
                  width: 680,
                  constraints: const BoxConstraints(maxHeight: 520),
                  decoration: BoxDecoration(
                    color: p.surface,
                    borderRadius: BorderRadius.circular(18),
                    border: Border.all(color: p.accentPrimary.withValues(alpha: 0.55), width: 1.3),
                    boxShadow: [
                      BoxShadow(
                        color: Colors.black.withValues(alpha: 0.45),
                        blurRadius: 42,
                        offset: const Offset(0, 18),
                      ),
                    ],
                  ),
                  clipBehavior: Clip.antiAlias,
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      // Input Row
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
                        decoration: BoxDecoration(
                          color: p.surfaceElevated,
                          border: Border(bottom: BorderSide(color: p.border)),
                        ),
                        child: Row(
                          children: [
                            Icon(AppIcons.qlinker, size: 19, color: p.amber),
                            const SizedBox(width: 10),
                            Expanded(
                              child: TextField(
                                controller: _ctrl,
                                focusNode: _focus,
                                onChanged: (_) => setState(() => _idx = 0),
                                onSubmitted: (_) {
                                  if (items.isNotEmpty) _activate(items[safeIdx]);
                                },
                                style: TextStyle(fontSize: 15, color: p.textPrimary),
                                decoration: InputDecoration(
                                  border: InputBorder.none,
                                  hintText:
                                      'Jump to any project, stack, or type > for rooms...',
                                  hintStyle: TextStyle(fontSize: 14, color: p.textMuted),
                                ),
                              ),
                            ),
                            Container(
                              padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
                              decoration: BoxDecoration(
                                color: p.bg,
                                borderRadius: BorderRadius.circular(6),
                                border: Border.all(color: p.border),
                              ),
                              child: Text(
                                'ESC',
                                style: TextStyle(
                                  fontSize: 10,
                                  fontFamily: 'monospace',
                                  fontWeight: FontWeight.w700,
                                  color: p.textMuted,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),

                      // Results
                      Flexible(
                        child: items.isEmpty
                            ? Padding(
                                padding: const EdgeInsets.all(28),
                                child: Text('No matches for "${_ctrl.text}"',
                                    style: TextStyle(color: p.textMuted)),
                              )
                            : ListView.builder(
                                shrinkWrap: true,
                                padding: const EdgeInsets.all(8),
                                itemCount: items.length,
                                itemBuilder: (_, i) {
                                  final it = items[i];
                                  final sel = i == safeIdx;
                                  final col = it.project != null
                                      ? p.categoryColor(it.project!.category)
                                      : p.accentPrimary;
                                  return InkWell(
                                    onTap: () => _activate(it),
                                    onHover: (h) {
                                      if (h) setState(() => _idx = i);
                                    },
                                    borderRadius: BorderRadius.circular(10),
                                    child: Container(
                                      padding: const EdgeInsets.symmetric(
                                          horizontal: 12, vertical: 9),
                                      decoration: BoxDecoration(
                                        color: sel
                                            ? col.withValues(alpha: p.isDark ? 0.16 : 0.10)
                                            : Colors.transparent,
                                        borderRadius: BorderRadius.circular(10),
                                        border: Border.all(
                                          color: sel
                                              ? col.withValues(alpha: 0.5)
                                              : Colors.transparent,
                                        ),
                                      ),
                                      child: Row(
                                        children: [
                                          Icon(
                                            it.icon ?? AppIcons.folderOpen,
                                            size: 16,
                                            color: col,
                                          ),
                                          const SizedBox(width: 11),
                                          Expanded(
                                            child: Column(
                                              crossAxisAlignment: CrossAxisAlignment.start,
                                              children: [
                                                Text(
                                                  it.title,
                                                  style: TextStyle(
                                                    fontSize: 13,
                                                    fontWeight: FontWeight.w700,
                                                    color: p.textPrimary,
                                                  ),
                                                  overflow: TextOverflow.ellipsis,
                                                ),
                                                Text(
                                                  it.subtitle,
                                                  style: TextStyle(
                                                    fontSize: 11,
                                                    color: p.textMuted,
                                                  ),
                                                  overflow: TextOverflow.ellipsis,
                                                ),
                                              ],
                                            ),
                                          ),
                                          if (it.project != null) ...[
                                            LabBadge(
                                                label: '${it.project!.completionPct}%',
                                                color: col),
                                            if (sel) ...[
                                              const SizedBox(width: 6),
                                              IconButton(
                                                tooltip: 'Open Terminal',
                                                onPressed: () {
                                                  widget.onClose();
                                                  WorkspaceMirrorService.instance
                                                      .openInTerminal(it.project!.dirPath);
                                                },
                                                icon: Icon(AppIcons.terminal,
                                                    size: 14, color: p.textSecondary),
                                                visualDensity: VisualDensity.compact,
                                              ),
                                              IconButton(
                                                tooltip: 'Ask AI',
                                                onPressed: () {
                                                  widget.onClose();
                                                  widget.onAskAi(it.project!);
                                                },
                                                icon: Icon(AppIcons.chat,
                                                    size: 14, color: p.sky),
                                                visualDensity: VisualDensity.compact,
                                              ),
                                            ],
                                          ],
                                        ],
                                      ),
                                    ),
                                  );
                                },
                              ),
                      ),

                      // Footer hints
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                        decoration: BoxDecoration(
                          color: p.surfaceElevated,
                          border: Border(top: BorderSide(color: p.border)),
                        ),
                        child: Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(
                              '↑↓ Navigate · ↵ Open Dossier · Type > to jump rooms',
                              style: TextStyle(fontSize: 10.5, color: p.textMuted),
                            ),
                            Text(
                              '0 ms Offline Spotlight',
                              style: TextStyle(
                                fontSize: 10.5,
                                fontFamily: 'monospace',
                                fontWeight: FontWeight.w700,
                                color: p.amber,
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
          ),
        ),
      ),
    );
  }
}

class _SpotItem {
  final String title;
  final String subtitle;
  final WorkspaceProject? project;
  final ActiveRoom? room;
  final IconData? icon;

  const _SpotItem._({
    required this.title,
    required this.subtitle,
    this.project,
    this.room,
    this.icon,
  });

  factory _SpotItem.project(WorkspaceProject pr) => _SpotItem._(
        title: pr.displayName,
        subtitle: '${pr.folderName}/ · ${pr.category} · ${pr.summary}',
        project: pr,
        icon: AppIcons.mirror,
      );

  factory _SpotItem.room(String title, String sub, ActiveRoom r, IconData ic) => _SpotItem._(
        title: title,
        subtitle: sub,
        room: r,
        icon: ic,
      );
}
