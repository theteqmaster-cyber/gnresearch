import 'dart:convert';
import 'dart:io';
import 'package:path/path.dart' as p;
import 'package:sqlite3/sqlite3.dart';
import 'package:uuid/uuid.dart';
import '../models/task_model.dart';
import '../models/session_log.dart';
import '../models/atrey_agent.dart';
import '../models/workspace_project.dart';
import 'vault_service.dart';

class DatabaseService {
  static final DatabaseService instance = DatabaseService._internal();
  DatabaseService._internal();

  Database? _db;

  Database get db {
    if (_db != null) return _db!;
    throw StateError('Database not initialized. Call initialize() first.');
  }

  Future<void> initialize() async {
    await VaultService.instance.initializeVault();
    final dbPath = p.join(VaultService.instance.vaultDirectory.path, 'gnresearch.sqlite');
    _db = sqlite3.open(dbPath);

    _createTables();
    _seedInitialTasksIfEmpty();
  }

  void _createTables() {
    // Tasks table
    db.execute('''
      CREATE TABLE IF NOT EXISTS tasks (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        description TEXT,
        status TEXT NOT NULL,
        priority TEXT NOT NULL,
        tags TEXT,
        document_content TEXT,
        asset_paths TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        last_session_at TEXT
      );
    ''');

    // Index for fast ordering and filtering
    db.execute('CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);');
    db.execute('CREATE INDEX IF NOT EXISTS idx_tasks_updated_at ON tasks(updated_at DESC);');

    // FTS5 Full-Text Search Virtual Table
    try {
      db.execute('''
        CREATE VIRTUAL TABLE IF NOT EXISTS tasks_fts USING fts5(
          id UNINDEXED,
          title,
          description,
          document_content,
          tags
        );
      ''');
    } catch (_) {
      // Fallback if FTS5 is not enabled in environment
    }

    // Session Logs table
    db.execute('''
      CREATE TABLE IF NOT EXISTS session_logs (
        id TEXT PRIMARY KEY,
        task_id TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        message TEXT NOT NULL,
        duration_minutes INTEGER,
        FOREIGN KEY(task_id) REFERENCES tasks(id) ON DELETE CASCADE
      );
    ''');

    db.execute('CREATE INDEX IF NOT EXISTS idx_logs_task_id ON session_logs(task_id);');

    // Atrey Runs Table (Current cards and past cooked-up history)
    db.execute('''
      CREATE TABLE IF NOT EXISTS atrey_runs (
        id TEXT PRIMARY KEY,
        task_id TEXT NOT NULL,
        task_title TEXT NOT NULL,
        run_title TEXT NOT NULL,
        cards_json TEXT NOT NULL,
        created_at TEXT NOT NULL,
        is_current INTEGER NOT NULL DEFAULT 1,
        FOREIGN KEY(task_id) REFERENCES tasks(id) ON DELETE CASCADE
      );
    ''');
    db.execute('CREATE INDEX IF NOT EXISTS idx_atrey_task_id ON atrey_runs(task_id);');
    db.execute('CREATE INDEX IF NOT EXISTS idx_atrey_current ON atrey_runs(task_id, is_current);');

    // Grounded R&D Chat Sessions & Messages (mRead-inspired)
    db.execute('''
      CREATE TABLE IF NOT EXISTS grounded_sessions (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        pinned_folders_json TEXT NOT NULL DEFAULT '[]',
        model TEXT NOT NULL DEFAULT 'qwen/qwen3.8-27b',
        updated_at TEXT NOT NULL
      );
    ''');
    db.execute('''
      CREATE TABLE IF NOT EXISTS grounded_messages (
        id TEXT PRIMARY KEY,
        session_id TEXT NOT NULL,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        citations_json TEXT NOT NULL DEFAULT '[]',
        model TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL,
        FOREIGN KEY(session_id) REFERENCES grounded_sessions(id) ON DELETE CASCADE
      );
    ''');
    db.execute('CREATE INDEX IF NOT EXISTS idx_gmsg_session ON grounded_messages(session_id, created_at);');
  }

