import 'dart:convert';

class AtreyGoal {
  final String id;
  final int number; // 1 to 4
  final String objective;
  bool isCompleted;

  AtreyGoal({
    required this.id,
    required this.number,
    required this.objective,
    this.isCompleted = false,
  });

  Map<String, dynamic> toMap() {
    return {
      'id': id,
      'number': number,
      'objective': objective,
      'is_completed': isCompleted ? 1 : 0,
    };
  }

  factory AtreyGoal.fromMap(Map<String, dynamic> map) {
    return AtreyGoal(
      id: map['id'] ?? '',
      number: map['number'] ?? 1,
      objective: map['objective'] ?? '',
      isCompleted: (map['is_completed'] ?? 0) == 1,
    );
  }
}

class AtreyCard {
  final String id;
  final int goalNumber;
  final String tag;
  final String headline;
  final String summary; // 100-150 words succinct digest
  String detailedContent;
  final List<String> deepDivePrompts; // Dig Deeper branching angles
  bool isPinned;
  bool isExpanded;

  AtreyCard({
    required this.id,
    required this.goalNumber,
    required this.tag,
    required this.headline,
    required this.summary,
    required this.detailedContent,
    this.deepDivePrompts = const [],
    this.isPinned = false,
    this.isExpanded = false,
  });

  Map<String, dynamic> toMap() {
    return {
      'id': id,
      'goal_number': goalNumber,
      'tag': tag,
      'headline': headline,
      'summary': summary,
      'detailed_content': detailedContent,
      'deep_dive_prompts': deepDivePrompts,
      'is_pinned': isPinned ? 1 : 0,
      'is_expanded': isExpanded ? 1 : 0,
    };
  }

  factory AtreyCard.fromMap(Map<String, dynamic> map) {
    List<String> parsedPrompts = [];
    if (map['deep_dive_prompts'] != null) {
      if (map['deep_dive_prompts'] is List) {
        parsedPrompts = (map['deep_dive_prompts'] as List).map((e) => e.toString()).toList();
      } else if (map['deep_dive_prompts'] is String) {
        try {
          final decoded = jsonDecode(map['deep_dive_prompts']);
          if (decoded is List) {
            parsedPrompts = decoded.map((e) => e.toString()).toList();
          }
        } catch (_) {}
      }
    }

    return AtreyCard(
      id: map['id'] ?? '',
      goalNumber: map['goal_number'] ?? 1,
      tag: map['tag'] ?? 'RESEARCH',
      headline: map['headline'] ?? '',
      summary: map['summary'] ?? '',
      detailedContent: map['detailed_content'] ?? '',
      deepDivePrompts: parsedPrompts,
      isPinned: (map['is_pinned'] ?? 0) == 1,
      isExpanded: (map['is_expanded'] ?? 0) == 1,
    );
  }
}

class AtreyRun {
  final String id;
  final String taskId;
  final String taskTitle;
  final String runTitle;
  final List<AtreyCard> cards;
  final DateTime createdAt;
  final bool isCurrent;

  AtreyRun({
    required this.id,
    required this.taskId,
    required this.taskTitle,
    required this.runTitle,
    required this.cards,
    required this.createdAt,
    this.isCurrent = true,
  });

  Map<String, dynamic> toMap() {
    return {
      'id': id,
      'task_id': taskId,
      'task_title': taskTitle,
      'run_title': runTitle,
      'cards_json': jsonEncode(cards.map((c) => c.toMap()).toList()),
      'created_at': createdAt.toIso8601String(),
      'is_current': isCurrent ? 1 : 0,
    };
  }

  factory AtreyRun.fromMap(Map<String, dynamic> map) {
    List<AtreyCard> parsedCards = [];
    if (map['cards_json'] != null) {
      try {
        final decoded = jsonDecode(map['cards_json']);
        if (decoded is List) {
          parsedCards = decoded.map((c) => AtreyCard.fromMap(Map<String, dynamic>.from(c))).toList();
        }
      } catch (_) {}
    }

    return AtreyRun(
      id: map['id'] ?? '',
      taskId: map['task_id'] ?? '',
      taskTitle: map['task_title'] ?? '',
      runTitle: map['run_title'] ?? 'Research Run',
      cards: parsedCards,
      createdAt: DateTime.tryParse(map['created_at'] ?? '') ?? DateTime.now(),
      isCurrent: (map['is_current'] ?? 1) == 1,
    );
  }
}
