import 'dart:convert';

enum TaskStatus {
  backlog,
  inProgress,
  paused,
  completed,
  archived;

  String get label {
    switch (this) {
      case TaskStatus.backlog:
        return 'Backlog';
      case TaskStatus.inProgress:
        return 'In Progress';
      case TaskStatus.paused:
        return 'Paused';
      case TaskStatus.completed:
        return 'Completed';
      case TaskStatus.archived:
        return 'Archived';
    }
  }

  static TaskStatus fromString(String val) {
    switch (val.toLowerCase()) {
      case 'in_progress':
      case 'inprogress':
        return TaskStatus.inProgress;
      case 'paused':
        return TaskStatus.paused;
      case 'completed':
        return TaskStatus.completed;
      case 'archived':
        return TaskStatus.archived;
      default:
        return TaskStatus.backlog;
    }
  }

  String toDbString() {
    switch (this) {
      case TaskStatus.inProgress:
        return 'in_progress';
      case TaskStatus.paused:
        return 'paused';
      case TaskStatus.completed:
        return 'completed';
      case TaskStatus.archived:
        return 'archived';
      case TaskStatus.backlog:
        return 'backlog';
    }
  }
}

class TaskModel {
  final String id;
  final String title;
  final String description;
  final TaskStatus status;
  final String priority; // 'low', 'medium', 'high'
  final List<String> tags;
  final String documentContent;
  final List<String> assetPaths;
  final DateTime createdAt;
  final DateTime updatedAt;
  final DateTime? lastSessionAt;

  TaskModel({
    required this.id,
    required this.title,
    this.description = '',
    this.status = TaskStatus.backlog,
    this.priority = 'medium',
    this.tags = const [],
    this.documentContent = '',
    this.assetPaths = const [],
    required this.createdAt,
    required this.updatedAt,
    this.lastSessionAt,
  });

  TaskModel copyWith({
    String? id,
    String? title,
    String? description,
    TaskStatus? status,
    String? priority,
    List<String>? tags,
    String? documentContent,
    List<String>? assetPaths,
    DateTime? createdAt,
    DateTime? updatedAt,
    DateTime? lastSessionAt,
  }) {
    return TaskModel(
      id: id ?? this.id,
      title: title ?? this.title,
      description: description ?? this.description,
      status: status ?? this.status,
      priority: priority ?? this.priority,
      tags: tags ?? this.tags,
      documentContent: documentContent ?? this.documentContent,
      assetPaths: assetPaths ?? this.assetPaths,
      createdAt: createdAt ?? this.createdAt,
      updatedAt: updatedAt ?? this.updatedAt,
      lastSessionAt: lastSessionAt ?? this.lastSessionAt,
    );
  }

  Map<String, dynamic> toMap() {
    return {
      'id': id,
      'title': title,
      'description': description,
      'status': status.toDbString(),
      'priority': priority,
      'tags': jsonEncode(tags),
      'document_content': documentContent,
      'asset_paths': jsonEncode(assetPaths),
      'created_at': createdAt.toIso8601String(),
      'updated_at': updatedAt.toIso8601String(),
      'last_session_at': lastSessionAt?.toIso8601String(),
    };
  }

  factory TaskModel.fromMap(Map<String, dynamic> map) {
    List<String> parsedTags = [];
    if (map['tags'] != null && map['tags'].toString().isNotEmpty) {
      try {
        final decoded = jsonDecode(map['tags']);
        if (decoded is List) {
          parsedTags = decoded.map((e) => e.toString()).toList();
        }
      } catch (_) {
        parsedTags = map['tags'].toString().split(',').map((e) => e.trim()).toList();
      }
    }

    List<String> parsedAssets = [];
    if (map['asset_paths'] != null && map['asset_paths'].toString().isNotEmpty) {
      try {
        final decoded = jsonDecode(map['asset_paths']);
        if (decoded is List) {
          parsedAssets = decoded.map((e) => e.toString()).toList();
        }
      } catch (_) {}
    }

    return TaskModel(
      id: map['id'] ?? '',
      title: map['title'] ?? '',
      description: map['description'] ?? '',
      status: TaskStatus.fromString(map['status'] ?? 'backlog'),
      priority: map['priority'] ?? 'medium',
      tags: parsedTags,
      documentContent: map['document_content'] ?? '',
      assetPaths: parsedAssets,
      createdAt: DateTime.tryParse(map['created_at'] ?? '') ?? DateTime.now(),
      updatedAt: DateTime.tryParse(map['updated_at'] ?? '') ?? DateTime.now(),
      lastSessionAt: map['last_session_at'] != null ? DateTime.tryParse(map['last_session_at']) : null,
    );
  }
}
