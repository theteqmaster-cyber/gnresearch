class SessionLog {
  final String id;
  final String taskId;
  final DateTime timestamp;
  final String message;
  final int? durationMinutes;

  SessionLog({
    required this.id,
    required this.taskId,
    required this.timestamp,
    required this.message,
    this.durationMinutes,
  });

  Map<String, dynamic> toMap() {
    return {
      'id': id,
      'task_id': taskId,
      'timestamp': timestamp.toIso8601String(),
      'message': message,
      'duration_minutes': durationMinutes,
    };
  }

  factory SessionLog.fromMap(Map<String, dynamic> map) {
    return SessionLog(
      id: map['id'] ?? '',
      taskId: map['task_id'] ?? '',
      timestamp: DateTime.tryParse(map['timestamp'] ?? '') ?? DateTime.now(),
      message: map['message'] ?? '',
      durationMinutes: map['duration_minutes'] as int?,
    );
  }
}
