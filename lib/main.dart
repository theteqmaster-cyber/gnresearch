import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'core/app_icons.dart';
import 'core/theme.dart';
import 'models/task_model.dart';
import 'models/workspace_project.dart';
import 'services/config_service.dart';
import 'services/database_service.dart';
import 'services/rag_index_service.dart';
import 'services/workspace_mirror_service.dart';
import 'widgets/hamburger_drawer.dart';
import 'widgets/icon_first_button.dart';
import 'views/workspace_mirror_room.dart';
import 'views/qlinker_room.dart';
import 'views/grounded_chat_room.dart';
import 'views/home_launch_room.dart';
import 'views/focus_room.dart';
import 'views/library_room.dart';
import 'views/gallery_room.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await DatabaseService.instance.initialize();
  await ConfigService.instance.initialize();
  await WorkspaceMirrorService.instance.initialize();
  RagIndexService.instance
      .rebuildFromProjects(WorkspaceMirrorService.instance.projects.value);
  runApp(const GnResearchApp());
}

class GnResearchApp extends StatelessWidget {
  const GnResearchApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'gnresearch',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.themeData,
      home: const MainShellScreen(),
    );
  }
}

class MainShellScreen extends StatefulWidget {
  const MainShellScreen({super.key});

  @override
  State<MainShellScreen> createState() => _MainShellScreenState();
}

class _MainShellScreenState extends State<MainShellScreen> {
  ActiveRoom _currentRoom = ActiveRoom.mirror;
  DualWorkspaceMode _focusMode = DualWorkspaceMode.split;
  bool _isDrawerOpen = false;

  // Cross-room navigation handoff state
  String? _mirrorTargetFolder;
  String? _chatPinFolder;

  // Legacy focus task state
  TaskModel? _activeTask;
  int _totalTaskCount = 0;

  @override
  void initState() {
    super.initState();
    _loadLegacyState();
    WorkspaceMirrorService.instance.projects.addListener(_onWorkspaceUpdate);
    RagIndexService.instance.chunkCount.addListener(_onWorkspaceUpdate);
  }

  @override
  void dispose() {
    WorkspaceMirrorService.instance.projects.removeListener(_onWorkspaceUpdate);
    RagIndexService.instance.chunkCount.removeListener(_onWorkspaceUpdate);
    super.dispose();
  }

  void _onWorkspaceUpdate() {
    if (mounted) setState(() {});
  }

  void _loadLegacyState() {
    final recent = DatabaseService.instance.getRecentlyWorkedTasks(limit: 1);
    final count = DatabaseService.instance.getTotalTaskCount();
    setState(() {
      _totalTaskCount = count;
      if (recent.isNotEmpty) _activeTask = recent.first;
    });
  }

  void _openProjectInMirror(String folderName) {
    setState(() {
      _mirrorTargetFolder = folderName;
      _currentRoom = ActiveRoom.mirror;
    });
  }

  void _askAiAboutProject(WorkspaceProject project) {
    setState(() {
      _chatPinFolder = project.folderName;
      _currentRoom = ActiveRoom.chat;
    });
  }

