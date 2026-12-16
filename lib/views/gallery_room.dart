import 'dart:io';
import 'package:flutter/material.dart';
import 'package:path/path.dart' as p;
import '../core/app_icons.dart';
import '../core/theme.dart';
import '../services/vault_service.dart';
import '../widgets/glass_container.dart';
import '../widgets/icon_first_button.dart';

class GalleryRoom extends StatefulWidget {
  const GalleryRoom({super.key});

  @override
  State<GalleryRoom> createState() => _GalleryRoomState();
}

class _GalleryRoomState extends State<GalleryRoom> {
  List<FileSystemEntity> _allAssets = [];
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _scanVaultAssets();
  }

  Future<void> _scanVaultAssets() async {
    setState(() => _isLoading = true);
    final vault = VaultService.instance.vaultDirectory;
    final tasksDir = Directory(p.join(vault.path, 'tasks'));
    List<FileSystemEntity> found = [];

    if (await tasksDir.exists()) {
      final taskDirs = tasksDir.listSync().whereType<Directory>();
      for (final tDir in taskDirs) {
        final assetsDir = Directory(p.join(tDir.path, 'assets'));
        if (await assetsDir.exists()) {
          final files = assetsDir.listSync().whereType<File>();
          found.addAll(files);
        }
      }
    }

    setState(() {
      _allAssets = found;
      _isLoading = false;
    });
  }

  bool _isImage(String path) {
    final ext = p.extension(path).toLowerCase();
    return ['.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp', '.svg'].contains(ext);
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 28.0, vertical: 20.0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Vault Asset Gallery',
                    style: TextStyle(
                      fontSize: 22,
                      fontWeight: FontWeight.w700,
                      letterSpacing: -0.4,
                      color: AppTheme.textPrimary,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    '${_allAssets.length} reference documents and media files stored in isolated vault',
                    style: const TextStyle(fontSize: 12, color: AppTheme.textMuted),
                  ),
                ],
              ),
              Row(
                children: [
                  IconFirstButton(
                    icon: AppIcons.refresh,
                    tooltip: 'Refresh Vault Assets',
                    size: 34,
                    iconSize: 16,
                    onTap: _scanVaultAssets,
                  ),
                  const SizedBox(width: 8),
                  ElevatedButton.icon(
                    onPressed: () => VaultService.instance.openVaultFolder(),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: AppTheme.accentSlate,
                      foregroundColor: Colors.white,
                      elevation: 0,
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(AppTheme.radiusButton)),
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                    ),
                    icon: const Icon(AppIcons.vault, size: 15),
                    label: const Text('Open Vault in Linux', style: TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600)),
                  ),
                ],
              ),
            ],
          ),

          const SizedBox(height: 20),

          Expanded(
            child: _isLoading
                ? const Center(child: CircularProgressIndicator(strokeWidth: 2, color: AppTheme.accentSlate))
                : _allAssets.isEmpty
                    ? Center(
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: const [
                            Icon(AppIcons.gallery, size: 40, color: AppTheme.textMuted),
                            SizedBox(height: 14),
                            Text(
                              'No assets in the vault yet',
                              style: TextStyle(fontSize: 15, fontWeight: FontWeight.w600, color: AppTheme.textPrimary),
                            ),
                            SizedBox(height: 6),
                            Text(
                              'Drag and drop files into any task in the Focus Room to populate this gallery.',
                              style: TextStyle(fontSize: 12.5, color: AppTheme.textSecondary),
                            ),
                          ],
                        ),
                      )
                    : GridView.builder(
                        gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(
                          maxCrossAxisExtent: 220,
                          mainAxisSpacing: 14,
                          crossAxisSpacing: 14,
                          childAspectRatio: 0.85,
                        ),
                        itemCount: _allAssets.length,
                        itemBuilder: (context, index) {
                          final file = _allAssets[index] as File;
                          final filename = p.basename(file.path);
                          final isImg = _isImage(file.path);

                          return GlassContainer(
                            borderRadius: AppTheme.radiusCard,
                            backgroundColor: Colors.white.withValues(alpha: 0.9),
                            padding: const EdgeInsets.all(10),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Expanded(
                                  child: ClipRRect(
                                    borderRadius: BorderRadius.circular(8),
                                    child: Container(
                                      color: AppTheme.ceramicBackground,
                                      width: double.infinity,
                                      child: isImg
                                          ? Image.file(
                                              file,
                                              fit: BoxFit.cover,
                                              errorBuilder: (ctx, err, st) => const Center(
                                                child: Icon(AppIcons.image, size: 28, color: AppTheme.textMuted),
                                              ),
                                            )
                                          : Center(
                                              child: Column(
                                                mainAxisSize: MainAxisSize.min,
                                                children: [
                                                  const Icon(AppIcons.document, size: 32, color: AppTheme.textSecondary),
                                                  const SizedBox(height: 4),
                                                  Text(
                                                    p.extension(file.path).toUpperCase(),
                                                    style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w700, color: AppTheme.textMuted),
                                                  ),
                                                ],
                                              ),
                                            ),
                                    ),
                                  ),
                                ),
                                const SizedBox(height: 8),
                                Text(
                                  filename,
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                  style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: AppTheme.textPrimary),
                                ),
                                const SizedBox(height: 6),
                                Row(
                                  mainAxisAlignment: MainAxisAlignment.end,
                                  children: [
                                    IconFirstButton(
                                      icon: AppIcons.external,
                                      tooltip: 'Open in Linux Default App',
                                      size: 26,
                                      iconSize: 13,
                                      onTap: () => VaultService.instance.openInDefaultApp(file.path),
                                    ),
                                    const SizedBox(width: 4),
                                    IconFirstButton(
                                      icon: AppIcons.gallery,
                                      tooltip: 'Reveal in File Manager',
                                      size: 26,
                                      iconSize: 13,
                                      onTap: () => VaultService.instance.revealInFileManager(file.path),
                                    ),
                                  ],
                                ),
                              ],
                            ),
                          );
                        },
                      ),
          ),
        ],
      ),
    );
  }
}
