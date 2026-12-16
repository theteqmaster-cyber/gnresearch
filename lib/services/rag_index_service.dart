import 'dart:io';
import 'dart:math' as math;
import 'package:flutter/foundation.dart';
import 'package:path/path.dart' as p;
import '../models/workspace_project.dart';
import 'workspace_mirror_service.dart';

/// Direct Dart port of mRead's BM25 chunking & grounded retrieval engine.
/// Indexes every project's .gnresearch.json + key markdown docs in <150ms.
class RagIndexService {
  static final RagIndexService instance = RagIndexService._internal();
  RagIndexService._internal();

  static const Set<String> _stopwords = {
    'the', 'and', 'for', 'that', 'this', 'with', 'from', 'are', 'was', 'were',
    'have', 'has', 'had', 'not', 'but', 'what', 'when', 'where', 'which', 'who',
    'how', 'why', 'can', 'will', 'would', 'could', 'should', 'into', 'about',
    'also', 'been', 'being', 'their', 'there', 'these', 'those', 'them', 'they',
    'your', 'you', 'our', 'out', 'all', 'any', 'each', 'more', 'most', 'other',
    'such', 'only', 'than', 'then', 'use', 'used', 'using', 'one', 'two', 'may',
    'its', 'it', 'between', 'through', 'over', 'under', 'within', 'file', 'data',
    'project', 'folder',
  };

  static const Set<String> _indexableExts = {'.md', '.markdown', '.txt'};

  final ValueNotifier<int> chunkCount = ValueNotifier(0);
  final ValueNotifier<int> indexedDocCount = ValueNotifier(0);

  List<RagChunk> _chunks = [];
  Map<String, int> _docFreq = {};
  double _avgDocLen = 1.0;

  List<RagChunk> get chunks => _chunks;

  /// Rebuild BM25 index from live mirrored workspace projects.
  void rebuildFromProjects(List<WorkspaceProject> projects) {
    final newChunks = <RagChunk>[];
    int docsCount = 0;

    for (final proj in projects) {
      // 1. Always index structured executive summary (from .gnresearch.json or Layer-1 mirror)
      final manifestText = _formatProjectManifestChunk(proj);
      final manifestPath = proj.hasManifest
          ? p.join(proj.dirPath, '.gnresearch.json')
          : proj.dirPath;
      newChunks.add(_buildChunk(
        chunkId: '${proj.folderName}::manifest#0',
        projectFolder: proj.folderName,
        projectName: proj.displayName,
        category: proj.category,
        sourceFile: proj.hasManifest ? '.gnresearch.json' : '(live folder scan)',
        fullPath: manifestPath,
        isManifest: true,
        text: manifestText,
      ));
      docsCount++;

      // 2. Index top markdown/text docs inside the project (max 6 docs, <= 60KB each)
      int mdCount = 0;
      for (final doc in proj.keyDocs) {
        if (mdCount >= 6) break;
        if (!_indexableExts.contains(doc.extension)) continue;
        if (doc.sizeBytes <= 20 || doc.sizeBytes > 120 * 1024) continue;
        try {
          var raw = File(doc.fullPath).readAsStringSync();
          if (raw.length > 48000) raw = raw.substring(0, 48000);
          final parts = _chunkParagraphs(raw, targetChars: 1300, overlap: 160);
          for (int i = 0; i < parts.length && i < 12; i++) {
            newChunks.add(_buildChunk(
              chunkId: '${proj.folderName}::${doc.relativePath}#$i',
              projectFolder: proj.folderName,
              projectName: proj.displayName,
              category: proj.category,
              sourceFile: doc.relativePath,
              fullPath: doc.fullPath,
              isManifest: false,
              text: parts[i],
            ));
          }
          if (parts.isNotEmpty) {
            docsCount++;
            mdCount++;
          }
        } catch (_) {}
      }
    }

    // Compute BM25 IDF statistics
    final df = <String, int>{};
    int totalTokens = 0;
    for (final ch in newChunks) {
      totalTokens += ch.tokenLength;
      for (final term in ch.termFreqs.keys) {
        df[term] = (df[term] ?? 0) + 1;
      }
    }

    _chunks = newChunks;
    _docFreq = df;
    _avgDocLen = newChunks.isEmpty ? 1.0 : (totalTokens / newChunks.length);
    chunkCount.value = newChunks.length;
    indexedDocCount.value = docsCount;
  }

