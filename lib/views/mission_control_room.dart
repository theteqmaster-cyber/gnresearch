import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../core/app_icons.dart';
import '../core/theme.dart';
import '../models/workspace_project.dart';
import '../services/rag_index_service.dart';
import '../services/workspace_mirror_service.dart';
import '../services/workspace_telemetry_service.dart';
import '../widgets/lab_brand_mark.dart';

/// Lab Mission Control — Flagship Bento Overview Canvas for gnresearch v3.0.
class MissionControlRoom extends StatelessWidget {
  final ValueChanged<WorkspaceProject> onInspectProject;
  final ValueChanged<WorkspaceProject> onAskAiAboutProject;
  final ValueChanged<String> onFilterCategoryInMirror;
  final VoidCallback onOpenSpotlight;
  final VoidCallback onOpenConstellation;
  final VoidCallback onCreateNewProject;
  final ValueChanged<String> onToast;

  const MissionControlRoom({
    super.key,
    required this.onInspectProject,
    required this.onAskAiAboutProject,
    required this.onFilterCategoryInMirror,
    required this.onOpenSpotlight,
    required this.onOpenConstellation,
    required this.onCreateNewProject,
    required this.onToast,
  });

  @override
  Widget build(BuildContext context) {
    final p = AppTheme.palette;
    final projects = WorkspaceMirrorService.instance.projects.value;
    final chunks = RagIndexService.instance.chunkCount.value;
    final docs = RagIndexService.instance.indexedDocCount.value;
    final telemetry = WorkspaceTelemetryService.instance.telemetryByFolder.value;

    final withManifest = projects.where((x) => x.hasManifest).toList();
    final missingManifest = projects.where((x) => !x.hasManifest).toList();
    final activeCount = projects.where((x) => x.status == 'active').length;
    final completedCount = projects.where((x) => x.status == 'completed').length;
    final launchableCount = projects.where((x) => x.launchCmd.isNotEmpty).length;
    final avgPct = projects.isEmpty
        ? 0
        : (projects.map((x) => x.completionPct).reduce((a, b) => a + b) / projects.length).round();

    // Most recently touched projects (regardless of status)
    final recent = List<WorkspaceProject>.from(projects)
      ..sort((a, b) => b.lastModified.compareTo(a.lastModified));
    final continueWorking = recent.take(4).toList();

    // Category distribution for Donut chart
    final catMap = <String, int>{};
    for (final pr in projects) {
      catMap[pr.category] = (catMap[pr.category] ?? 0) + 1;
    }
    final catEntries = catMap.entries.toList()..sort((a, b) => b.value.compareTo(a.value));

    final hour = DateTime.now().hour;
    final greeting = hour < 12
        ? 'Good morning, Architect'
        : (hour < 18 ? 'Good afternoon, Architect' : 'Late-night R&D Session');

    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(26, 22, 26, 36),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // HERO BANNER
          Container(
            padding: const EdgeInsets.all(22),
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(18),
              gradient: LinearGradient(
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
                colors: p.isDark
                    ? [
                        const Color(0xFF10192D),
                        const Color(0xFF121528),
                        const Color(0xFF0E1422),
                      ]
                    : [
                        Colors.white,
                        const Color(0xFFF3F6FB),
                        Colors.white,
                      ],
              ),
              border: Border.all(color: p.borderStrong.withValues(alpha: 0.7)),
            ),
            child: Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Wrap(
                        spacing: 8,
                        runSpacing: 6,
                        crossAxisAlignment: WrapCrossAlignment.center,
                        children: [
                          LabBadge(
                            label: 'LIVE ZERO-COPY MIRROR',
                            color: p.emerald,
                            pulsingDot: true,
                          ),
                          LabBadge(
                            label: '$chunks BM25 CHUNKS · $docs DOCS',
                            color: p.sky,
                            icon: AppIcons.cpu,
                          ),
                          if (WorkspaceTelemetryService.instance.totalDirtyFiles.value > 0)
                            LabBadge(
                              label:
                                  '${WorkspaceTelemetryService.instance.totalDirtyFiles.value} UNCOMMITTED',
                              color: p.amber,
                              icon: AppIcons.git,
                            ),
                        ],
                      ),
                      const SizedBox(height: 12),
                      Text(
                        greeting,
                        style: TextStyle(
                          fontSize: 24,
                          fontWeight: FontWeight.w800,
                          letterSpacing: -0.6,
                          color: p.textPrimary,
                        ),
                      ),
                      const SizedBox(height: 5),
                      Text(
                        'Commanding ${projects.length} mirrored R&D projects inside ~/Desktop/gnresearch — $activeCount active builds, $completedCount shipped, $launchableCount launchable directly.',
                        style: TextStyle(fontSize: 13, color: p.textSecondary, height: 1.45),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 20),
                Wrap(
                  spacing: 10,
                  runSpacing: 8,
                  children: [
                    _heroActionBtn(
                      icon: AppIcons.search,
                      label: 'Spotlight (Ctrl+K)',
                      accent: p.sky,
                      filled: false,
                      onTap: onOpenSpotlight,
                    ),
                    _heroActionBtn(
                      icon: AppIcons.constellation,
                      label: 'Constellation',
                      accent: p.violet,
                      filled: false,
                      onTap: onOpenConstellation,
                    ),
                    _heroActionBtn(
                      icon: AppIcons.add,
                      label: 'New Project',
                      accent: p.emerald,
                      filled: true,
                      onTap: onCreateNewProject,
                    ),
                  ],
                ),
              ],
            ),
          ),

          const SizedBox(height: 18),

          // KPI METRIC STRIP
          LayoutBuilder(
            builder: (context, c) {
              final cols = c.maxWidth > 900 ? 4 : 2;
              final tiles = [
                _kpiTile('Mirrored Folders', '${projects.length}', '${withManifest.length} structured', p.sky, AppIcons.mirror),
                _kpiTile('Active Builds', '$activeCount', '$completedCount completed', p.emerald, AppIcons.play),
                _kpiTile('Average Progress', '$avgPct%', '$launchableCount runnable apps', p.violet, AppIcons.zap),
                _kpiTile('Knowledge Base', '$chunks', '$docs indexed docs', p.amber, AppIcons.chat),
              ];
              return GridView.count(
                crossAxisCount: cols,
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                mainAxisSpacing: 12,
                crossAxisSpacing: 12,
                childAspectRatio: cols == 4 ? 2.65 : 2.9,
                children: tiles,
              );
            },
          ),

          const SizedBox(height: 22),

          // MAIN 2-COLUMN BENTO: CONTINUE WORKING (LEFT) + CATEGORY DONUT & MANIFEST HEALTH (RIGHT)
          LayoutBuilder(
            builder: (context, c) {
              final wide = c.maxWidth >= 920;
              final leftCol = Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  _sectionHeader('CONTINUE WHERE YOU LEFT OFF', 'Most recently modified across your workspace', p),
                  const SizedBox(height: 10),
                  GridView.builder(
                    itemCount: continueWorking.length,
                    shrinkWrap: true,
                    physics: const NeverScrollableScrollPhysics(),
                    gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
                      crossAxisCount: c.maxWidth > 680 ? 2 : 1,
                      mainAxisSpacing: 12,
                      crossAxisSpacing: 12,
                      childAspectRatio: 1.55,
                    ),
                    itemBuilder: (_, idx) => _continueCard(
                      continueWorking[idx],
                      telemetry[continueWorking[idx].folderName],
                      p,
                    ),
                  ),
                  const SizedBox(height: 20),
                  _sectionHeader('LIVE WORKSPACE PULSE', 'Latest filesystem activity across all 49 folders', p),
                  const SizedBox(height: 10),
                  Container(
                    decoration: BoxDecoration(
                      color: p.surface,
                      borderRadius: BorderRadius.circular(15),
                      border: Border.all(color: p.border),
                    ),
                    child: Column(
                      children: recent.take(7).map((pr) {
                        final cc = p.categoryColor(pr.category);
                        final tel = telemetry[pr.folderName];
                        return InkWell(
                          onTap: () => onInspectProject(pr),
                          borderRadius: BorderRadius.circular(12),
                          child: Container(
                            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                            decoration: BoxDecoration(
                              border: Border(
                                bottom: BorderSide(
                                  color: p.border.withValues(alpha: 0.6),
                                  width: 0.7,
                                ),
                              ),
                            ),
                            child: Row(
                              children: [
                                Container(
                                  width: 8,
                                  height: 8,
                                  decoration: BoxDecoration(color: cc, shape: BoxShape.circle),
                                ),
                                const SizedBox(width: 11),
                                Expanded(
                                  child: Column(
                                    crossAxisAlignment: CrossAxisAlignment.start,
                                    children: [
                                      Text(
                                        pr.displayName,
                                        style: TextStyle(
                                          fontSize: 12.5,
                                          fontWeight: FontWeight.w700,
                                          color: p.textPrimary,
                                        ),
                                        overflow: TextOverflow.ellipsis,
                                      ),
                                      Text(
                                        '${pr.folderName}/ · ${pr.fileCount} files · ${pr.subcategory}',
                                        style: TextStyle(fontSize: 11, color: p.textMuted),
                                        overflow: TextOverflow.ellipsis,
                                      ),
                                    ],
                                  ),
                                ),
                                if (tel?.hasLiveService == true) ...[
                                  LabBadge(
                                    label: 'LIVE :${tel!.livePort}',
                                    color: p.emerald,
                                    pulsingDot: true,
                                  ),
                                  const SizedBox(width: 8),
                                ],
                                Text(
                                  WorkspaceTelemetryService.formatRelativeTime(pr.lastModified),
                                  style: TextStyle(
                                    fontSize: 11,
                                    fontFamily: 'monospace',
                                    color: p.textSecondary,
                                  ),
                                ),
                                const SizedBox(width: 6),
                                Icon(AppIcons.chevronRight, size: 15, color: p.textMuted),
                              ],
                            ),
                          ),
                        );
                      }).toList(),
                    ),
                  ),
                ],
              );

              final rightCol = Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  _sectionHeader('ECOSYSTEM DISTRIBUTION', 'Click any slice to filter Mirror', p),
                  const SizedBox(height: 10),
                  Container(
                    padding: const EdgeInsets.all(18),
                    decoration: BoxDecoration(
                      color: p.surface,
                      borderRadius: BorderRadius.circular(15),
                      border: Border.all(color: p.border),
                    ),
                    child: Column(
                      children: [
                        SizedBox(
                          height: 158,
                          child: Center(
                            child: SizedBox(
                              width: 146,
                              height: 146,
                              child: Stack(
                                alignment: Alignment.center,
                                children: [
                                  CustomPaint(
                                    size: const Size(146, 146),
                                    painter: _CategoryDonutPainter(
                                      segments: catEntries
                                          .map((e) => (e.value, p.categoryColor(e.key)))
                                          .toList(),
                                      trackColor: p.border,
                                    ),
                                  ),
                                  Column(
                                    mainAxisSize: MainAxisSize.min,
                                    children: [
                                      Text(
                                        '${projects.length}',
                                        style: TextStyle(
                                          fontSize: 26,
                                          fontWeight: FontWeight.w900,
                                          color: p.textPrimary,
                                          letterSpacing: -0.8,
                                        ),
                                      ),
                                      Text(
                                        'PROJECTS',
                                        style: TextStyle(
                                          fontSize: 9.5,
                                          fontWeight: FontWeight.w800,
                                          letterSpacing: 1.0,
                                          color: p.textMuted,
                                        ),
                                      ),
                                    ],
                                  ),
                                ],
                              ),
                            ),
                          ),
                        ),
                        const SizedBox(height: 14),
                        ...catEntries.map((e) {
                          final col = p.categoryColor(e.key);
                          final share = projects.isEmpty
                              ? 0
                              : ((e.value / projects.length) * 100).round();
                          return InkWell(
                            onTap: () => onFilterCategoryInMirror(e.key),
                            borderRadius: BorderRadius.circular(8),
                            child: Padding(
                              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),
                              child: Row(
                                children: [
                                  Container(
                                    width: 10,
                                    height: 10,
                                    decoration: BoxDecoration(
                                      color: col,
                                      borderRadius: BorderRadius.circular(3),
                                    ),
                                  ),
                                  const SizedBox(width: 9),
                                  Expanded(
                                    child: Text(
                                      e.key,
                                      style: TextStyle(
                                        fontSize: 12,
                                        fontWeight: FontWeight.w600,
                                        color: p.textPrimary,
                                      ),
                                    ),
                                  ),
                                  Text(
                                    '${e.value} ($share%)',
                                    style: TextStyle(
                                      fontSize: 11,
                                      fontFamily: 'monospace',
                                      color: p.textSecondary,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          );
                        }),
                      ],
                    ),
                  ),

                  const SizedBox(height: 20),

                  _sectionHeader('MANIFEST HEALTH', 'Grounded memory protocol coverage', p),
                  const SizedBox(height: 10),
                  Container(
                    padding: const EdgeInsets.all(16),
                    decoration: BoxDecoration(
                      color: p.surface,
                      borderRadius: BorderRadius.circular(15),
                      border: Border.all(color: p.border),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(
                              '${withManifest.length} / ${projects.length} Structured',
                              style: TextStyle(
                                fontSize: 13.5,
                                fontWeight: FontWeight.w700,
                                color: p.textPrimary,
                              ),
                            ),
                            LabBadge(
                              label: missingManifest.isEmpty
                                  ? '100% HEALTHY'
                                  : '${missingManifest.length} MISSING',
                              color: missingManifest.isEmpty ? p.emerald : p.amber,
                            ),
                          ],
                        ),
                        const SizedBox(height: 10),
                        ClipRRect(
                          borderRadius: BorderRadius.circular(6),
                          child: LinearProgressIndicator(
                            value: projects.isEmpty ? 1 : withManifest.length / projects.length,
                            minHeight: 7,
                            backgroundColor: p.border,
                            valueColor: AlwaysStoppedAnimation(p.emerald),
                          ),
                        ),
                        if (missingManifest.isNotEmpty) ...[
                          const SizedBox(height: 14),
                          Text(
                            'Unindexed Folders — 1-click scaffold:',
                            style: TextStyle(fontSize: 11, color: p.textMuted),
                          ),
                          const SizedBox(height: 8),
                          ...missingManifest.take(5).map((pr) {
                            return Padding(
                              padding: const EdgeInsets.only(bottom: 6),
                              child: Row(
                                children: [
                                  Icon(AppIcons.warning, size: 14, color: p.amber),
                                  const SizedBox(width: 8),
                                  Expanded(
                                    child: Text(
                                      '${pr.folderName}/',
                                      style: TextStyle(
                                        fontSize: 12,
                                        fontFamily: 'monospace',
                                        color: p.textSecondary,
                                      ),
                                      overflow: TextOverflow.ellipsis,
                                    ),
                                  ),
                                  TextButton(
                                    onPressed: () async {
                                      await WorkspaceMirrorService.instance
                                          .updateProjectManifest(pr);
                                      RagIndexService.instance.rebuildFromProjects(
                                        WorkspaceMirrorService.instance.projects.value,
                                      );
                                      onToast('Scaffolded .gnresearch.json for ${pr.folderName}');
                                    },
                                    style: TextButton.styleFrom(
                                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                                      minimumSize: Size.zero,
                                      tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                                    ),
                                    child: Text(
                                      '+ Manifest',
                                      style: TextStyle(
                                        fontSize: 11,
                                        fontWeight: FontWeight.w700,
                                        color: p.sky,
                                      ),
                                    ),
                                  ),
                                ],
                              ),
                            );
                          }),
                        ],
                      ],
                    ),
                  ),
                ],
              );

              if (wide) {
                return Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Expanded(flex: 6, child: leftCol),
                    const SizedBox(width: 18),
                    Expanded(flex: 4, child: rightCol),
                  ],
                );
              }
              return Column(
                children: [
                  leftCol,
                  const SizedBox(height: 20),
                  rightCol,
                ],
              );
            },
          ),
        ],
      ),
    );
  }

  Widget _continueCard(WorkspaceProject pr, ProjectTelemetry? tel, LabPalette p) {
    final accent = p.categoryColor(pr.category);
    return InkWell(
      onTap: () => onInspectProject(pr),
      borderRadius: BorderRadius.circular(15),
      child: Container(
        padding: const EdgeInsets.all(15),
        decoration: BoxDecoration(
          color: p.surface,
          borderRadius: BorderRadius.circular(15),
          border: Border.all(color: p.border),
          gradient: LinearGradient(
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
            colors: [
              accent.withValues(alpha: p.isDark ? 0.08 : 0.04),
              p.surface,
            ],
            stops: const [0.0, 0.4],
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
                          fontSize: 13.5,
                          fontWeight: FontWeight.w800,
                          color: p.textPrimary,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        '${pr.folderName}/ · ${WorkspaceTelemetryService.formatRelativeTime(pr.lastModified)}',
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
                CompletionArc(percent: pr.completionPct, color: accent, size: 38, strokeWidth: 3.2),
              ],
            ),
            const SizedBox(height: 8),
            Expanded(
              child: Text(
                pr.summary,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(fontSize: 11.8, color: p.textSecondary, height: 1.4),
              ),
            ),
            Row(
              children: [
                if (tel?.hasLiveService == true) ...[
                  LabBadge(label: ':${tel!.livePort}', color: p.emerald, pulsingDot: true),
                  const SizedBox(width: 6),
                ] else ...[
                  LabBadge(label: pr.status.toUpperCase(), color: p.statusColor(pr.status)),
                  const SizedBox(width: 6),
                ],
                const Spacer(),
                if (pr.launchCmd.isNotEmpty)
                  _miniAction(AppIcons.play, 'Launch', p.emerald, () async {
                    final ok = await WorkspaceMirrorService.instance.runLaunchCommand(pr);
                    onToast(ok ? 'Launched ${pr.displayName}' : 'Launch failed');
                  }),
                _miniAction(AppIcons.terminal, 'Terminal', p.textSecondary, () {
                  WorkspaceMirrorService.instance.openInTerminal(pr.dirPath);
                }),
                _miniAction(AppIcons.chat, 'Ask AI', p.sky, () => onAskAiAboutProject(pr)),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _miniAction(IconData icon, String tip, Color color, VoidCallback onTap) {
    final p = AppTheme.palette;
    return Tooltip(
      message: tip,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(7),
        child: Container(
          margin: const EdgeInsets.only(left: 5),
          padding: const EdgeInsets.all(6),
          decoration: BoxDecoration(
            color: p.surfaceElevated,
            borderRadius: BorderRadius.circular(7),
            border: Border.all(color: p.border),
          ),
          child: Icon(icon, size: 13.5, color: color),
        ),
      ),
    );
  }

  Widget _kpiTile(String title, String value, String sub, Color accent, IconData icon) {
    final p = AppTheme.palette;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 13),
      decoration: BoxDecoration(
        color: p.surface,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: p.border),
      ),
      child: Row(
        children: [
          Container(
            width: 38,
            height: 38,
            decoration: BoxDecoration(
              color: accent.withValues(alpha: p.isDark ? 0.16 : 0.10),
              borderRadius: BorderRadius.circular(10),
              border: Border.all(color: accent.withValues(alpha: 0.35)),
            ),
            child: Icon(icon, size: 18, color: accent),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Text(
                  title,
                  style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: p.textMuted),
                  overflow: TextOverflow.ellipsis,
                ),
                Row(
                  crossAxisAlignment: CrossAxisAlignment.baseline,
                  textBaseline: TextBaseline.alphabetic,
                  children: [
                    Text(
                      value,
                      style: TextStyle(
                        fontSize: 20,
                        fontWeight: FontWeight.w900,
                        color: p.textPrimary,
                        letterSpacing: -0.5,
                      ),
                    ),
                    const SizedBox(width: 6),
                    Expanded(
                      child: Text(
                        sub,
                        style: TextStyle(fontSize: 10.5, color: accent, fontWeight: FontWeight.w600),
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _heroActionBtn({
    required IconData icon,
    required String label,
    required Color accent,
    required bool filled,
    required VoidCallback onTap,
  }) {
    final p = AppTheme.palette;
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(10),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 9),
        decoration: BoxDecoration(
          color: filled ? accent : accent.withValues(alpha: p.isDark ? 0.14 : 0.08),
          borderRadius: BorderRadius.circular(10),
          border: Border.all(color: accent.withValues(alpha: filled ? 1.0 : 0.45)),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, size: 15, color: filled ? Colors.white : accent),
            const SizedBox(width: 7),
            Text(
              label,
              style: TextStyle(
                fontSize: 12,
                fontWeight: FontWeight.w700,
                color: filled ? Colors.white : p.textPrimary,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _sectionHeader(String title, String subtitle, LabPalette p) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Text(
          title,
          style: TextStyle(
            fontSize: 11,
            fontWeight: FontWeight.w800,
            letterSpacing: 1.0,
            color: p.textSecondary,
          ),
        ),
        Text(
          subtitle,
          style: TextStyle(fontSize: 11, color: p.textMuted),
        ),
      ],
    );
  }
}

class _CategoryDonutPainter extends CustomPainter {
  final List<(int, Color)> segments;
  final Color trackColor;

  const _CategoryDonutPainter({required this.segments, required this.trackColor});

  @override
  void paint(Canvas canvas, Size size) {
    const stroke = 14.0;
    final rect = Offset(stroke / 2, stroke / 2) &
        Size(size.width - stroke, size.height - stroke);
    final total = segments.fold<int>(0, (s, e) => s + e.$1);
    if (total == 0) {
      canvas.drawArc(
        rect,
        0,
        math.pi * 2,
        false,
        Paint()
          ..color = trackColor
          ..style = PaintingStyle.stroke
          ..strokeWidth = stroke,
      );
      return;
    }

    double start = -math.pi / 2;
    const gap = 0.055;
    for (final (count, color) in segments) {
      if (count <= 0) continue;
      final sweep = (count / total) * (math.pi * 2) - gap;
      if (sweep <= 0.01) continue;
      canvas.drawArc(
        rect,
        start,
        sweep,
        false,
        Paint()
          ..color = color
          ..style = PaintingStyle.stroke
          ..strokeWidth = stroke
          ..strokeCap = StrokeCap.round,
      );
      start += sweep + gap;
    }
  }

  @override
  bool shouldRepaint(covariant _CategoryDonutPainter oldDelegate) => true;
}