  Future<void> insertTask(TaskModel task) async {
    final stmt = db.prepare('''
      INSERT INTO tasks (id, title, description, status, priority, tags, document_content, asset_paths, created_at, updated_at, last_session_at)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''');

    final map = task.toMap();
    stmt.execute([
      map['id'],
      map['title'],
      map['description'],
      map['status'],
      map['priority'],
      map['tags'],
      map['document_content'],
      map['asset_paths'],
      map['created_at'],
      map['updated_at'],
      map['last_session_at'],
    ]);
    stmt.close();

    _syncFts(task);
  }

  Future<void> updateTask(TaskModel task) async {
    final stmt = db.prepare('''
      UPDATE tasks SET
        title = ?,
        description = ?,
        status = ?,
        priority = ?,
        tags = ?,
        document_content = ?,
        asset_paths = ?,
        updated_at = ?,
        last_session_at = ?
      WHERE id = ?
    ''');

    final map = task.toMap();
    stmt.execute([
      map['title'],
      map['description'],
      map['status'],
      map['priority'],
      map['tags'],
      map['document_content'],
      map['asset_paths'],
      DateTime.now().toIso8601String(),
      map['last_session_at'],
      map['id'],
    ]);
    stmt.close();

    _syncFts(task);
  }

  void _syncFts(TaskModel task) {
    try {
      db.execute('DELETE FROM tasks_fts WHERE id = ?', [task.id]);
      final ftsStmt = db.prepare('''
        INSERT INTO tasks_fts (id, title, description, document_content, tags)
        VALUES (?, ?, ?, ?, ?)
      ''');
      ftsStmt.execute([
        task.id,
        task.title,
        task.description,
        task.documentContent,
        task.tags.join(' '),
      ]);
      ftsStmt.close();
    } catch (_) {}
  }

  Future<void> deleteTask(String id) async {
    db.execute('DELETE FROM tasks WHERE id = ?', [id]);
    try {
      db.execute('DELETE FROM tasks_fts WHERE id = ?', [id]);
    } catch (_) {}
    db.execute('DELETE FROM session_logs WHERE task_id = ?', [id]);
  }

  List<TaskModel> getTasks({
    String? searchQuery,
    TaskStatus? statusFilter,
    int limit = 50,
    int offset = 0,
  }) {
    if (searchQuery != null && searchQuery.trim().isNotEmpty) {
      final cleanQuery = searchQuery.trim().replaceAll('"', '""');
      try {
        final ftsResults = db.select('''
          SELECT t.* FROM tasks t
          JOIN tasks_fts f ON t.id = f.id
          WHERE tasks_fts MATCH ?
          ORDER BY rank
          LIMIT ? OFFSET ?
        ''', ['$cleanQuery*', limit, offset]);

        return ftsResults.map((row) => TaskModel.fromMap(row)).toList();
      } catch (_) {
        // Fallback to LIKE if FTS fails or has syntax issue
        final query = '%${searchQuery.trim()}%';
        final rows = db.select('''
          SELECT * FROM tasks
          WHERE title LIKE ? OR description LIKE ? OR document_content LIKE ?
          ORDER BY updated_at DESC
          LIMIT ? OFFSET ?
        ''', [query, query, query, limit, offset]);
        return rows.map((row) => TaskModel.fromMap(row)).toList();
      }
    }

    if (statusFilter != null) {
      final rows = db.select('''
        SELECT * FROM tasks
        WHERE status = ?
        ORDER BY updated_at DESC
        LIMIT ? OFFSET ?
      ''', [statusFilter.toDbString(), limit, offset]);
      return rows.map((row) => TaskModel.fromMap(row)).toList();
    }

    final rows = db.select('''
      SELECT * FROM tasks
      ORDER BY updated_at DESC
      LIMIT ? OFFSET ?
    ''', [limit, offset]);

    return rows.map((row) => TaskModel.fromMap(row)).toList();
  }

