import 'package:uuid/uuid.dart';
import '../models/workspace_project.dart';
import 'workspace_mirror_service.dart';

enum QLinkerStep {
  root,
  awaitSearchQuery,
  awaitNewProjectName,
  awaitNewProjectCategory,
  awaitNewProjectSummary,
}

/// 0ms, 100% Offline Command, Quick-Search & Quick-Action Bot
/// Inherited from Zwanane's LinkerBotService — operates purely on Ulwazi-style local mirror catalog
/// without copying or manipulating project files.
class QLinkerService {
  static const _uuid = Uuid();

  QLinkerStep step = QLinkerStep.root;
  String? _draftFolderName;
  String? _draftCategory;

  static const List<QLinkerChip> rootChips = [
    QLinkerChip(command: 'cmd:search', label: 'Find Project'),
    QLinkerChip(command: 'cmd:active', label: 'Active Builds'),
    QLinkerChip(command: 'cmd:categories', label: 'Browse Categories'),
    QLinkerChip(command: 'cmd:unindexed', label: 'Missing Manifests'),
    QLinkerChip(command: 'cmd:new_project', label: 'New Project Folder'),
    QLinkerChip(command: 'cmd:launchables', label: 'Launchable Apps'),
  ];

  void reset() {
    step = QLinkerStep.root;
    _draftFolderName = null;
    _draftCategory = null;
  }

  QLinkerMessage createGreeting() {
    final count = WorkspaceMirrorService.instance.projects.value.length;
    final withManifest = WorkspaceMirrorService.instance.projects.value
        .where((p) => p.hasManifest)
        .length;
    return QLinkerMessage(
      id: _uuid.v4(),
      role: 'bot',
      text:
          'QLinker online (0 ms local catalog). Mirroring $count workspace folders ($withManifest with structured manifests). Pick a quick action or type any project, stack, or keyword:',
      chips: rootChips,
      timestamp: DateTime.now(),
    );
  }

  Future<(QLinkerMessage userMsg, QLinkerMessage botMsg)> handleInput(
    String rawCommandOrText, {
    String? displayLabel,
  }) async {
    final trimmed = rawCommandOrText.trim();
    final userMsg = QLinkerMessage(
      id: _uuid.v4(),
      role: 'user',
      text: displayLabel ?? trimmed,
      timestamp: DateTime.now(),
    );
    final botMsg = await _route(trimmed);
    return (userMsg, botMsg);
  }

  Future<QLinkerMessage> _route(String raw) async {
    final low = raw.toLowerCase();

    if (low == 'menu:root' || low == 'menu' || low == 'cancel') {
      reset();
      return createGreeting();
    }

    if (low == 'cmd:search') {
      reset();
      step = QLinkerStep.awaitSearchQuery;
      return _reply(
        'Type any project name, tech stack, problem keyword, or subfolder (e.g. "tv cast", "vaapi", "duckdb", "ros2"):',
        chips: const [
          QLinkerChip(command: 'cmd:active', label: 'Show Active'),
          QLinkerChip(command: 'menu:root', label: 'Main Menu'),
        ],
      );
    }

    if (low == 'cmd:active') {
      reset();
      final list = WorkspaceMirrorService.instance.projects.value
          .where((p) => p.status == 'active')
          .toList();
      return _cardsReply(
        list.isEmpty
            ? 'No active projects right now.'
            : 'Active builds (${list.length}) — tap Inspect, Open, Terminal, or Ask AI:',
        list,
      );
    }

    if (low == 'cmd:launchables') {
      reset();
      final list = WorkspaceMirrorService.instance.projects.value
          .where((p) => p.launchCmd.isNotEmpty)
          .toList();
      return _cardsReply(
        list.isEmpty
            ? 'No projects define a launch_cmd in .gnresearch.json yet.'
            : 'Projects with 1-click launch commands (${list.length}):',
        list,
      );
    }

    if (low == 'cmd:unindexed') {
      reset();
      final list = WorkspaceMirrorService.instance.projects.value
          .where((p) => !p.hasManifest)
          .toList();
      return _cardsReply(
        list.isEmpty
            ? 'Every folder in gnresearch has a structured .gnresearch.json manifest.'
            : 'Folders missing .gnresearch.json (${list.length}) — ready for Antigravity or scaffolding:',
        list,
      );
    }

    if (low == 'cmd:categories') {
      reset();
      final cats = WorkspaceMirrorService.instance.getCategories();
      return _reply(
        'Select a live workspace category:',
        chips: [
          for (final c in cats)
            QLinkerChip(command: 'cmd:cat:$c', label: c),
          const QLinkerChip(command: 'menu:root', label: 'Main Menu'),
        ],
      );
    }

    if (raw.startsWith('cmd:cat:')) {
      reset();
      final cat = raw.substring('cmd:cat:'.length).trim();
      final list = WorkspaceMirrorService.instance.projects.value
          .where((p) => p.category == cat)
          .toList();
      return _cardsReply(
        '$cat (${list.length} folder${list.length == 1 ? "" : "s"}):',
        list,
      );
    }

    if (low == 'cmd:new_project') {
      reset();
      step = QLinkerStep.awaitNewProjectName;
      return _reply(
        'Enter the new project folder name to create inside ~/Desktop/gnresearch/ (e.g. "edge voice lab"):',
        chips: const [QLinkerChip(command: 'menu:root', label: 'Cancel')],
      );
    }

    if (low == 'cmd:rescan') {
      reset();
      final list = await WorkspaceMirrorService.instance.rescan();
      return _reply(
        'Live filesystem mirror rescanned: ${list.length} project folders synchronized.',
        chips: rootChips,
      );
    }

    // Guided multi-step flows
    switch (step) {
      case QLinkerStep.awaitSearchQuery:
        reset();
        return _searchProjects(raw);

      case QLinkerStep.awaitNewProjectName:
        _draftFolderName = raw.trim();
        step = QLinkerStep.awaitNewProjectCategory;
        return _reply(
          'Folder "$_draftFolderName" — pick a category:',
          chips: const [
            QLinkerChip(command: 'Flagship & AI Systems', label: 'Flagship & AI Systems'),
            QLinkerChip(command: 'Systems & Linux Ops', label: 'Systems & Linux Ops'),
            QLinkerChip(command: 'Academic & Research', label: 'Academic & Research'),
            QLinkerChip(command: 'Career & Client', label: 'Career & Client'),
            QLinkerChip(command: 'menu:root', label: 'Cancel'),
          ],
        );

      case QLinkerStep.awaitNewProjectCategory:
        _draftCategory = raw.trim();
        step = QLinkerStep.awaitNewProjectSummary;
        return _reply(
          'Category: "$_draftCategory". Enter a 1-sentence goal summary (or tap Create Now):',
          chips: const [
            QLinkerChip(command: 'cmd:skip_summary', label: 'Create Now'),
            QLinkerChip(command: 'menu:root', label: 'Cancel'),
          ],
        );

      case QLinkerStep.awaitNewProjectSummary:
        final folder = _draftFolderName ?? 'new_project';
        final cat = _draftCategory ?? 'Flagship & AI Systems';
        final summary = raw == 'cmd:skip_summary' ? '' : raw.trim();
        reset();
        try {
          final created = await WorkspaceMirrorService.instance.scaffoldNewProject(
            folderName: folder,
            category: cat,
            summary: summary,
          );
          return _cardsReply(
            'Created ~/Desktop/gnresearch/${created.folderName}/ with starter .gnresearch.json ready for Antigravity:',
            [created],
          );
        } catch (e) {
          return _reply('Could not create folder: $e', chips: rootChips);
        }

      case QLinkerStep.root:
        // Direct instant search from root!
        return _searchProjects(raw);
    }
  }

