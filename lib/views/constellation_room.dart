import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../core/app_icons.dart';
import '../core/theme.dart';
import '../models/workspace_project.dart';
import '../services/workspace_mirror_service.dart';
import '../widgets/lab_brand_mark.dart';

class _GraphNode {
  final WorkspaceProject project;
  final Offset pos;
  final double radius;
  final Color color;
  final Set<String> tokens;

  const _GraphNode({
    required this.project,
    required this.pos,
    required this.radius,
    required this.color,
    required this.tokens,
  });
}

class _GraphEdge {
  final int a;
  final int b;
  final String sharedTag;

  const _GraphEdge(this.a, this.b, this.sharedTag);
}

/// Interactive 2D R&D Constellation Map (CustomPainter + InteractiveViewer pan/zoom).
/// Visualizes all mirrored gnresearch projects as glowing category-clustered nodes linked by shared stack.
class ConstellationRoom extends StatefulWidget {
  final ValueChanged<WorkspaceProject> onInspectProject;
  final ValueChanged<WorkspaceProject> onAskAiAboutProject;

  const ConstellationRoom({
    super.key,
    required this.onInspectProject,
    required this.onAskAiAboutProject,
  });

  @override
  State<ConstellationRoom> createState() => _ConstellationRoomState();
}

class _ConstellationRoomState extends State<ConstellationRoom> {
  static const Size _canvasSize = Size(1380, 860);

  String _highlightStack = 'All';
  int? _selectedIndex;
  int? _hoverIndex;
  final _transformCtrl = TransformationController();

  @override
  void dispose() {
    _transformCtrl.dispose();
    super.dispose();
  }

  (List<_GraphNode>, List<_GraphEdge>, List<String>) _buildGraph(
    List<WorkspaceProject> projects,
    LabPalette p,
  ) {
    final byCat = <String, List<WorkspaceProject>>{};
    final stackCounts = <String, int>{};

    for (final pr in projects) {
      byCat.putIfAbsent(pr.category, () => []).add(pr);
      for (final s in pr.effectiveStack) {
        final norm = _normalizeStack(s);
        if (norm.isNotEmpty) stackCounts[norm] = (stackCounts[norm] ?? 0) + 1;
      }
    }

    // 5 orbital cluster centers across 1380x860 canvas
    final catCenters = <String, Offset>{
      'Flagship & AI Systems': const Offset(370, 270),
      'Systems & Linux Ops': const Offset(990, 270),
      'Academic & Research': const Offset(690, 560),
      'Career & Client': const Offset(270, 620),
      'Inbox & Planned': const Offset(1090, 620),
    };

    final nodes = <_GraphNode>[];
    final sortedCats = byCat.keys.toList()..sort();

    for (int ci = 0; ci < sortedCats.length; ci++) {
      final cat = sortedCats[ci];
      final list = byCat[cat]!;
      final center = catCenters[cat] ??
          Offset(260 + (ci * 220) % 900, 260 + ((ci * 170) % 420));
      final color = p.categoryColor(cat);

      for (int i = 0; i < list.length; i++) {
        final pr = list[i];
        // Golden-angle spiral placement around cluster hub (zero node collisions!)
        final ringR = i == 0 ? 0.0 : (54.0 + 30.0 * math.sqrt(i.toDouble()));
        final angle = i * 2.39996 + (ci * 0.7);
        final pos = Offset(
          (center.dx + ringR * math.cos(angle)).clamp(70.0, _canvasSize.width - 70.0),
          (center.dy + ringR * math.sin(angle)).clamp(70.0, _canvasSize.height - 70.0),
        );
        final radius = 9.0 + (pr.completionPct / 100.0) * 8.0;
        final toks = <String>{
          for (final s in pr.effectiveStack) _normalizeStack(s),
          for (final t in pr.tags.take(4)) t.toLowerCase(),
        }..removeWhere((e) => e.isEmpty);

        nodes.add(_GraphNode(
          project: pr,
          pos: pos,
          radius: radius,
          color: color,
          tokens: toks,
        ));
      }
    }

    // Build sparse high-signal constellation bridges between projects sharing core stack
    final edges = <_GraphEdge>[];
    final coreTech = {'python', 'flutter', 'groq', 'sqlite', 'linux', 'php', 'blender', 'raspberry pi', 'esp32', 'bash'};
    for (int i = 0; i < nodes.length; i++) {
      int deg = 0;
      for (int j = i + 1; j < nodes.length; j++) {
        if (deg >= 3) break;
        final shared = nodes[i].tokens.intersection(nodes[j].tokens);
        final match = shared.firstWhere((t) => coreTech.contains(t), orElse: () => '');
        if (match.isNotEmpty) {
          edges.add(_GraphEdge(i, j, match));
          deg++;
        }
      }
    }

    final topStacks = stackCounts.entries.toList()
      ..sort((a, b) => b.value.compareTo(a.value));
    final stackPills = ['All', ...topStacks.take(8).map((e) => e.key)];
    return (nodes, edges, stackPills);
  }