  TaskModel? getTaskById(String id) {
    final rows = db.select('SELECT * FROM tasks WHERE id = ?', [id]);
    if (rows.isEmpty) return null;
    return TaskModel.fromMap(rows.first);
  }

  int getTotalTaskCount({TaskStatus? statusFilter}) {
    if (statusFilter != null) {
      final rows = db.select('SELECT COUNT(*) as count FROM tasks WHERE status = ?', [statusFilter.toDbString()]);
      return rows.first['count'] as int;
    }
    final rows = db.select('SELECT COUNT(*) as count FROM tasks');
    return rows.first['count'] as int;
  }

  // Session Logs
  Future<void> addSessionLog(SessionLog log) async {
    final stmt = db.prepare('''
      INSERT INTO session_logs (id, task_id, timestamp, message, duration_minutes)
      VALUES (?, ?, ?, ?, ?)
    ''');
    stmt.execute([
      log.id,
      log.taskId,
      log.timestamp.toIso8601String(),
      log.message,
      log.durationMinutes,
    ]);
    stmt.close();

    // Update task's last_session_at and updated_at
    db.execute('''
      UPDATE tasks SET last_session_at = ?, updated_at = ? WHERE id = ?
    ''', [log.timestamp.toIso8601String(), DateTime.now().toIso8601String(), log.taskId]);
  }

  List<SessionLog> getSessionLogs(String taskId) {
    final rows = db.select('''
      SELECT * FROM session_logs
      WHERE task_id = ?
      ORDER BY timestamp DESC
    ''', [taskId]);
    return rows.map((row) => SessionLog.fromMap(row)).toList();
  }

  List<TaskModel> getRecentlyWorkedTasks({int limit = 2}) {
    final rows = db.select('''
      SELECT * FROM tasks
      ORDER BY COALESCE(last_session_at, updated_at) DESC
      LIMIT ?
    ''', [limit]);
    return rows.map((row) => TaskModel.fromMap(row)).toList();
  }

  // --- Atrey Runs & History Vault ---

  Future<void> saveAtreyRun(AtreyRun run) async {
    // 1. Mark existing runs for this task as not current (archived into history)
    db.execute('UPDATE atrey_runs SET is_current = 0 WHERE task_id = ?', [run.taskId]);

    // 2. Insert new run as current
    final stmt = db.prepare('''
      INSERT INTO atrey_runs (id, task_id, task_title, run_title, cards_json, created_at, is_current)
      VALUES (?, ?, ?, ?, ?, ?, ?)
    ''');
    final map = run.toMap();
    stmt.execute([
      map['id'],
      map['task_id'],
      map['task_title'],
      map['run_title'],
      map['cards_json'],
      map['created_at'],
      1,
    ]);
    stmt.close();

    // 3. Mirror cleanly to filesystem vault (zero data loss & no collision)
    try {
      final taskAtreyDir = VaultService.instance.getTaskAtreyDirectory(run.taskId);
      final currentFile = File(p.join(taskAtreyDir.path, 'current_run.json'));
      await currentFile.writeAsString(const JsonEncoder.withIndent('  ').convert(map));

      final historyDir = VaultService.instance.getTaskAtreyHistoryDirectory(run.taskId);
      final safeTitle = run.runTitle.replaceAll(RegExp(r'[^a-zA-Z0-9_-]'), '_');
      final historyFile = File(p.join(historyDir.path, '${run.createdAt.millisecondsSinceEpoch}_$safeTitle.json'));
      await historyFile.writeAsString(const JsonEncoder.withIndent('  ').convert(map));
    } catch (_) {}
  }

  AtreyRun? getCurrentAtreyRun(String taskId) {
    final rows = db.select('''
      SELECT * FROM atrey_runs
      WHERE task_id = ? AND is_current = 1
      ORDER BY created_at DESC
      LIMIT 1
    ''', [taskId]);

    if (rows.isEmpty) return null;
    return AtreyRun.fromMap(rows.first);
  }