  String _formatProjectManifestChunk(WorkspaceProject pr) {
    final buf = StringBuffer();
    buf.writeln('Project: ${pr.displayName} (folder: ${pr.folderName})');
    buf.writeln('Category: ${pr.category} > ${pr.subcategory}');
    buf.writeln('Status: ${pr.status} (${pr.completionPct}% complete) | Files: ${pr.fileCount} | Subfolders: ${pr.totalSubfolders}');
    if (pr.summary.isNotEmpty) buf.writeln('Summary: ${pr.summary}');
    if (pr.problem.isNotEmpty) buf.writeln('Problem: ${pr.problem}');
    if (pr.solution.isNotEmpty) buf.writeln('Solution: ${pr.solution}');
    if (pr.effectiveStack.isNotEmpty) buf.writeln('Tech Stack: ${pr.effectiveStack.join(", ")}');
    if (pr.impact.isNotEmpty) buf.writeln('Impact: ${pr.impact}');
    if (pr.keyFiles.isNotEmpty) buf.writeln('Key Files: ${pr.keyFiles.join(", ")}');
    if (pr.launchCmd.isNotEmpty) buf.writeln('Launch Command: ${pr.launchCmd}');
    if (pr.nextSteps.isNotEmpty) buf.writeln('Next Steps: ${pr.nextSteps.join("; ")}');
    if (pr.subfolders.isNotEmpty) {
      buf.writeln('Subfolders: ${pr.subfolders.map((s) => s.name).join(", ")}');
    }
    if (pr.tags.isNotEmpty) buf.writeln('Tags: ${pr.tags.join(", ")}');
    return buf.toString().trim();
  }

  RagChunk _buildChunk({
    required String chunkId,
    required String projectFolder,
    required String projectName,
    required String category,
    required String sourceFile,
    required String fullPath,
    required bool isManifest,
    required String text,
  }) {
    final tokens = tokenize('$projectFolder $projectName $category $text');
    final tf = <String, int>{};
    for (final t in tokens) {
      tf[t] = (tf[t] ?? 0) + 1;
    }
    return RagChunk(
      chunkId: chunkId,
      projectFolder: projectFolder,
      projectName: projectName,
      category: category,
      sourceFile: sourceFile,
      fullPath: fullPath,
      isManifest: isManifest,
      text: text,
      termFreqs: tf,
      tokenLength: tokens.length,
    );
  }

  List<String> tokenize(String raw) {
    final matches = RegExp(r'[a-zA-Z0-9][a-zA-Z0-9_-]{1,28}').allMatches(raw.toLowerCase());
    final out = <String>[];
    for (final m in matches) {
      final tok = m.group(0)!;
      if (_stopwords.contains(tok)) continue;
      out.add(tok);
    }
    return out;
  }

  List<String> _chunkParagraphs(String text, {int targetChars = 1300, int overlap = 160}) {
    final clean = text.replaceAll('\r\n', '\n').trim();
    if (clean.isEmpty) return [];
    final paras = clean.split(RegExp(r'\n{2,}')).map((e) => e.trim()).where((e) => e.isNotEmpty);
    final chunks = <String>[];
    var buf = '';

    void push(String b) {
      final t = b.trim();
      if (t.length >= 30) chunks.add(t);
    }

    for (final para in paras) {
      if (para.length > (targetChars * 1.35)) {
        if (buf.isNotEmpty) {
          push(buf);
          buf = '';
        }
        int start = 0;
        while (start < para.length) {
          int end = math.min(para.length, start + targetChars);
          if (end < para.length) {
            final sp = para.lastIndexOf(' ', end);
            if (sp > start + 200) end = sp;
          }
          push(para.substring(start, end));
          if (end >= para.length) break;
          start = math.max(start + 100, end - overlap);
        }
        continue;
      }

      if (buf.length + para.length + 2 <= targetChars) {
        buf = buf.isEmpty ? para : '$buf\n\n$para';
      } else {
        push(buf);
        final tail = (overlap > 0 && buf.length > overlap)
            ? buf.substring(buf.length - overlap)
            : '';
        buf = tail.isEmpty ? para : '$tail\n\n$para';
      }
    }
    if (buf.isNotEmpty) push(buf);
    return chunks;
  }

