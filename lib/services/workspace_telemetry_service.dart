import 'dart:async';
import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:path/path.dart' as p;
import '../models/workspace_project.dart';
import 'workspace_mirror_service.dart';

class ProjectTelemetry {
  final bool gitDirty;
  final int gitChangedCount;
  final int? livePort;

  const ProjectTelemetry({
    this.gitDirty = false,
    this.gitChangedCount = 0,
    this.livePort,
  });

  bool get hasLiveService => livePort != null;
}

class FileTreeEntry {
  final String name;
  final String relativePath;
  final String fullPath;
  final bool isDirectory;
  final int sizeBytes;
  final int depth;

  const FileTreeEntry({
    required this.name,
    required this.relativePath,
    required this.fullPath,
    required this.isDirectory,
    required this.sizeBytes,
    required this.depth,
  });
}

/// Lightweight local Linux telemetry (listening ports + git dirty folders + safe file preview).
/// Runs asynchronously and caches results so UI frames stay locked at 60fps.
class WorkspaceTelemetryService {
  static final WorkspaceTelemetryService instance = WorkspaceTelemetryService._internal();
  WorkspaceTelemetryService._internal();

  final ValueNotifier<Map<String, ProjectTelemetry>> telemetryByFolder = ValueNotifier({});
  final ValueNotifier<Set<int>> listeningPorts = ValueNotifier({});
  final ValueNotifier<int> totalDirtyFiles = ValueNotifier(0);

  Timer? _timer;
  bool _probing = false;

  void start() {
    refresh();
    _timer?.cancel();
    _timer = Timer.periodic(const Duration(seconds: 18), (_) => refresh());
  }

  void stop() {
    _timer?.cancel();
    _timer = null;
  }

  Future<void> refresh() async {
    if (_probing) return;
    _probing = true;
    try {
      final root = WorkspaceMirrorService.instance.workspaceRoot;
      final results = await Future.wait([
        _probeListeningPorts(),
        _probeGitDirtyFolders(root),
      ]);
      final ports = results[0] as Set<int>;
      final dirtyCounts = results[1] as Map<String, int>;

      listeningPorts.value = ports;
      totalDirtyFiles.value = dirtyCounts.values.fold(0, (a, b) => a + b);

      final mapped = <String, ProjectTelemetry>{};
      final projects = WorkspaceMirrorService.instance.projects.value;
      for (final pr in projects) {
        final dirtyN = dirtyCounts[pr.folderName] ?? 0;
        final livePort = _matchLivePort(pr, ports);
        if (dirtyN > 0 || livePort != null) {
          mapped[pr.folderName] = ProjectTelemetry(
            gitDirty: dirtyN > 0,
            gitChangedCount: dirtyN,
            livePort: livePort,
          );
        }
      }
      telemetryByFolder.value = mapped;
    } catch (_) {
    } finally {
      _probing = false;
    }
  }

  ProjectTelemetry forProject(String folderName) =>
      telemetryByFolder.value[folderName] ?? const ProjectTelemetry();

  Future<Set<int>> _probeListeningPorts() async {
    final ports = <int>{};
    try {
      final res = await Process.run('ss', ['-tln']).timeout(const Duration(seconds: 3));
      if (res.exitCode == 0) {
        final rx = RegExp(r':(\d+)\s');
        for (final line in res.stdout.toString().split('\n')) {
          final m = rx.firstMatch(line);
          if (m != null) {
            final port = int.tryParse(m.group(1) ?? '');
            if (port != null && port >= 80 && port <= 65535) {
              ports.add(port);
            }
          }
        }
      }
    } catch (_) {}
    return ports;
  }

  Future<Map<String, int>> _probeGitDirtyFolders(String root) async {
    final counts = <String, int>{};
    try {
      final res = await Process.run(
        'git',
        ['-C', root, 'status', '--porcelain'],
      ).timeout(const Duration(seconds: 4));
      if (res.exitCode == 0) {
        for (final raw in res.stdout.toString().split('\n')) {
          if (raw.length < 4) continue;
          var pathPart = raw.substring(3).trim();
          if (pathPart.startsWith('"') && pathPart.endsWith('"')) {
            pathPart = pathPart.substring(1, pathPart.length - 1);
          }
          if (pathPart.contains(' -> ')) {
            pathPart = pathPart.split(' -> ').last.trim();
          }
          final top = pathPart.split('/').first;
          if (top.isNotEmpty) {
            counts[top] = (counts[top] ?? 0) + 1;
          }
        }
      }
    } catch (_) {}
    return counts;
  }