  List<AtreyRun> getAtreyHistoryRuns(String taskId) {
    final rows = db.select('''
      SELECT * FROM atrey_runs
      WHERE task_id = ?
      ORDER BY created_at DESC
    ''', [taskId]);

    return rows.map((r) => AtreyRun.fromMap(r)).toList();
  }

  Future<void> restoreRunAsCurrent(String taskId, String runId) async {
    db.execute('UPDATE atrey_runs SET is_current = 0 WHERE task_id = ?', [taskId]);
    db.execute('UPDATE atrey_runs SET is_current = 1 WHERE id = ?', [runId]);

    try {
      final run = getCurrentAtreyRun(taskId);
      if (run != null) {
        final taskAtreyDir = VaultService.instance.getTaskAtreyDirectory(taskId);
        final currentFile = File(p.join(taskAtreyDir.path, 'current_run.json'));
        await currentFile.writeAsString(const JsonEncoder.withIndent('  ').convert(run.toMap()));
      }
    } catch (_) {}
  }

  Future<void> updateAtreyCards(String runId, List<AtreyCard> cards) async {
    final cardsJson = jsonEncode(cards.map((c) => c.toMap()).toList());
    db.execute('UPDATE atrey_runs SET cards_json = ? WHERE id = ?', [cardsJson, runId]);
  }

  void _seedInitialTasksIfEmpty() {
    final count = getTotalTaskCount();
    if (count > 0) return;

    final now = DateTime.now();
    const uuid = Uuid();

    final leadTask = TaskModel(
      id: 'task-lead-chandelier',
      title: 'Write Essay on Antique Chandeliers',
      description: 'Comprehensive historical and craftsmanship study across 18th-century French, Victorian, and Bohemian crystal chandeliers.',
      status: TaskStatus.inProgress,
      priority: 'high',
      tags: ['research', 'essay', 'antiques', 'design-history'],
      documentContent: '''# Antique Chandeliers: A Study in Craftsmanship and Radiance

## 1. Introduction
Antique chandeliers represent the confluence of functional illumination and high decorative art. Emerging from simple wooden and iron candle-cross fixtures of the medieval period, the chandelier attained sculptural grandeur in the late 17th and 18th centuries.

## 2. The Golden Eras
* **Rococo & French Gilt Bronze:** Ornate, asymmetrical leaf scrolls, Ormolu bronze mounts, and teardrop rock crystals.
* **Bohemian Crystal (18th-19th Century):** The introduction of potash-lime glass enabled deep, faceted cutting that produced extraordinary prism refraction.
* **Victorian Gasoliers:** Transition from wax candles to piped gas fixtures with etched glass shades.

## 3. Valuation & Identification Markers
Key markers include hand-cut lead crystal facets with slight manual variations, authentic ormolu patina, and iron pin wiring connecting crystal swags.
''',
      createdAt: now.subtract(const Duration(days: 2)),
      updatedAt: now.subtract(const Duration(minutes: 15)),
      lastSessionAt: now.subtract(const Duration(minutes: 20)),
    );

    insertTask(leadTask);

    // Initial logs for the lead task
    addSessionLog(SessionLog(
      id: uuid.v4(),
      taskId: leadTask.id,
      timestamp: now.subtract(const Duration(hours: 3)),
      message: 'Created research workspace and gathered primary historical timeline.',
    ));

    addSessionLog(SessionLog(
      id: uuid.v4(),
      taskId: leadTask.id,
      timestamp: now.subtract(const Duration(minutes: 45)),
      message: 'Synthesized Bohemian crystal cutting notes into Section 2.',
    ));

    // Additional starter tasks
    final tasks = [
      TaskModel(
        id: uuid.v4(),
        title: 'Review System Vault Backup Architecture',
        description: 'Ensure isolated gnresearch_vault directory replicates properly without OS dependencies.',
        status: TaskStatus.inProgress,
        priority: 'high',
        tags: ['infrastructure', 'vault', 'backup'],
        documentContent: 'Target directory structure verified for automated zipping and local snapshots.',
        createdAt: now.subtract(const Duration(days: 1)),
        updatedAt: now.subtract(const Duration(hours: 1)),
      ),
      TaskModel(
        id: uuid.v4(),
        title: 'Curate High-Res Reference Diagram Collection',
        description: 'Catalog 20 authentic Ormolu gilt-bronze fixtures with provenance documentation.',
        status: TaskStatus.backlog,
        priority: 'medium',
        tags: ['assets', 'curation'],
        createdAt: now.subtract(const Duration(days: 3)),
        updatedAt: now.subtract(const Duration(days: 2)),
      ),
      TaskModel(
        id: uuid.v4(),
        title: 'Benchmark 10,000 Task Virtualized Scrolling',
        description: 'Verify sub-millisecond SQLite queries and silky 60 FPS viewport rendering with mass data.',
        status: TaskStatus.completed,
        priority: 'high',
        tags: ['performance', 'database', 'fts5'],
        createdAt: now.subtract(const Duration(days: 4)),
        updatedAt: now.subtract(const Duration(days: 1)),
      ),
      TaskModel(
        id: uuid.v4(),
        title: 'Configure Atrey 4-Goal Execution Pipeline',
        description: 'Fine-tune the on-demand evaluator agent prompt for crisp 120-word summary cards.',
        status: TaskStatus.inProgress,
        priority: 'high',
        tags: ['atrey', 'assistant', 'prompting'],
        createdAt: now.subtract(const Duration(days: 1)),
        updatedAt: now.subtract(const Duration(hours: 4)),
      ),
    ];

    for (var t in tasks) {
      insertTask(t);
    }
  }

