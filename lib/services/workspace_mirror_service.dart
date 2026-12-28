import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:path/path.dart' as p;
import '../models/workspace_project.dart';

/// Ulwazi-style Zero-Copy Real-Time Workspace Mirror for ~/Desktop/gnresearch.
/// Watches real directories & .gnresearch.json manifests live — never moves or copies user files.
class WorkspaceMirrorService {
  static final WorkspaceMirrorService instance = WorkspaceMirrorService._internal();
  WorkspaceMirrorService._internal();

  /// Directories that belong to the gnresearch Flutter app itself (ignored in mirror).
  static const Set<String> _ignoredTopDirs = {
    'lib',
    'linux',
    'test',
    'assets',
    'build',
    'gnresearch_vault',
    '.git',
    '.dart_tool',
    '.idea',
    '.agents',
    '.agent',
  };

  /// Heavy/noisy child folders skipped when scanning subfolders/docs.
  static const Set<String> _ignoredChildDirs = {
    '.git',
    '.dart_tool',
    '.idea',
    '.venv',
    'venv',
    'node_modules',
    '__pycache__',
    'build',
    '.next',
    '.gradle',
  };

  static const Set<String> _docExtensions = {
    '.md',
    '.txt',
    '.pdf',
    '.docx',
    '.pptx',
    '.xlsx',
    '.html',
    '.tex',
    '.json',
    '.py',
    '.sh',
    '.dart',
  };

  final ValueNotifier<List<WorkspaceProject>> projects = ValueNotifier([]);
  final ValueNotifier<DateTime?> lastSyncedAt = ValueNotifier(null);
  final ValueNotifier<bool> isWatching = ValueNotifier(false);

  StreamSubscription<FileSystemEvent>? _rootSub;
  Timer? _debounceTimer;
  Timer? _periodicRefreshTimer;
  String? _workspaceRoot;

  String get workspaceRoot {
    if (_workspaceRoot != null) return _workspaceRoot!;
    final home = Platform.environment['HOME'] ?? '.';
    _workspaceRoot = p.join(home, 'Desktop', 'gnresearch');
    return _workspaceRoot!;
  }

  Future<void> initialize() async {
    await rescan();
    startWatching();
  }

  void startWatching() {
    if (isWatching.value) return;
    final dir = Directory(workspaceRoot);
    if (!dir.existsSync()) return;

    try {
      _rootSub = dir.watch(recursive: false).listen(
        (event) => _scheduleRescan(),
        onError: (_) {},
      );
      isWatching.value = true;
    } catch (_) {
      isWatching.value = false;
    }

    // Light periodic check (every 12s) catches .gnresearch.json edits inside subfolders
    // without spawning heavy recursive inotify watches over 1.3 GB data folders.
    _periodicRefreshTimer?.cancel();
    _periodicRefreshTimer = Timer.periodic(const Duration(seconds: 12), (_) {
      rescan(silentIfUnchanged: true);
    });
  }

  void disposeWatcher() {
    _rootSub?.cancel();
    _rootSub = null;
    _debounceTimer?.cancel();
    _periodicRefreshTimer?.cancel();
    isWatching.value = false;
  }

  void _scheduleRescan() {
    _debounceTimer?.cancel();
    _debounceTimer = Timer(const Duration(milliseconds: 550), () {
      rescan();
    });
  }

  Future<List<WorkspaceProject>> rescan({bool silentIfUnchanged = false}) async {
    final rootDir = Directory(workspaceRoot);
    if (!await rootDir.exists()) return [];

    final scanned = <WorkspaceProject>[];
    final entities = rootDir.listSync(followLinks: false);

    for (final entity in entities) {
      // Strictly skip files and symlinks (avoids duplicate alias folders)
      if (entity is! Directory) continue;
      final name = p.basename(entity.path);
      if (name.startsWith('.') || _ignoredTopDirs.contains(name)) continue;

      final proj = _scanSingleProject(entity, name);
      scanned.add(proj);
    }

    // Sort: active first, then by most recently modified
    scanned.sort((a, b) {
      final sa = _statusOrder(a.status);
      final sb = _statusOrder(b.status);
      if (sa != sb) return sa.compareTo(sb);
      return b.lastModified.compareTo(a.lastModified);
    });

    if (silentIfUnchanged && _sameSnapshot(projects.value, scanned)) {
      return projects.value;
    }

    projects.value = scanned;
    lastSyncedAt.value = DateTime.now();
    return scanned;
  }