  String _normalizeStack(String raw) {
    final s = raw.toLowerCase().trim();
    if (s.contains('python')) return 'python';
    if (s.contains('flutter') || s.contains('dart')) return 'flutter';
    if (s.contains('sqlite')) return 'sqlite';
    if (s.contains('groq')) return 'groq';
    if (s.contains('php')) return 'php';
    if (s.contains('blender')) return 'blender';
    if (s.contains('bash') || s.contains('shell')) return 'bash';
    if (s.contains('linux') || s.contains('systemd')) return 'linux';
    if (s.contains('raspberry')) return 'raspberry pi';
    if (s.contains('esp32')) return 'esp32';
    if (s.contains('html') || s.contains('js') || s.contains('tailwind')) return 'web';
    return s.length <= 16 ? s : '';
  }

  int? _hitTest(Offset localPos, List<_GraphNode> nodes) {
    for (int i = nodes.length - 1; i >= 0; i--) {
      if ((nodes[i].pos - localPos).distance <= nodes[i].radius + 10) {
        return i;
      }
    }
    return null;
  }

  @override
  Widget build(BuildContext context) {
    final p = AppTheme.palette;
    final projects = WorkspaceMirrorService.instance.projects.value;
    final (nodes, edges, stackPills) = _buildGraph(projects, p);
    final activeIdx = _selectedIndex != null && _selectedIndex! < nodes.length
        ? _selectedIndex
        : null;
    final focusIdx = _hoverIndex ?? activeIdx;

    // Connected neighbor indices for focus node
    final neighbors = <int>{};
    if (focusIdx != null) {
      neighbors.add(focusIdx);
      for (final e in edges) {
        if (e.a == focusIdx) neighbors.add(e.b);
        if (e.b == focusIdx) neighbors.add(e.a);
      }
    }

    return Padding(
      padding: const EdgeInsets.fromLTRB(20, 14, 20, 16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // HEADER & STACK HIGHLIGHT CHIPS
          Row(
            children: [
              Icon(AppIcons.constellation, size: 20, color: p.violet),
              const SizedBox(width: 9),
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'R&D Constellation Map',
                    style: TextStyle(
                      fontSize: 19,
                      fontWeight: FontWeight.w800,
                      letterSpacing: -0.4,
                      color: p.textPrimary,
                    ),
                  ),
                  Text(
                    '${nodes.length} mirrored projects · ${edges.length} shared-stack bridges — drag to pan, scroll to zoom, click any node',
                    style: TextStyle(fontSize: 11.5, color: p.textMuted),
                  ),
                ],
              ),
              const Spacer(),
              OutlinedButton.icon(
                onPressed: () {
                  _transformCtrl.value = Matrix4.identity();
                  setState(() {
                    _highlightStack = 'All';
                    _selectedIndex = null;
                  });
                },
                icon: Icon(AppIcons.rotateCcw, size: 14, color: p.textSecondary),
                label: Text('Reset View', style: TextStyle(fontSize: 11.5, color: p.textPrimary)),
                style: OutlinedButton.styleFrom(side: BorderSide(color: p.borderStrong)),
              ),
            ],
          ),

          const SizedBox(height: 10),

