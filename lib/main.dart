import 'dart:async';
import 'dart:io';
import 'package:desktop_drop/desktop_drop.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:path/path.dart' as p;
import 'core/app_icons.dart';
import 'core/theme.dart';
import 'models/workspace_project.dart';
import 'services/workspace_mirror_service.dart';
import 'services/workspace_telemetry_service.dart';
import 'views/constellation_room.dart';
import 'views/qlinker_room.dart';
import 'views/workspace_mirror_room.dart';
import 'widgets/command_rail.dart';
import 'widgets/project_dossier_pane.dart';
import 'widgets/spotlight_overlay.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await WorkspaceMirrorService.instance.initialize();
  WorkspaceTelemetryService.instance.start();
  runApp(const GnResearchApp());
}

class GnResearchApp extends StatelessWidget {
  const GnResearchApp({super.key});

  @override
  Widget build(BuildContext context) {
    return ValueListenableBuilder<bool>(
      valueListenable: AppTheme.isDarkMode,
      builder: (context, isDark, _) {
        return MaterialApp(
          title: 'gnresearch',
          debugShowCheckedModeBanner: false,
          theme: AppTheme.buildTheme(isDark),
          home: const MainShellScreen(),
        );
      },
    );
  }
}

class MainShellScreen extends StatefulWidget {
  const MainShellScreen({super.key});

  @override
  State<MainShellScreen> createState() => _MainShellScreenState();
}

class _MainShellScreenState extends State<MainShellScreen> {
  ActiveRoom _currentRoom = ActiveRoom.workspace;
  bool _railExpanded = true;
  bool _spotlightOpen = false;
  bool _windowDropHover = false;

  // Cross-room navigation handoff state
  String? _workspaceTargetFolder;
  String? _workspaceCategoryFilter;
  String? _expandedProjectFolder;

  // Floating Toast state
  String? _toastMsg;
  Timer? _toastTimer;

  @override
  void initState() {
    super.initState();
    WorkspaceMirrorService.instance.projects.addListener(_onStateChanged);
    WorkspaceTelemetryService.instance.telemetryByFolder.addListener(_onStateChanged);
  }

  @override
  void dispose() {
    _toastTimer?.cancel();
    WorkspaceMirrorService.instance.projects.removeListener(_onStateChanged);
    WorkspaceTelemetryService.instance.telemetryByFolder.removeListener(_onStateChanged);
    super.dispose();
  }

  void _onStateChanged() {
    if (mounted) setState(() {});
  }

  void _showToast(String msg) {
    _toastTimer?.cancel();
    setState(() => _toastMsg = msg);
    _toastTimer = Timer(const Duration(milliseconds: 2800), () {
      if (mounted) setState(() => _toastMsg = null);
    });
  }

  void _openProjectInWorkspace(String folderName) {
    setState(() {
      _workspaceTargetFolder = folderName;
      _workspaceCategoryFilter = 'All';
      _currentRoom = ActiveRoom.workspace;
    });
  }

  void _openExpandedProject(WorkspaceProject project) {
    setState(() {
      _workspaceTargetFolder = project.folderName;
      _expandedProjectFolder = project.folderName;
    });
  }