  int _statusOrder(String status) {
    switch (status) {
      case 'active':
        return 0;
      case 'paused':
        return 1;
      case 'completed':
        return 2;
      case 'planned':
        return 3;
      default:
        return 4;
    }
  }

  bool _sameSnapshot(List<WorkspaceProject> a, List<WorkspaceProject> b) {
    if (a.length != b.length) return false;
    for (int i = 0; i < a.length; i++) {
      if (a[i].folderName != b[i].folderName ||
          a[i].fileCount != b[i].fileCount ||
          a[i].hasManifest != b[i].hasManifest ||
          a[i].manifestUpdatedAt != b[i].manifestUpdatedAt ||
          a[i].completionPct != b[i].completionPct ||
          a[i].lastModified != b[i].lastModified) {
        return false;
      }
    }
    return true;
  }

  WorkspaceProject _scanSingleProject(Directory dir, String folderName) {
    DateTime latestMod = dir.statSync().modified;
    int fileCount = 0;
    final subfolders = <SubfolderNode>[];
    final keyDocs = <WorkspaceDocRef>[];
    final stackHints = <String>{};

    // Level 1 + Level 2 lightweight scan (fast & safe even on 1.3 GB folders)
    List<FileSystemEntity> topChildren = [];
    try {
      topChildren = dir.listSync(followLinks: false);
    } catch (_) {}

    for (final child in topChildren) {
      final cName = p.basename(child.path);
      if (cName == '.gnresearch.json') {
        try {
          final st = child.statSync();
          if (st.modified.isAfter(latestMod)) latestMod = st.modified;
        } catch (_) {}
        continue;
      }
      if (cName.startsWith('.')) continue;

      if (child is Directory) {
        if (_ignoredChildDirs.contains(cName)) continue;
        int directFiles = 0;
        final grandChildren = <String>[];
        try {
          for (final sub in child.listSync(followLinks: false)) {
            final sName = p.basename(sub.path);
            if (sName.startsWith('.') || _ignoredChildDirs.contains(sName)) {
              continue;
            }
            if (sub is Directory) {
              grandChildren.add(sName);
            } else if (sub is File) {
              directFiles++;
              fileCount++;
              _collectStackHint(sName, stackHints);
              if (sName.toLowerCase().endsWith('.md') && keyDocs.length < 18) {
                final st = sub.statSync();
                keyDocs.add(WorkspaceDocRef(
                  name: sName,
                  relativePath: p.join(cName, sName),
                  fullPath: sub.path,
                  extension: p.extension(sName).toLowerCase(),
                  sizeBytes: st.size,
                  modifiedAt: st.modified,
                ));
              }
            }
          }
        } catch (_) {}
        grandChildren.sort();
        subfolders.add(SubfolderNode(
          name: cName,
          path: child.path,
          directFileCount: directFiles,
          childFolders: grandChildren.take(12).toList(),
        ));
      } else if (child is File) {
        fileCount++;
        _collectStackHint(cName, stackHints);
        try {
          final st = child.statSync();
          if (st.modified.isAfter(latestMod)) latestMod = st.modified;
          final ext = p.extension(cName).toLowerCase();
          if (_docExtensions.contains(ext) && keyDocs.length < 24) {
            keyDocs.add(WorkspaceDocRef(
              name: cName,
              relativePath: cName,
              fullPath: child.path,
              extension: ext,
              sizeBytes: st.size,
              modifiedAt: st.modified,
            ));
          }
        } catch (_) {}
      }
    }

    subfolders.sort((a, b) => a.name.toLowerCase().compareTo(b.name.toLowerCase()));
    keyDocs.sort((a, b) {
      final aMd = a.extension == '.md' ? 0 : 1;
      final bMd = b.extension == '.md' ? 0 : 1;
      if (aMd != bMd) return aMd.compareTo(bMd);
      return b.modifiedAt.compareTo(a.modifiedAt);
    });

    final isEmptyStub = fileCount == 0 && subfolders.isEmpty;

    // Layer 2: Read .gnresearch.json if present
    Map<String, dynamic>? manifest;
    final manifestFile = File(p.join(dir.path, '.gnresearch.json'));
    if (manifestFile.existsSync()) {
      try {
        final decoded = jsonDecode(manifestFile.readAsStringSync());
        if (decoded is Map<String, dynamic>) {
          manifest = decoded;
        }
      } catch (_) {}
    }

    final hasManifest = manifest != null;
    final fallbackCat = _inferFallbackCategory(folderName, isEmptyStub, stackHints);

    List<String> strList(dynamic raw) {
      if (raw is List) {
        return raw.map((e) => e.toString().trim()).where((e) => e.isNotEmpty).toList();
      }
      return [];
    }

    final displayName = (manifest?['name'] ?? '').toString().trim().isNotEmpty
        ? manifest!['name'].toString().trim()
        : _prettifyName(folderName);

    final status = (manifest?['status'] ?? (isEmptyStub ? 'planned' : 'active'))
        .toString()
        .trim()
        .toLowerCase();

    final pctRaw = manifest?['completion_pct'];
    final completionPct = pctRaw is num
        ? pctRaw.toInt().clamp(0, 100)
        : (isEmptyStub ? 0 : 50);

    return WorkspaceProject(
      folderName: folderName,
      dirPath: dir.path,
      hasManifest: hasManifest,
      isEmptyStub: isEmptyStub,
      lastModified: latestMod,
      fileCount: fileCount,
      totalSubfolders: subfolders.length,
      subfolders: subfolders,
      keyDocs: keyDocs,
      detectedStack: stackHints.toList()..sort(),
      displayName: displayName,
      category: (manifest?['category'] ?? fallbackCat.$1).toString().trim(),
      subcategory: (manifest?['subcategory'] ?? fallbackCat.$2).toString().trim(),
      status: status,
      completionPct: completionPct,
      summary: (manifest?['summary'] ??
              (isEmptyStub
                  ? 'Empty workspace placeholder ready for your next Antigravity build.'
                  : 'Live mirrored folder ($fileCount files, ${subfolders.length} subfolders) — no .gnresearch.json manifest yet.'))
          .toString()
          .trim(),
      problem: (manifest?['problem'] ?? '').toString().trim(),
      solution: (manifest?['solution'] ?? '').toString().trim(),
      stack: strList(manifest?['stack']),
      impact: (manifest?['impact'] ?? '').toString().trim(),
      keyFiles: strList(manifest?['key_files']),
      launchCmd: (manifest?['launch_cmd'] ?? '').toString().trim(),
      nextSteps: strList(manifest?['next_steps']),
      tags: strList(manifest?['tags']),
      manifestUpdatedAt: (manifest?['updated_at'] ?? '').toString().trim(),
    );
  }