  QLinkerMessage _searchProjects(String query) {
    final tokens = query
        .toLowerCase()
        .split(RegExp(r'[\s_\-/]+'))
        .map((e) => e.trim())
        .where((e) => e.isNotEmpty)
        .toList();

    final all = WorkspaceMirrorService.instance.projects.value;
    final matched = <(WorkspaceProject, int)>[];

    for (final pr in all) {
      if (tokens.isEmpty) {
        matched.add((pr, 1));
        continue;
      }
      final hay = pr.searchableHaystack;
      bool allHit = true;
      int score = 0;
      for (final t in tokens) {
        if (!hay.contains(t)) {
          allHit = false;
          break;
        }
        if (pr.folderName.toLowerCase().contains(t) ||
            pr.displayName.toLowerCase().contains(t)) {
          score += 5;
        } else if (pr.effectiveStack.any((s) => s.toLowerCase().contains(t)) ||
            pr.tags.any((tg) => tg.toLowerCase().contains(t))) {
          score += 3;
        } else {
          score += 1;
        }
      }
      if (allHit) matched.add((pr, score));
    }

    matched.sort((a, b) => b.$2.compareTo(a.$2));
    final top = matched.take(10).map((e) => e.$1).toList();

    if (top.isEmpty) {
      return _reply(
        'No gnresearch folders matched "$query". Want to scaffold it as a new project folder?',
        chips: [
          const QLinkerChip(command: 'cmd:new_project', label: 'Create Project Folder'),
          const QLinkerChip(command: 'cmd:categories', label: 'Browse Categories'),
          const QLinkerChip(command: 'menu:root', label: 'Main Menu'),
        ],
      );
    }

    return _cardsReply(
      'Found ${top.length} matching folder${top.length == 1 ? "" : "s"} for "$query":',
      top,
    );
  }

  QLinkerMessage _cardsReply(String text, List<WorkspaceProject> projects) {
    return QLinkerMessage(
      id: _uuid.v4(),
      role: 'bot',
      text: text,
      cards: projects
          .map((p) => QLinkerCard(
                project: p,
                highlightBadge: p.hasManifest ? '${p.completionPct}%' : 'LIVE',
              ))
          .toList(),
      chips: const [
        QLinkerChip(command: 'cmd:search', label: 'Search Again'),
        QLinkerChip(command: 'cmd:categories', label: 'Categories'),
        QLinkerChip(command: 'menu:root', label: 'Main Menu'),
      ],
      timestamp: DateTime.now(),
    );
  }

  QLinkerMessage _reply(String text, {List<QLinkerChip> chips = const []}) {
    return QLinkerMessage(
      id: _uuid.v4(),
      role: 'bot',
      text: text,
      chips: chips,
      timestamp: DateTime.now(),
    );
  }
}