  @override
  Widget build(BuildContext context) {
    final projectCount = WorkspaceMirrorService.instance.projects.value.length;
    final chunkCount = RagIndexService.instance.chunkCount.value;

    return CallbackShortcuts(
      bindings: {
        const SingleActivator(LogicalKeyboardKey.keyM, control: true): () {
          setState(() => _currentRoom = ActiveRoom.mirror);
        },
        const SingleActivator(LogicalKeyboardKey.keyK, control: true): () {
          setState(() => _currentRoom = ActiveRoom.qlinker);
        },
        const SingleActivator(LogicalKeyboardKey.keyI, control: true): () {
          setState(() => _currentRoom = ActiveRoom.chat);
        },
        const SingleActivator(LogicalKeyboardKey.keyF, control: true): () {
          setState(() => _currentRoom = ActiveRoom.focus);
        },
      },
      child: Focus(
        autofocus: true,
        child: Scaffold(
          backgroundColor: AppTheme.ceramicBackground,
          body: SafeArea(
            child: Stack(
              children: [
                Column(
                  children: [
                    _buildTopAppBar(projectCount),
                    Expanded(child: _buildCurrentRoomView()),
                  ],
                ),
                if (_isDrawerOpen)
                  Positioned.fill(
                    child: GestureDetector(
                      onTap: () => setState(() => _isDrawerOpen = false),
                      child: Container(
                        color: Colors.black.withValues(alpha: 0.12),
                      ),
                    ),
                  ),
                AnimatedPositioned(
                  duration: const Duration(milliseconds: 220),
                  curve: Curves.easeOutCubic,
                  left: _isDrawerOpen ? 0 : -280,
                  top: 0,
                  bottom: 0,
                  child: HamburgerDrawer(
                    currentRoom: _currentRoom,
                    totalProjectCount: projectCount,
                    totalChunkCount: chunkCount,
                    totalTaskCount: _totalTaskCount,
                    onSelectRoom: (room) {
                      setState(() {
                        _currentRoom = room;
                        _isDrawerOpen = false;
                      });
                    },
                    onClose: () => setState(() => _isDrawerOpen = false),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildTopAppBar(int projectCount) {
    return Container(
      height: 52,
      padding: const EdgeInsets.symmetric(horizontal: 18),
      decoration: const BoxDecoration(
        color: AppTheme.glassSurfaceStrong,
        border: Border(
          bottom: BorderSide(color: AppTheme.glassBorderDark, width: 1.0),
        ),
      ),
      child: Row(
        children: [
          IconFirstButton(
            icon: AppIcons.menu,
            tooltip: _isDrawerOpen ? 'Close Sidebar' : 'Open Sidebar',
            size: 34,
            iconSize: 18,
            onTap: () => setState(() => _isDrawerOpen = !_isDrawerOpen),
          ),
          const SizedBox(width: 10),
          const Text(
            'gnresearch',
            style: TextStyle(
              fontSize: 14.5,
              fontWeight: FontWeight.w700,
              letterSpacing: -0.3,
              color: AppTheme.textPrimary,
            ),
          ),
          const SizedBox(width: 18),

          // Primary 3-mode switcher pills
          _topNavPill('Mirror', AppIcons.mirror, ActiveRoom.mirror),
          const SizedBox(width: 6),
          _topNavPill('QLinker', AppIcons.qlinker, ActiveRoom.qlinker),
          const SizedBox(width: 6),
          _topNavPill('Grounded AI', AppIcons.chat, ActiveRoom.chat),

          const Spacer(),

          // Watching live status pill
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
            decoration: BoxDecoration(
              color: AppTheme.ceramicBackground,
              borderRadius: BorderRadius.circular(8),
              border: Border.all(color: AppTheme.ceramicBorder),
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Container(
                  width: 6,
                  height: 6,
                  decoration: BoxDecoration(
                    color: WorkspaceMirrorService.instance.isWatching.value
                        ? AppTheme.accentStatusActive
                        : AppTheme.accentStatusPaused,
                    shape: BoxShape.circle,
                  ),
                ),
                const SizedBox(width: 6),
                Text(
                  '$projectCount folders mirrored',
                  style: const TextStyle(
                    fontSize: 11,
                    fontWeight: FontWeight.w600,
                    color: AppTheme.textSecondary,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(width: 8),
          IconFirstButton(
            icon: AppIcons.folderOpen,
            tooltip: 'Open ~/Desktop/gnresearch in File Manager',
            size: 32,
            iconSize: 15,
            onTap: () => WorkspaceMirrorService.instance
                .openFolder(WorkspaceMirrorService.instance.workspaceRoot),
          ),
        ],
      ),
    );
  }

  Widget _topNavPill(String label, IconData icon, ActiveRoom room) {
    final active = _currentRoom == room;
    return InkWell(
      onTap: () => setState(() => _currentRoom = room),
      borderRadius: BorderRadius.circular(8),
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 130),
        padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 6),
        decoration: BoxDecoration(
          color: active ? AppTheme.accentSlate : Colors.transparent,
          borderRadius: BorderRadius.circular(8),
          border: active ? null : Border.all(color: Colors.transparent),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              icon,
              size: 14,
              color: active ? Colors.white : AppTheme.textSecondary,
            ),
            const SizedBox(width: 6),
            Text(
              label,
              style: TextStyle(
                fontSize: 12,
                fontWeight: active ? FontWeight.w600 : FontWeight.w500,
                color: active ? Colors.white : AppTheme.textSecondary,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildCurrentRoomView() {
    switch (_currentRoom) {
      case ActiveRoom.mirror:
        return WorkspaceMirrorRoom(
          initialSelectedFolder: _mirrorTargetFolder,
          onAskAiAboutProject: _askAiAboutProject,
          onOpenQLinker: () => setState(() => _currentRoom = ActiveRoom.qlinker),
        );
      case ActiveRoom.qlinker:
        return QLinkerRoom(
          onInspectProject: (pr) => _openProjectInMirror(pr.folderName),
          onAskAiAboutProject: _askAiAboutProject,
        );
      case ActiveRoom.chat:
        return GroundedChatRoom(
          initialPinnedFolder: _chatPinFolder,
          onOpenProjectFolder: _openProjectInMirror,
        );
      case ActiveRoom.home:
        return HomeLaunchRoom(
          onResumeTask: (task) => setState(() {
            _activeTask = task;
            _currentRoom = ActiveRoom.focus;
          }),
          onOpenLibrary: () => setState(() => _currentRoom = ActiveRoom.library),
          onOpenGallery: () => setState(() => _currentRoom = ActiveRoom.gallery),
        );
      case ActiveRoom.focus:
        return FocusRoom(
          activeTask: _activeTask,
          initialMode: _focusMode,
          onModeChanged: (mode) => setState(() => _focusMode = mode),
          onTaskUpdated: (task) => setState(() {
            _activeTask = task;
            _totalTaskCount = DatabaseService.instance.getTotalTaskCount();
          }),
          onBackToHome: () => setState(() => _currentRoom = ActiveRoom.mirror),
        );
      case ActiveRoom.library:
        return LibraryRoom(
          onSelectTask: (task) => setState(() {
            _activeTask = task;
            _currentRoom = ActiveRoom.focus;
          }),
          onTaskCreated: _loadLegacyState,
        );
      case ActiveRoom.gallery:
        return const GalleryRoom();
    }
  }
}