          // STACK FILTER PILLS
          Wrap(
            spacing: 6,
            runSpacing: 6,
            children: stackPills.map((st) {
              final active = _highlightStack == st;
              return InkWell(
                onTap: () => setState(() => _highlightStack = st),
                borderRadius: BorderRadius.circular(999),
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 5),
                  decoration: BoxDecoration(
                    color: active ? p.violet.withValues(alpha: 0.20) : p.surface,
                    borderRadius: BorderRadius.circular(999),
                    border: Border.all(color: active ? p.violet : p.border),
                  ),
                  child: Text(
                    st == 'All' ? 'All Bridges' : '#$st',
                    style: TextStyle(
                      fontSize: 11,
                      fontFamily: st == 'All' ? null : 'monospace',
                      fontWeight: active ? FontWeight.w800 : FontWeight.w600,
                      color: active ? p.violet : p.textSecondary,
                    ),
                  ),
                ),
              );
            }).toList(),
          ),

          const SizedBox(height: 12),

          // INTERACTIVE CONSTELLATION CANVAS
          Expanded(
            child: Container(
              decoration: BoxDecoration(
                color: p.bgDeep,
                borderRadius: BorderRadius.circular(16),
                border: Border.all(color: p.border),
              ),
              clipBehavior: Clip.antiAlias,
              child: Stack(
                children: [
                  InteractiveViewer(
                    transformationController: _transformCtrl,
                    minScale: 0.55,
                    maxScale: 2.6,
                    boundaryMargin: const EdgeInsets.all(220),
                    constrained: false,
                    child: MouseRegion(
                      onHover: (ev) {
                        final hit = _hitTest(ev.localPosition, nodes);
                        if (hit != _hoverIndex) setState(() => _hoverIndex = hit);
                      },
                      onExit: (_) => setState(() => _hoverIndex = null),
                      child: GestureDetector(
                        onTapDown: (d) {
                          final hit = _hitTest(d.localPosition, nodes);
                          setState(() => _selectedIndex = hit);
                        },
                        child: SizedBox(
                          width: _canvasSize.width,
                          height: _canvasSize.height,
                          child: CustomPaint(
                            painter: _ConstellationPainter(
                              nodes: nodes,
                              edges: edges,
                              palette: p,
                              highlightStack: _highlightStack,
                              focusIndex: focusIdx,
                              neighbors: neighbors,
                            ),
                          ),
                        ),
                      ),
                    ),
                  ),

                  // TOP-LEFT LEGEND
                  Positioned(
                    left: 14,
                    top: 14,
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                      decoration: BoxDecoration(
                        color: p.surface.withValues(alpha: 0.90),
                        borderRadius: BorderRadius.circular(10),
                        border: Border.all(color: p.border),
                      ),
                      child: Wrap(
                        spacing: 12,
                        children: [
                          _legendDot('Flagship & AI', p.emerald, p),
                          _legendDot('Systems & Ops', p.sky, p),
                          _legendDot('Academic', p.violet, p),
                          _legendDot('Career & Client', p.amber, p),
                          _legendDot('Inbox', p.rose, p),
                        ],
                      ),
                    ),
                  ),

                  // FLOATING SELECTED NODE DOSSIER CARD
                  if (activeIdx != null)
                    Positioned(
                      right: 16,
                      bottom: 16,
                      child: _floatingNodeCard(nodes[activeIdx], neighbors.length - 1, p),
                    ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _legendDot(String label, Color color, LabPalette p) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Container(width: 8, height: 8, decoration: BoxDecoration(color: color, shape: BoxShape.circle)),
        const SizedBox(width: 5),
        Text(label, style: TextStyle(fontSize: 10.5, fontWeight: FontWeight.w600, color: p.textSecondary)),
      ],
    );
  }

  Widget _floatingNodeCard(_GraphNode node, int linksCount, LabPalette p) {
    final pr = node.project;
    return Container(
      width: 340,
      padding: const EdgeInsets.all(15),
      decoration: BoxDecoration(
        color: p.surface.withValues(alpha: 0.96),
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: node.color.withValues(alpha: 0.65), width: 1.3),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.45),
            blurRadius: 24,
            offset: const Offset(0, 10),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisSize: MainAxisSize.min,
        children: [
          Row(
            children: [
              CompletionArc(percent: pr.completionPct, color: node.color, size: 38, strokeWidth: 3.2),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      pr.displayName,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(fontSize: 13.5, fontWeight: FontWeight.w800, color: p.textPrimary),
                    ),
                    Text(
                      '${pr.folderName}/ · $linksCount stack link${linksCount == 1 ? "" : "s"}',
                      style: TextStyle(fontSize: 10.5, fontFamily: 'monospace', color: p.textMuted),
                    ),
                  ],
                ),
              ),
              IconButton(
                onPressed: () => setState(() => _selectedIndex = null),
                icon: Icon(AppIcons.close, size: 15, color: p.textMuted),
                visualDensity: VisualDensity.compact,
              ),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            pr.summary,
            maxLines: 3,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(fontSize: 11.8, color: p.textSecondary, height: 1.4),
          ),
          const SizedBox(height: 11),
          Row(
            children: [
              Expanded(
                child: ElevatedButton.icon(
                  onPressed: () => widget.onInspectProject(pr),
                  icon: const Icon(AppIcons.mirror, size: 13.5),
                  label: const Text('Inspect Dossier', style: TextStyle(fontSize: 11.5)),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: node.color,
                    foregroundColor: Colors.white,
                    padding: const EdgeInsets.symmetric(vertical: 8),
                  ),
                ),
              ),
              const SizedBox(width: 7),
              OutlinedButton.icon(
                onPressed: () => widget.onAskAiAboutProject(pr),
                icon: Icon(AppIcons.chat, size: 13.5, color: p.sky),
                label: Text('Ask AI', style: TextStyle(fontSize: 11.5, color: p.sky)),
                style: OutlinedButton.styleFrom(side: BorderSide(color: p.sky.withValues(alpha: 0.5))),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _ConstellationPainter extends CustomPainter {
  final List<_GraphNode> nodes;
  final List<_GraphEdge> edges;
  final LabPalette palette;
  final String highlightStack;
  final int? focusIndex;
  final Set<int> neighbors;

  const _ConstellationPainter({
    required this.nodes,
    required this.edges,
    required this.palette,
    required this.highlightStack,
    required this.focusIndex,
    required this.neighbors,
  });

  @override
  void paint(Canvas canvas, Size size) {
    // Subtle blueprint coordinate grid
    final gridPaint = Paint()
      ..color = palette.border.withValues(alpha: palette.isDark ? 0.25 : 0.35)
      ..strokeWidth = 0.7;
    for (double x = 0; x < size.width; x += 60) {
      canvas.drawLine(Offset(x, 0), Offset(x, size.height), gridPaint);
    }
    for (double y = 0; y < size.height; y += 60) {
      canvas.drawLine(Offset(0, y), Offset(size.width, y), gridPaint);
    }

    // Draw constellation edges
    for (final e in edges) {
      final na = nodes[e.a];
      final nb = nodes[e.b];
      final matchesStack = highlightStack == 'All' || e.sharedTag == highlightStack;
      final isFocusedEdge =
          focusIndex != null && (e.a == focusIndex || e.b == focusIndex);
      final alpha = isFocusedEdge
          ? 0.72
          : (matchesStack
              ? (focusIndex == null ? (highlightStack == 'All' ? 0.16 : 0.45) : 0.06)
              : 0.03);
      final paint = Paint()
        ..color = (isFocusedEdge ? na.color : palette.accentPrimary)
            .withValues(alpha: alpha)
        ..strokeWidth = isFocusedEdge ? 1.8 : 1.0
        ..style = PaintingStyle.stroke;

      final mid = Offset((na.pos.dx + nb.pos.dx) / 2, (na.pos.dy + nb.pos.dy) / 2 - 18);
      final path = Path()
        ..moveTo(na.pos.dx, na.pos.dy)
        ..quadraticBezierTo(mid.dx, mid.dy, nb.pos.dx, nb.pos.dy);
      canvas.drawPath(path, paint);
    }

    // Draw nodes & crisp labels
    for (int i = 0; i < nodes.length; i++) {
      final n = nodes[i];
      final stackMatch = highlightStack == 'All' || n.tokens.contains(highlightStack);
      final focusMatch = focusIndex == null || neighbors.contains(i);
      final bright = stackMatch && focusMatch;
      final isExactFocus = focusIndex == i;

      // Ambient radial halo
      if (bright) {
        canvas.drawCircle(
          n.pos,
          n.radius + (isExactFocus ? 14 : 6),
          Paint()
            ..color = n.color.withValues(alpha: isExactFocus ? 0.28 : 0.12)
            ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 8),
        );
      }

      // Core node circle
      canvas.drawCircle(
        n.pos,
        n.radius,
        Paint()..color = n.color.withValues(alpha: bright ? 0.92 : 0.18),
      );
      canvas.drawCircle(
        n.pos,
        n.radius,
        Paint()
          ..color = (isExactFocus ? Colors.white : palette.bgDeep)
              .withValues(alpha: bright ? 0.85 : 0.2)
          ..style = PaintingStyle.stroke
          ..strokeWidth = isExactFocus ? 2.2 : 1.2,
      );

      // Node label
      if (bright || nodes.length <= 35) {
        final label = n.project.folderName.length > 20
            ? '${n.project.folderName.substring(0, 19)}…'
            : n.project.folderName;
        final tp = TextPainter(
          text: TextSpan(
            text: label,
            style: TextStyle(
              fontSize: isExactFocus ? 11.5 : 10,
              fontWeight: isExactFocus ? FontWeight.w800 : FontWeight.w600,
              color: palette.textPrimary.withValues(alpha: bright ? 0.90 : 0.22),
            ),
          ),
          textDirection: TextDirection.ltr,
        )..layout();
        tp.paint(canvas, Offset(n.pos.dx - tp.width / 2, n.pos.dy + n.radius + 4));
      }
    }
  }

  @override
  bool shouldRepaint(covariant _ConstellationPainter old) => true;
}
