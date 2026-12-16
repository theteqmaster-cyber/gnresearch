// Data models for gnresearch v2: Live Workspace Mirror, mRead-style RAG, and QLinker.

class SubfolderNode {
  final String name;
  final String path;
  final int directFileCount;
  final List<String> childFolders;

  const SubfolderNode({
    required this.name,
    required this.path,
    required this.directFileCount,
    this.childFolders = const [],
  });
}

class WorkspaceDocRef {
  final String name;
  final String relativePath;
  final String fullPath;
  final String extension;
  final int sizeBytes;
  final DateTime modifiedAt;

  const WorkspaceDocRef({
    required this.name,
    required this.relativePath,
    required this.fullPath,
    required this.extension,
    required this.sizeBytes,
    required this.modifiedAt,
  });
}

/// Real-time mirror representation of a top-level project directory inside ~/Desktop/gnresearch.
/// Combines Layer 1 (live filesystem scan) with Layer 2 (.gnresearch.json agent manifest).
class WorkspaceProject {
  final String folderName;
  final String dirPath;
  final bool hasManifest;
  final bool isEmptyStub;
  final DateTime lastModified;
  final int fileCount;
  final int totalSubfolders;
  final List<SubfolderNode> subfolders;
  final List<WorkspaceDocRef> keyDocs;
  final List<String> detectedStack;

  // Enriched manifest fields (or smart fallback defaults when hasManifest == false)
  final String displayName;
  final String category;
  final String subcategory;
  final String status; // active, completed, paused, planned, archived
  final int completionPct;
  final String summary;
  final String problem;
  final String solution;
  final List<String> stack;
  final String impact;
  final List<String> keyFiles;
  final String launchCmd;
  final List<String> nextSteps;
  final List<String> tags;
  final String manifestUpdatedAt;

  const WorkspaceProject({
    required this.folderName,
    required this.dirPath,
    required this.hasManifest,
    required this.isEmptyStub,
    required this.lastModified,
    required this.fileCount,
    required this.totalSubfolders,
    required this.subfolders,
    required this.keyDocs,
    required this.detectedStack,
    required this.displayName,
    required this.category,
    required this.subcategory,
    required this.status,
    required this.completionPct,
    required this.summary,
    required this.problem,
    required this.solution,
    required this.stack,
    required this.impact,
    required this.keyFiles,
    required this.launchCmd,
    required this.nextSteps,
    required this.tags,
    required this.manifestUpdatedAt,
  });

  List<String> get effectiveStack =>
      stack.isNotEmpty ? stack : detectedStack;

  String get searchableHaystack {
    return [
      folderName,
      displayName,
      category,
      subcategory,
      status,
      summary,
      problem,
      solution,
      impact,
      ...effectiveStack,
      ...tags,
      ...subfolders.map((s) => s.name),
      ...keyFiles,
    ].join(' ').toLowerCase();
  }
}

/// BM25 RAG chunk indexed from .gnresearch.json manifests and project markdown docs.
class RagChunk {
  final String chunkId;
  final String projectFolder;
  final String projectName;
  final String category;
  final String sourceFile;
  final String fullPath;
  final bool isManifest;
  final String text;
  final Map<String, int> termFreqs;
  final int tokenLength;

  const RagChunk({
    required this.chunkId,
    required this.projectFolder,
    required this.projectName,
    required this.category,
    required this.sourceFile,
    required this.fullPath,
    required this.isManifest,
    required this.text,
    required this.termFreqs,
    required this.tokenLength,
  });
}

class GroundedCitation {
  final String projectFolder;
  final String projectName;
  final String sourceFile;
  final String fullPath;
  final double score;
  final String excerpt;

  const GroundedCitation({
    required this.projectFolder,
    required this.projectName,
    required this.sourceFile,
    required this.fullPath,
    required this.score,
    required this.excerpt,
  });

  Map<String, dynamic> toMap() => {
        'project_folder': projectFolder,
        'project_name': projectName,
        'source_file': sourceFile,
        'full_path': fullPath,
        'score': score,
        'excerpt': excerpt,
      };

  factory GroundedCitation.fromMap(Map<String, dynamic> m) => GroundedCitation(
        projectFolder: (m['project_folder'] ?? '').toString(),
        projectName: (m['project_name'] ?? '').toString(),
        sourceFile: (m['source_file'] ?? '').toString(),
        fullPath: (m['full_path'] ?? '').toString(),
        score: (m['score'] is num) ? (m['score'] as num).toDouble() : 0.0,
        excerpt: (m['excerpt'] ?? '').toString(),
      );
}

class GroundedMessage {
  final String id;
  final String sessionId;
  final String role; // 'user' | 'assistant'
  final String content;
  final List<GroundedCitation> citations;
  final String model;
  final DateTime createdAt;

  const GroundedMessage({
    required this.id,
    required this.sessionId,
    required this.role,
    required this.content,
    this.citations = const [],
    this.model = '',
    required this.createdAt,
  });

  GroundedMessage copyWith({
    String? content,
    List<GroundedCitation>? citations,
    String? model,
  }) {
    return GroundedMessage(
      id: id,
      sessionId: sessionId,
      role: role,
      content: content ?? this.content,
      citations: citations ?? this.citations,
      model: model ?? this.model,
      createdAt: createdAt,
    );
  }
}

class GroundedSession {
  final String id;
  final String title;
  final List<String> pinnedFolders;
  final String model;
  final DateTime updatedAt;
  final int messageCount;

  const GroundedSession({
    required this.id,
    required this.title,
    this.pinnedFolders = const [],
    this.model = 'qwen/qwen3.8-27b',
    required this.updatedAt,
    this.messageCount = 0,
  });
}

/// QLinker 0ms offline command & quick-action bot models (inherited from Zwanane LinkerBot).
class QLinkerChip {
  final String command;
  final String label;

  const QLinkerChip({required this.command, required this.label});
}

class QLinkerCard {
  final WorkspaceProject project;
  final String highlightBadge;

  const QLinkerCard({
    required this.project,
    required this.highlightBadge,
  });
}

class QLinkerMessage {
  final String id;
  final String role; // 'user' | 'bot'
  final String text;
  final List<QLinkerCard> cards;
  final List<QLinkerChip> chips;
  final DateTime timestamp;

  const QLinkerMessage({
    required this.id,
    required this.role,
    required this.text,
    this.cards = const [],
    this.chips = const [],
    required this.timestamp,
  });
}