  Future<void> _handleWholeWindowDrop(List<String> paths) async {
    if (paths.isEmpty) return;
    final root = WorkspaceMirrorService.instance.workspaceRoot;

    // If user dropped a folder inside gnresearch, scaffold/refresh its .gnresearch.json directly
    for (final raw in paths) {
      if (Directory(raw).existsSync() && p.isWithin(root, raw)) {
        final folderName = p.basename(raw);
        final match = WorkspaceMirrorService.instance.projects.value
            .where((x) => x.folderName == folderName)
            .toList();
        if (match.isNotEmpty) {
          await WorkspaceMirrorService.instance.updateProjectManifest(match.first);
          _openProjectInWorkspace(folderName);
          _showToast('Scaffolded/refreshed .gnresearch.json for $folderName');
          return;
        }
      }
    }

    // If user dropped files, ask which project folder to drop them into
    final filesOnly = paths.where((x) => File(x).existsSync()).toList();
    if (filesOnly.isEmpty) return;

    final projects = WorkspaceMirrorService.instance.projects.value;
    if (projects.isEmpty || !mounted) return;
    final pal = AppTheme.palette;
    WorkspaceProject target = projects.first;

    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setS) => AlertDialog(
          backgroundColor: pal.surface,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(15),
            side: BorderSide(color: pal.borderStrong),
          ),
          title: Text('Drop ${filesOnly.length} File(s) Into Project',
              style: TextStyle(color: pal.textPrimary, fontWeight: FontWeight.w800, fontSize: 16)),
          content: SizedBox(
            width: 400,
            child: DropdownButtonFormField<String>(
              initialValue: target.folderName,
              dropdownColor: pal.surfaceElevated,
              style: TextStyle(color: pal.textPrimary, fontSize: 12.5),
              decoration: InputDecoration(
                labelText: 'Destination gnresearch folder',
                labelStyle: TextStyle(color: pal.textSecondary, fontSize: 12),
                filled: true,
                fillColor: pal.bg,
                border: OutlineInputBorder(borderRadius: BorderRadius.circular(9)),
              ),
              items: projects
                  .map((pr) => DropdownMenuItem(
                        value: pr.folderName,
                        child: Text('${pr.displayName} (${pr.folderName}/)'),
                      ))
                  .toList(),
              onChanged: (v) {
                if (v == null) return;
                setS(() => target = projects.firstWhere((e) => e.folderName == v));
              },
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(ctx, false),
              child: Text('Cancel', style: TextStyle(color: pal.textSecondary)),
            ),
            ElevatedButton(
              onPressed: () => Navigator.pop(ctx, true),
              style: ElevatedButton.styleFrom(backgroundColor: pal.emerald, foregroundColor: Colors.white),
              child: const Text('Drop Files'),
            ),
          ],
        ),
      ),
    );

    if (ok == true) {
      final n = await WorkspaceMirrorService.instance.dropFilesIntoProject(target, filesOnly);
      _openProjectInWorkspace(target.folderName);
      _showToast('Added $n file(s) to ${target.folderName}/');
    }
  }

  @override
  Widget build(BuildContext context) {
    final pal = AppTheme.palette;
    final projects = WorkspaceMirrorService.instance.projects.value;
    final manifestCount = projects.where((x) => x.hasManifest).length;

    return CallbackShortcuts(
      bindings: {
        const SingleActivator(LogicalKeyboardKey.keyK, control: true): () {
          setState(() => _spotlightOpen = !_spotlightOpen);
        },
        const SingleActivator(LogicalKeyboardKey.digit1, control: true): () {
          setState(() {
            _spotlightOpen = false;
            _currentRoom = ActiveRoom.workspace;
          });
        },
        const SingleActivator(LogicalKeyboardKey.digit2, control: true): () {
          setState(() {
            _spotlightOpen = false;
            _currentRoom = ActiveRoom.constellation;
          });
        },
        const SingleActivator(LogicalKeyboardKey.digit3, control: true): () {
          setState(() {
            _spotlightOpen = false;
            _currentRoom = ActiveRoom.qlinker;
          });
        },
        const SingleActivator(LogicalKeyboardKey.keyR, control: true): () async {
          final list = await WorkspaceMirrorService.instance.rescan();
          await WorkspaceTelemetryService.instance.refresh();
          _showToast('Rescanned ${list.length} folders & live telemetry');
        },
        const SingleActivator(LogicalKeyboardKey.escape): () {
          if (_spotlightOpen) {
            setState(() => _spotlightOpen = false);
          } else if (_expandedProjectFolder != null) {
            setState(() => _expandedProjectFolder = null);
          }
        },
      },
      child: Focus(
        autofocus: true,
        child: DropTarget(
          onDragEntered: (_) => setState(() => _windowDropHover = true),
          onDragExited: (_) => setState(() => _windowDropHover = false),
          onDragDone: (d) {
            setState(() => _windowDropHover = false);
            _handleWholeWindowDrop(d.files.map((e) => e.path).toList());
          },
          child: Scaffold(
            backgroundColor: pal.bg,
            body: Stack(
              children: [
                if (pal.isDark)
                  Positioned.fill(
                    child: IgnorePointer(
                      child: DecoratedBox(
                        decoration: BoxDecoration(
                          gradient: RadialGradient(
                            center: const Alignment(-0.7, -0.9),
                            radius: 1.35,
                            colors: [
                              pal.sky.withValues(alpha: 0.06),
                              pal.violet.withValues(alpha: 0.03),
                              Colors.transparent,
                            ],
                          ),
                        ),
                      ),
                    ),
                  ),

                // Main Rail + Active Room Canvas
                Row(
                  children: [
                    CommandRail(
                      currentRoom: _currentRoom,
                      expanded: _railExpanded,
                      projectCount: projects.length,
                      manifestCount: manifestCount,
                      isWatching: WorkspaceMirrorService.instance.isWatching.value,
                      onSelectRoom: (r) => setState(() => _currentRoom = r),
                      onToggleExpanded: () => setState(() => _railExpanded = !_railExpanded),
                      onOpenSpotlight: () => setState(() => _spotlightOpen = true),
                      onToggleTheme: AppTheme.toggleTheme,
                      onOpenRootFolder: () => WorkspaceMirrorService.instance
                          .openFolder(WorkspaceMirrorService.instance.workspaceRoot),
                    ),
                    Expanded(
                      child: AnimatedSwitcher(
                        duration: const Duration(milliseconds: 170),
                        switchInCurve: Curves.easeOutCubic,
                        child: KeyedSubtree(
                          key: ValueKey(_currentRoom),
                          child: _buildCurrentRoomView(),
                        ),
                      ),
                    ),
                  ],
                ),

                // Whole-Window Dropzone Glow Overlay
                if (_windowDropHover)
                  Positioned.fill(
                    child: IgnorePointer(
                      child: Container(
                        margin: const EdgeInsets.all(14),
                        decoration: BoxDecoration(
                          color: pal.emerald.withValues(alpha: 0.12),
                          borderRadius: BorderRadius.circular(18),
                          border: Border.all(color: pal.emerald, width: 2.2),
                        ),
                        child: Center(
                          child: Container(
                            padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 14),
                            decoration: BoxDecoration(
                              color: pal.surface,
                              borderRadius: BorderRadius.circular(14),
                              border: Border.all(color: pal.emerald),
                            ),
                            child: Row(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                Icon(AppIcons.drop, size: 22, color: pal.emerald),
                                const SizedBox(width: 10),
                                Text(
                                  'Drop folder to scaffold manifest, or files to file directly',
                                  style: TextStyle(
                                    fontSize: 13.5,
                                    fontWeight: FontWeight.w700,
                                    color: pal.textPrimary,
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ),
                      ),
                    ),
                  ),

                // Floating Expanded Project Studio Overlay (double-click or Expand icon)
                if (_expandedProjectFolder != null)
                  Builder(
                    builder: (_) {
                      WorkspaceProject? target;
                      for (final pr in projects) {
                        if (pr.folderName == _expandedProjectFolder) {
                          target = pr;
                          break;
                        }
                      }
                      if (target == null) return const SizedBox.shrink();
                      return ProjectExpandedOverlay(
                        project: target,
                        onClose: () => setState(() => _expandedProjectFolder = null),
                        onToast: _showToast,
                      );
                    },
                  ),

                // Floating Ctrl+K Spotlight Overlay
                if (_spotlightOpen)
                  SpotlightOverlay(
                    onClose: () => setState(() => _spotlightOpen = false),
                    onSelectProject: (pr) => _openProjectInWorkspace(pr.folderName),
                    onJumpRoom: (r) => setState(() => _currentRoom = r),
                  ),

                // Crisp Floating Toast Pill
                if (_toastMsg != null)
                  Positioned(
                    right: 22,
                    bottom: 20,
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 15, vertical: 10),
                      decoration: BoxDecoration(
                        color: pal.surfaceElevated,
                        borderRadius: BorderRadius.circular(11),
                        border: Border.all(color: pal.accentPrimary.withValues(alpha: 0.65)),
                        boxShadow: [
                          BoxShadow(
                            color: Colors.black.withValues(alpha: 0.45),
                            blurRadius: 20,
                            offset: const Offset(0, 8),
                          ),
                        ],
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(AppIcons.check, size: 15, color: pal.emerald),
                          const SizedBox(width: 8),
                          Text(
                            _toastMsg!,
                            style: TextStyle(
                              fontSize: 12.2,
                              fontWeight: FontWeight.w700,
                              color: pal.textPrimary,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildCurrentRoomView() {
    switch (_currentRoom) {
      case ActiveRoom.workspace:
        return WorkspaceMirrorRoom(
          initialSelectedFolder: _workspaceTargetFolder,
          initialCategoryFilter: _workspaceCategoryFilter,
          onExpandProject: _openExpandedProject,
          onOpenQLinker: () => setState(() => _currentRoom = ActiveRoom.qlinker),
          onToast: _showToast,
        );
      case ActiveRoom.constellation:
        return ConstellationRoom(
          onInspectProject: _openExpandedProject,
        );
      case ActiveRoom.qlinker:
        return QLinkerRoom(
          onInspectProject: _openExpandedProject,
          onToast: _showToast,
        );
    }
  }
}