  void _collectStackHint(String fileName, Set<String> hints) {
    final low = fileName.toLowerCase();
    if (low == 'pubspec.yaml' || low.endsWith('.dart')) hints.add('Flutter / Dart');
    if (low == 'package.json' || low.endsWith('.ts') || low.endsWith('.tsx')) hints.add('TypeScript / Node');
    if (low.endsWith('.py')) hints.add('Python');
    if (low.endsWith('.sh')) hints.add('Bash');
    if (low.endsWith('.php')) hints.add('PHP');
    if (low.endsWith('.tex')) hints.add('LaTeX');
    if (low.endsWith('.pptx')) hints.add('PPTX');
    if (low.endsWith('.docx')) hints.add('DOCX');
    if (low.endsWith('.pdf')) hints.add('PDF');
    if (low.endsWith('.apk')) hints.add('Android APK');
    if (low.endsWith('.ino') || low.endsWith('.hex') || low.endsWith('.asm')) hints.add('Embedded / AVR');
    if (low.endsWith('.md')) hints.add('Markdown');
  }

  (String, String) _inferFallbackCategory(
    String folderName,
    bool isEmpty,
    Set<String> hints,
  ) {
    if (isEmpty) return ('Inbox & Planned', 'Empty Placeholder');
    final low = folderName.toLowerCase();
    if (low.contains('revision') ||
        low.contains('revison') ||
        low.contains('ilearn') ||
        low.contains('assignment') ||
        low.contains('quiz') ||
        low.contains('paper') ||
        low.contains('graph')) {
      return ('Academic & Research', 'Unindexed Study');
    }
    if (low.contains('cv') || low.contains('shop')) {
      return ('Career & Client', 'Unindexed');
    }
    if (hints.contains('Python') || hints.contains('Flutter / Dart')) {
      return ('Flagship & AI Systems', 'Unindexed Build');
    }
    return ('Systems & Linux Ops', 'Unindexed Folder');
  }