  int? _matchLivePort(WorkspaceProject pr, Set<int> openPorts) {
    if (openPorts.isEmpty) return null;
    final hay = '${pr.summary} ${pr.solution} ${pr.impact} ${pr.launchCmd}';
    final matches = RegExp(r'(?::|port\s+)(\d{4,5})\b', caseSensitive: false).allMatches(hay);
    for (final m in matches) {
      final port = int.tryParse(m.group(1) ?? '');
      if (port != null && openPorts.contains(port)) return port;
    }
    if (pr.folderName.toLowerCase().contains('mcr') && openPorts.contains(8787)) {
      return 8787;
    }
    return null;
  }

  /// Lists up to 2 levels of clean files & folders inside a project for the Dossier Files tab.
  List<FileTreeEntry> listProjectFiles(String dirPath) {
    final root = Directory(dirPath);
    if (!root.existsSync()) return [];
    const skip = {
      '.git', '.dart_tool', '.idea', '.venv', 'venv', 'node_modules',
      '__pycache__', 'build', '.gradle', '.next',
    };
    final out = <FileTreeEntry>[];

    void walk(Directory d, int depth, String relPrefix) {
      if (depth > 2 || out.length >= 160) return;
      List<FileSystemEntity> items = [];
      try {
        items = d.listSync(followLinks: false);
      } catch (_) {
        return;
      }
      items.sort((a, b) {
        final aDir = a is Directory ? 0 : 1;
        final bDir = b is Directory ? 0 : 1;
        if (aDir != bDir) return aDir.compareTo(bDir);
        return p.basename(a.path).toLowerCase().compareTo(p.basename(b.path).toLowerCase());
      });
      for (final e in items) {
        final name = p.basename(e.path);
        if (skip.contains(name)) continue;
        if (name.startsWith('.') && name != '.gnresearch.json' && name != '.gitignore') continue;
        final rel = relPrefix.isEmpty ? name : p.join(relPrefix, name);
        if (e is Directory) {
          out.add(FileTreeEntry(
            name: name,
            relativePath: rel,
            fullPath: e.path,
            isDirectory: true,
            sizeBytes: 0,
            depth: depth,
          ));
          walk(e, depth + 1, rel);
        } else if (e is File) {
          int sz = 0;
          try {
            sz = e.statSync().size;
          } catch (_) {}
          out.add(FileTreeEntry(
            name: name,
            relativePath: rel,
            fullPath: e.path,
            isDirectory: false,
            sizeBytes: sz,
            depth: depth,
          ));
        }
        if (out.length >= 160) break;
      }
    }

    walk(root, 0, '');
    return out;
  }

  /// Safely reads text preview (up to 36KB) for code/markdown/json/shell files.
  String readSafePreview(String filePath) {
    final f = File(filePath);
    if (!f.existsSync()) return 'File not found on disk.';
    final ext = p.extension(filePath).toLowerCase();
    const binaryExts = {
      '.png', '.jpg', '.jpeg', '.webp', '.gif', '.pdf', '.apk', '.zip', '.rar',
      '.mp3', '.mp4', '.mkv', '.glb', '.blend', '.blend1', '.db', '.sqlite', '.onnx',
    };
    if (binaryExts.contains(ext)) {
      final kb = (f.lengthSync() / 1024).toStringAsFixed(1);
      return '[Binary file: ${p.basename(filePath)} — $kb KB]\n\nClick "Open External" to inspect with your default system viewer.';
    }
    RandomAccessFile? raf;
    try {
      raf = f.openSync();
      final bytes = raf.readSync(36 * 1024);
      final raw = String.fromCharCodes(bytes.where((b) => b == 9 || b == 10 || b == 13 || b >= 32));
      return f.lengthSync() > 36 * 1024 ? '$raw\n\n... (truncated at 36 KB preview)' : raw;
    } catch (e) {
      return 'Could not preview file: $e';
    } finally {
      try {
        raf?.closeSync();
      } catch (_) {}
    }
  }

  static String formatRelativeTime(DateTime dt) {
    final diff = DateTime.now().difference(dt);
    if (diff.inMinutes < 2) return 'just now';
    if (diff.inMinutes < 60) return '${diff.inMinutes}m ago';
    if (diff.inHours < 24) return '${diff.inHours}h ago';
    if (diff.inDays < 7) return '${diff.inDays}d ago';
    if (diff.inDays < 30) return '${(diff.inDays / 7).floor()}w ago';
    return '${dt.year}-${dt.month.toString().padLeft(2, '0')}-${dt.day.toString().padLeft(2, '0')}';
  }

  static String formatBytes(int bytes) {
    if (bytes < 1024) return '$bytes B';
    if (bytes < 1024 * 1024) return '${(bytes / 1024).toStringAsFixed(1)} KB';
    return '${(bytes / (1024 * 1024)).toStringAsFixed(1)} MB';
  }
}