  /// BM25 retrieval (k1=1.5, b=0.75) with pinned-project boosting & manifest priority.
  List<(RagChunk, double)> retrieve({
    required String query,
    List<String> pinnedFolders = const [],
    int topK = 8,
  }) {
    if (_chunks.isEmpty) {
      rebuildFromProjects(WorkspaceMirrorService.instance.projects.value);
    }
    if (_chunks.isEmpty) return [];

    final qTokens = tokenize(query);
    final pinnedSet = pinnedFolders.map((e) => e.toLowerCase()).toSet();
    final n = _chunks.length;
    const k1 = 1.5;
    const b = 0.75;

    final scored = <(RagChunk, double)>[];

    for (final ch in _chunks) {
      final isPinned = pinnedSet.contains(ch.projectFolder.toLowerCase());
      // If user explicitly pinned projects, strictly prioritize/scope to pinned projects
      if (pinnedSet.isNotEmpty && !isPinned) continue;

      double score = 0.0;
      for (final term in qTokens) {
        final tf = ch.termFreqs[term] ?? 0;
        if (tf == 0) continue;
        final df = _docFreq[term] ?? 1;
        final idf = math.log(((n - df + 0.5) / (df + 0.5)) + 1.0);
        final denom = tf + k1 * (1.0 - b + b * (ch.tokenLength / _avgDocLen));
        score += idf * ((tf * (k1 + 1.0)) / denom);
      }

      // Direct project folder/name substring bonus (handles "tv cast" -> "tv casty")
      final qLow = query.toLowerCase();
      if (qLow.contains(ch.projectFolder.toLowerCase()) ||
          qLow.contains(ch.projectName.toLowerCase())) {
        score += ch.isManifest ? 5.0 : 2.2;
      }

      // High-value structured .gnresearch.json manifest boost
      if (ch.isManifest && score > 0) {
        score *= 1.45;
      }

      // When pinned and query is broad ("plan next step" / "summarize"), include manifest even if low lexical overlap
      if (isPinned && ch.isManifest) {
        score += 2.5;
      }

      if (score > 0.05) {
        scored.add((ch, score));
      }
    }

    scored.sort((a, b) => b.$2.compareTo(a.$2));

    // If query is broad (e.g. "plan my next big project across everything"), ensure top manifests are present
    if (scored.length < 4 && pinnedSet.isEmpty) {
      final seenIds = scored.map((e) => e.$1.chunkId).toSet();
      for (final ch in _chunks.where((c) => c.isManifest)) {
        if (!seenIds.contains(ch.chunkId)) {
          scored.add((ch, 0.25));
          if (scored.length >= topK) break;
        }
      }
    }

    // Cap per-project chunks to avoid one massive README drowning out other projects
    final perProject = <String, int>{};
    final maxPerProj = pinnedSet.length == 1 ? 5 : 3;
    final selected = <(RagChunk, double)>[];
    for (final item in scored) {
      final folder = item.$1.projectFolder;
      final cnt = perProject[folder] ?? 0;
      if (cnt >= maxPerProj) continue;
      perProject[folder] = cnt + 1;
      selected.add(item);
      if (selected.length >= topK) break;
    }

    return selected;
  }

  /// Compact 1-line-per-project executive catalog injected so AI always knows ALL projects in gnresearch.
  String buildCompactCatalogOverview(List<WorkspaceProject> projects) {
    final buf = StringBuffer();
    buf.writeln('GNRESEARCH WORKSPACE CATALOG (${projects.length} live folders):');
    for (final pr in projects) {
      final stack = pr.effectiveStack.take(4).join(', ');
      final shortSum = pr.summary.length > 120
          ? '${pr.summary.substring(0, 120)}...'
          : pr.summary;
      buf.writeln(
          '- [${pr.folderName}] "${pr.displayName}" | ${pr.category} > ${pr.subcategory} | ${pr.status} (${pr.completionPct}%) | Stack: $stack | $shortSum');
    }
    return buf.toString();
  }
}

