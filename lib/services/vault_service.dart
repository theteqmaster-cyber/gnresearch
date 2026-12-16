import 'dart:io';
import 'package:path/path.dart' as p;

class VaultService {
  static final VaultService instance = VaultService._internal();
  VaultService._internal();

  Directory? _vaultDir;

  Directory get vaultDirectory {
    if (_vaultDir != null) return _vaultDir!;
    // Default to gnresearch_vault inside user's home or project folder
    final home = Platform.environment['HOME'] ?? '.';
    _vaultDir = Directory(p.join(home, 'Desktop', 'gnresearch', 'gnresearch_vault'));
    return _vaultDir!;
  }

  Future<void> initializeVault() async {
    final vault = vaultDirectory;
    if (!await vault.exists()) {
      await vault.create(recursive: true);
    }
    final tasksDir = Directory(p.join(vault.path, 'tasks'));
    if (!await tasksDir.exists()) {
      await tasksDir.create(recursive: true);
    }
  }

  Directory getTaskDirectory(String taskId) {
    final taskDir = Directory(p.join(vaultDirectory.path, 'tasks', taskId));
    if (!taskDir.existsSync()) {
      taskDir.createSync(recursive: true);
    }
    return taskDir;
  }

  Directory getTaskAssetsDirectory(String taskId) {
    final assetsDir = Directory(p.join(getTaskDirectory(taskId).path, 'assets'));
    if (!assetsDir.existsSync()) {
      assetsDir.createSync(recursive: true);
    }
    return assetsDir;
  }

  Directory getTaskAtreyDirectory(String taskId) {
    final atreyDir = Directory(p.join(getTaskDirectory(taskId).path, 'atrey'));
    if (!atreyDir.existsSync()) {
      atreyDir.createSync(recursive: true);
    }
    return atreyDir;
  }

  Directory getTaskAtreyHistoryDirectory(String taskId) {
    final historyDir = Directory(p.join(getTaskAtreyDirectory(taskId).path, 'history'));
    if (!historyDir.existsSync()) {
      historyDir.createSync(recursive: true);
    }
    return historyDir;
  }

  File getTaskDocumentFile(String taskId) {
    return File(p.join(getTaskDirectory(taskId).path, 'document.md'));
  }

  Future<String> copyAssetToTask(String taskId, String sourceFilePath) async {
    final sourceFile = File(sourceFilePath);
    if (!await sourceFile.exists()) return '';

    final assetsDir = getTaskAssetsDirectory(taskId);
    final filename = p.basename(sourceFilePath);
    final destinationPath = p.join(assetsDir.path, filename);
    
    // Copy file
    await sourceFile.copy(destinationPath);
    return destinationPath;
  }

  Future<void> openInDefaultApp(String filePath) async {
    try {
      if (Platform.isLinux) {
        await Process.run('xdg-open', [filePath]);
      }
    } catch (_) {}
  }

  Future<void> revealInFileManager(String filePath) async {
    try {
      if (Platform.isLinux) {
        // Try nautilus or dolphin or fallback to opening directory with xdg-open
        final file = File(filePath);
        final dirPath = (await file.exists()) ? p.dirname(filePath) : filePath;
        
        // Attempt nautilus select first
        final res = await Process.run('nautilus', ['--select', filePath]);
        if (res.exitCode != 0) {
          await Process.run('xdg-open', [dirPath]);
        }
      }
    } catch (_) {
      try {
        final dirPath = p.dirname(filePath);
        await Process.run('xdg-open', [dirPath]);
      } catch (_) {}
    }
  }

  Future<void> openVaultFolder() async {
    try {
      await Process.run('xdg-open', [vaultDirectory.path]);
    } catch (_) {}
  }
}