  String _prettifyName(String raw) {
    return raw
        .replaceAll('_', ' ')
        .replaceAll('-', ' ')
        .split(' ')
        .where((w) => w.isNotEmpty)
        .map((w) => w[0].toUpperCase() + w.substring(1))
        .join(' ');
  }

  // --- Derived Taxonomy (Real-Time Categories & Subcategories) ---

  List<String> getCategories() {
    final cats = <String>{};
    for (final p in projects.value) {
      cats.add(p.category);
    }
    final ordered = [
      'Flagship & AI Systems',
      'Systems & Linux Ops',
      'Academic & Research',
      'Career & Client',
      'Inbox & Planned',
    ];
    final result = <String>[];
    for (final c in ordered) {
      if (cats.remove(c)) result.add(c);
    }
    result.addAll(cats.toList()..sort());
    return result;
  }

  List<String> getSubcategories(String? category) {
    final subs = <String>{};
    for (final proj in projects.value) {
      if (category == null || category == 'All' || proj.category == category) {
        if (proj.subcategory.isNotEmpty) subs.add(proj.subcategory);
      }
    }
    return subs.toList()..sort();
  }

  // --- Ulwazi-Style Zero-Copy Native Linux Actions ---

  Future<void> openFolder(String dirPath) async {
    try {
      await Process.start('xdg-open', [dirPath], mode: ProcessStartMode.detached);
    } catch (_) {}
  }

  Future<void> openFile(String filePath) async {
    try {
      await Process.start('xdg-open', [filePath], mode: ProcessStartMode.detached);
    } catch (_) {}
  }

  Future<void> openInTerminal(String dirPath) async {
    final terminals = [
      ('gnome-terminal', ['--working-directory=$dirPath']),
      ('xfce4-terminal', ['--working-directory=$dirPath']),
      ('konsole', ['--workdir', dirPath]),
      ('x-terminal-emulator', <String>[]),
    ];
    for (final (bin, args) in terminals) {
      try {
        final which = await Process.run('which', [bin]);
        if (which.exitCode == 0) {
          await Process.start(
            bin,
            args,
            workingDirectory: dirPath,
            mode: ProcessStartMode.detached,
          );
          return;
        }
      } catch (_) {}
    }
  }

  Future<bool> runLaunchCommand(WorkspaceProject proj) async {
    if (proj.launchCmd.isEmpty) return false;
    try {
      await Process.start(
        '/bin/bash',
        ['-lc', proj.launchCmd],
        workingDirectory: proj.dirPath,
        mode: ProcessStartMode.detached,
      );
      return true;
    } catch (_) {
      return false;
    }
  }

  /// Scaffolds a clean new project directory + starter .gnresearch.json ready for Antigravity.
  Future<WorkspaceProject> scaffoldNewProject({
    required String folderName,
    String category = 'Flagship & AI Systems',
    String subcategory = 'New Experiment',
    String summary = '',
    List<String> tags = const [],
  }) async {
    final cleanFolder = folderName
        .trim()
        .replaceAll(RegExp(r'[/\\:*?"<>|]'), '-')
        .trim();
    if (cleanFolder.isEmpty) {
      throw ArgumentError('Folder name cannot be empty.');
    }

    final targetDir = Directory(p.join(workspaceRoot, cleanFolder));
    if (!await targetDir.exists()) {
      await targetDir.create(recursive: true);
    }

    final manifestFile = File(p.join(targetDir.path, '.gnresearch.json'));
    if (!await manifestFile.exists()) {
      final data = {
        'schema_version': 1,
        'name': _prettifyName(cleanFolder),
        'category': category,
        'subcategory': subcategory,
        'status': 'planned',
        'completion_pct': 0,
        'summary': summary.isNotEmpty
            ? summary
            : 'Newly scaffolded gnresearch workspace folder ready for development.',
        'problem': '',
        'solution': '',
        'stack': <String>[],
        'impact': '',
        'key_files': <String>[],
        'launch_cmd': '',
        'next_steps': ['Define architecture and kick off first build sprint'],
        'tags': tags.isNotEmpty ? tags : [cleanFolder.toLowerCase()],
        'updated_at': DateTime.now().toIso8601String(),
      };
      await manifestFile
          .writeAsString('${const JsonEncoder.withIndent('  ').convert(data)}\n');
    }

    await rescan();
    return projects.value.firstWhere(
      (pr) => pr.folderName == cleanFolder,
      orElse: () => _scanSingleProject(targetDir, cleanFolder),
    );
  }