  /// Stress-test seeder to verify scaling up to 10,000 tasks without slowdown
  Future<void> seedStressTest(int count) async {
    final now = DateTime.now();
    const uuid = Uuid();
    final batchSize = 500;

    for (int i = 0; i < count; i += batchSize) {
      db.execute('BEGIN TRANSACTION');
      final end = (i + batchSize < count) ? i + batchSize : count;
      for (int j = i; j < end; j++) {
        final id = 'task-bench-$j-${uuid.v4().substring(0, 8)}';
        final title = 'Task #$j: Research Subject Matrix Alpha-$j';
        final desc = 'Automated high-scale inventory item number $j for stress testing FTS5 index performance.';
        final status = (j % 4 == 0) ? 'in_progress' : (j % 3 == 0) ? 'completed' : 'backlog';
        final priority = (j % 5 == 0) ? 'high' : 'medium';
        final tags = '["benchmark", "dataset", "index-$j"]';

        db.execute('''
          INSERT INTO tasks (id, title, description, status, priority, tags, document_content, asset_paths, created_at, updated_at, last_session_at)
          VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', [
          id, title, desc, status, priority, tags, 'Sample documentation body for index benchmark #$j.',
          '[]', now.toIso8601String(), now.toIso8601String(), null
        ]);

        try {
          db.execute('''
            INSERT INTO tasks_fts (id, title, description, document_content, tags)
            VALUES (?, ?, ?, ?, ?)
          ''', [id, title, desc, 'Sample documentation body for index benchmark #$j.', 'benchmark dataset']);
        } catch (_) {}
      }
      db.execute('COMMIT');
    }
  }

  // --- Grounded Cross-Project Chat Persistence ---

  GroundedSession createGroundedSession({
    required String title,
    List<String> pinnedFolders = const [],
    String model = 'qwen/qwen3.8-27b',
  }) {
    final id = 'gsess_${const Uuid().v4().substring(0, 12)}';
    final now = DateTime.now();
    db.execute(
      '''INSERT INTO grounded_sessions (id, title, pinned_folders_json, model, updated_at)
         VALUES (?, ?, ?, ?, ?)''',
      [id, title, jsonEncode(pinnedFolders), model, now.toIso8601String()],
    );
    return GroundedSession(
      id: id,
      title: title,
      pinnedFolders: pinnedFolders,
      model: model,
      updatedAt: now,
      messageCount: 0,
    );
  }

  void updateGroundedSession({
    required String sessionId,
    String? title,
    List<String>? pinnedFolders,
    String? model,
  }) {
    final now = DateTime.now().toIso8601String();
    if (title != null) {
      db.execute('UPDATE grounded_sessions SET title = ?, updated_at = ? WHERE id = ?',
          [title, now, sessionId]);
    }
    if (pinnedFolders != null) {
      db.execute(
          'UPDATE grounded_sessions SET pinned_folders_json = ?, updated_at = ? WHERE id = ?',
          [jsonEncode(pinnedFolders), now, sessionId]);
    }
    if (model != null) {
      db.execute('UPDATE grounded_sessions SET model = ?, updated_at = ? WHERE id = ?',
          [model, now, sessionId]);
    }
  }

  void deleteGroundedSession(String sessionId) {
    db.execute('DELETE FROM grounded_messages WHERE session_id = ?', [sessionId]);
    db.execute('DELETE FROM grounded_sessions WHERE id = ?', [sessionId]);
  }

  List<GroundedSession> listGroundedSessions() {
    final rows = db.select('''
      SELECT s.*,
             (SELECT COUNT(*) FROM grounded_messages m WHERE m.session_id = s.id) AS msg_cnt
      FROM grounded_sessions s
      ORDER BY s.updated_at DESC
      LIMIT 40
    ''');
    return rows.map((r) {
      List<String> pins = [];
      try {
        final raw = jsonDecode((r['pinned_folders_json'] ?? '[]').toString());
        if (raw is List) pins = raw.map((e) => e.toString()).toList();
      } catch (_) {}
      return GroundedSession(
        id: r['id'].toString(),
        title: r['title'].toString(),
        pinnedFolders: pins,
        model: (r['model'] ?? 'qwen/qwen3.8-27b').toString(),
        updatedAt: DateTime.tryParse(r['updated_at'].toString()) ?? DateTime.now(),
        messageCount: (r['msg_cnt'] is int) ? r['msg_cnt'] as int : 0,
      );
    }).toList();
  }

  void insertGroundedMessage(GroundedMessage msg) {
    db.execute(
      '''INSERT INTO grounded_messages (id, session_id, role, content, citations_json, model, created_at)
         VALUES (?, ?, ?, ?, ?, ?, ?)''',
      [
        msg.id,
        msg.sessionId,
        msg.role,
        msg.content,
        jsonEncode(msg.citations.map((c) => c.toMap()).toList()),
        msg.model,
        msg.createdAt.toIso8601String(),
      ],
    );
    db.execute(
      'UPDATE grounded_sessions SET updated_at = ? WHERE id = ?',
      [msg.createdAt.toIso8601String(), msg.sessionId],
    );
  }

  List<GroundedMessage> getGroundedMessages(String sessionId) {
    final rows = db.select(
      'SELECT * FROM grounded_messages WHERE session_id = ? ORDER BY created_at ASC',
      [sessionId],
    );
    return rows.map((r) {
      List<GroundedCitation> cites = [];
      try {
        final raw = jsonDecode((r['citations_json'] ?? '[]').toString());
        if (raw is List) {
          cites = raw
              .whereType<Map>()
              .map((m) => GroundedCitation.fromMap(Map<String, dynamic>.from(m)))
              .toList();
        }
      } catch (_) {}
      return GroundedMessage(
        id: r['id'].toString(),
        sessionId: r['session_id'].toString(),
        role: r['role'].toString(),
        content: r['content'].toString(),
        citations: cites,
        model: (r['model'] ?? '').toString(),
        createdAt: DateTime.tryParse(r['created_at'].toString()) ?? DateTime.now(),
      );
    }).toList();
  }
}