  /// Updates (or initializes) a project's .gnresearch.json manifest cleanly in-place.
  Future<WorkspaceProject?> updateProjectManifest(
    WorkspaceProject proj, {
    String? name,
    String? category,
    String? subcategory,
    String? status,
    int? completionPct,
    String? summary,
    String? problem,
    String? solution,
    String? impact,
    String? launchCmd,
    List<String>? stack,
    List<String>? nextSteps,
    List<String>? tags,
  }) async {
    final manifestFile = File(p.join(proj.dirPath, '.gnresearch.json'));
    Map<String, dynamic> data = {};
    if (await manifestFile.exists()) {
      try {
        final dec = jsonDecode(await manifestFile.readAsString());
        if (dec is Map<String, dynamic>) data = dec;
      } catch (_) {}
    }

    data['schema_version'] = 1;
    data['name'] = (name ?? proj.displayName).trim();
    data['category'] = (category ?? proj.category).trim();
    data['subcategory'] = (subcategory ?? proj.subcategory).trim();
    data['status'] = (status ?? proj.status).trim().toLowerCase();
    data['completion_pct'] = (completionPct ?? proj.completionPct).clamp(0, 100);
    data['summary'] = (summary ?? proj.summary).trim();
    data['problem'] = (problem ?? proj.problem).trim();
    data['solution'] = (solution ?? proj.solution).trim();
    data['stack'] = stack ?? proj.effectiveStack;
    data['impact'] = (impact ?? proj.impact).trim();
    data['key_files'] = proj.keyFiles.isNotEmpty
        ? proj.keyFiles
        : proj.keyDocs.take(5).map((d) => d.relativePath).toList();
    data['launch_cmd'] = (launchCmd ?? proj.launchCmd).trim();
    data['next_steps'] = nextSteps ?? proj.nextSteps;
    data['tags'] = tags ?? proj.tags;
    data['updated_at'] = DateTime.now().toIso8601String();

    await manifestFile
        .writeAsString('${const JsonEncoder.withIndent('  ').convert(data)}\n');
    await rescan();
    for (final pr in projects.value) {
      if (pr.folderName == proj.folderName) return pr;
    }
    return null;
  }

  /// Copies dropped files safely into a target project folder without overwriting existing files.
  Future<int> dropFilesIntoProject(WorkspaceProject proj, List<String> paths) async {
    int copied = 0;
    for (final srcPath in paths) {
      final f = File(srcPath);
      if (!await f.exists()) continue;
      final base = p.basename(srcPath);
      var dest = File(p.join(proj.dirPath, base));
      if (await dest.exists()) {
        final stem = p.basenameWithoutExtension(base);
        final ext = p.extension(base);
        dest = File(p.join(proj.dirPath, '${stem}_${DateTime.now().millisecondsSinceEpoch}$ext'));
      }
      try {
        await f.copy(dest.path);
        copied++;
      } catch (_) {}
    }
    if (copied > 0) await rescan();
    return copied;
  }

  /// Generates a clean Markdown snapshot of all projects currently mirrored in gnresearch.
  String buildLivePortfolioMarkdown() {
    final buf = StringBuffer();
    buf.writeln('# gnresearch Live Portfolio Snapshot');
    buf.writeln('Generated: ${DateTime.now().toIso8601String()}');
    buf.writeln('Workspace: `$workspaceRoot`\n');

    for (final cat in getCategories()) {
      final list = projects.value.where((p) => p.category == cat).toList();
      if (list.isEmpty) continue;
      buf.writeln('## $cat (${list.length})');
      for (final pr in list) {
        buf.writeln(
            '- **${pr.displayName}** (`${pr.folderName}/`) — `${pr.status}` (${pr.completionPct}%) | ${pr.subcategory}');
        buf.writeln('  - ${pr.summary}');
        if (pr.effectiveStack.isNotEmpty) {
          buf.writeln('  - Stack: ${pr.effectiveStack.join(", ")}');
        }
        if (pr.impact.isNotEmpty) {
          buf.writeln('  - Impact: ${pr.impact}');
        }
      }
      buf.writeln();
    }
    return buf.toString();
  }
}

