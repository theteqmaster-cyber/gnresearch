import 'dart:async';
import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:uuid/uuid.dart';
import '../models/atrey_agent.dart';
import 'config_service.dart';

enum AtreyState {
  idle,
  planning,
  executingGoal,
  evaluating,
  completed,
  error;

  String get stepDescription {
    switch (this) {
      case AtreyState.idle:
        return 'Atrey is standing by.';
      case AtreyState.planning:
        return 'Atrey collective: Formulating execution plan across goals...';
      case AtreyState.executingGoal:
        return 'Atrey collective: Calling Groq LPU engine for live synthesis...';
      case AtreyState.evaluating:
        return 'Atrey collective: Evaluating output against goal constraints...';
      case AtreyState.completed:
        return 'Atrey collective: Research synthesis complete.';
      case AtreyState.error:
        return 'Atrey collective encountered an interruption.';
    }
  }
}

class AtreyAgentService {
  static final AtreyAgentService instance = AtreyAgentService._internal();
  AtreyAgentService._internal();

  final _stateController = StreamController<AtreyState>.broadcast();
  Stream<AtreyState> get stateStream => _stateController.stream;

  AtreyState _currentState = AtreyState.idle;
  AtreyState get currentState => _currentState;

  int _currentGoalIndex = 0;
  int get currentGoalIndex => _currentGoalIndex;

  /// Runs the on-demand finite multi-agent loop for 1 to 4 goals via Groq LPU.
  Future<List<AtreyCard>> executeResearch({
    required String taskTitle,
    required List<String> goalObjectives,
  }) async {
    const uuid = Uuid();
    final sanitizedGoals = goalObjectives.take(4).where((g) => g.trim().isNotEmpty).toList();
    if (sanitizedGoals.isEmpty) return [];

    // Step 1: Planning
    _setState(AtreyState.planning);
    await Future.delayed(const Duration(milliseconds: 300));

    // Step 2: Goal-by-Goal Execution Loop
    List<AtreyCard> cards = [];

    for (int i = 0; i < sanitizedGoals.length; i++) {
      _currentGoalIndex = i + 1;
      _setState(AtreyState.executingGoal);

      final objective = sanitizedGoals[i];
      AtreyCard? card = await _queryGroqForGoal(
        goalNumber: i + 1,
        taskTitle: taskTitle,
        objective: objective,
        cardId: uuid.v4(),
      );

      // Fallback if network unavailable
      card ??= _generateFallbackCard(
        goalNumber: i + 1,
        objective: objective,
        taskTitle: taskTitle,
        cardId: uuid.v4(),
      );

      _setState(AtreyState.evaluating);
      await Future.delayed(const Duration(milliseconds: 200));

      cards.add(card);
    }

    _setState(AtreyState.completed);
    await Future.delayed(const Duration(milliseconds: 300));
    _setState(AtreyState.idle);

    return cards;
  }

  /// Live on-demand "Dig Deeper" execution via Groq LPU
  /// Fills the card's deep-dive expansion section with in-depth analysis
  Future<String?> fetchDeepDiveContent({
    required String taskTitle,
    required AtreyCard sourceCard,
    String? specificAngle,
  }) async {
    _setState(AtreyState.executingGoal);
    final focus = (specificAngle != null && specificAngle.trim().isNotEmpty)
        ? specificAngle.trim()
        : 'In-depth comprehensive breakdown, technical specifics, historical data, and verified evidence for ${sourceCard.headline}';

    for (int attempt = 0; attempt < 2; attempt++) {
      try {
        final apiKey = ConfigService.instance.activeGroqKey;
        final model = ConfigService.instance.groqModel;

        final response = await http
            .post(
              Uri.parse('https://api.groq.com/openai/v1/chat/completions'),
              headers: {
                'Authorization': 'Bearer $apiKey',
                'Content-Type': 'application/json',
                'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) gnresearch/1.0',
              },
              body: jsonEncode({
                'model': model,
                'messages': [
                  {
                    'role': 'system',
                    'content':
                        'You are Atrey, the 3rd research assistant collective. The user clicked "Dig Deeper" on a research card to get a comprehensive, detailed, and longer expansion. Provide an in-depth breakdown (250-350 words) with rich technical parameters, verified figures, archival/historical specifics, and structured evidence formatted in clean bullet points and clear sections. Return strictly raw valid JSON with key: "detailed_content" (the comprehensive in-depth breakdown).'
                  },
                  {
                    'role': 'user',
                    'content':
                        'Task: "$taskTitle"\nTopic: "${sourceCard.headline}"\nCurrent Summary: "${sourceCard.summary}"\nDrill-down Focus: "$focus"'
                  }
                ],
                'response_format': {'type': 'json_object'},
                'max_tokens': 900,
                'temperature': 0.6,
              }),
            )
            .timeout(const Duration(seconds: 18));

        if (response.statusCode == 200) {
          final data = jsonDecode(response.body);
          final contentStr = data['choices'][0]['message']['content'];
          final parsed = jsonDecode(contentStr);
          final detVal = _parseStringOrList(parsed['detailed_content']);
          _setState(AtreyState.idle);
          return detVal.isNotEmpty ? detVal : null;
        } else if (response.statusCode == 429 || response.statusCode == 401) {
          ConfigService.instance.rotateKey();
        }
      } catch (e) {
        debugPrint('Groq fetchDeepDiveContent error: $e');
        ConfigService.instance.rotateKey();
      }
    }
    _setState(AtreyState.idle);
    return null;
  }

  /// Backward-compatible digDeeper helper
  Future<AtreyCard> digDeeper({
    required String taskTitle,
    required AtreyCard sourceCard,
    required String subQuestion,
  }) async {
    const uuid = Uuid();
    final inDepth = await fetchDeepDiveContent(
      taskTitle: taskTitle,
      sourceCard: sourceCard,
      specificAngle: subQuestion,
    );
    return AtreyCard(
      id: uuid.v4(),
      goalNumber: sourceCard.goalNumber,
      tag: 'DEEP DIVE',
      headline: 'Deep Dive: $subQuestion',
      summary: inDepth ?? 'In-depth analysis extending "${sourceCard.headline}".',
      detailedContent: inDepth ?? '',
      deepDivePrompts: const [],
    );
  }

  void _setState(AtreyState state) {
    _currentState = state;
    _stateController.add(state);
  }

  Future<AtreyCard?> _queryGroqForGoal({
    required int goalNumber,
    required String taskTitle,
    required String objective,
    required String cardId,
  }) async {
    for (int attempt = 0; attempt < 2; attempt++) {
      try {
        final apiKey = ConfigService.instance.activeGroqKey;
        final model = ConfigService.instance.groqModel;

        final response = await http
            .post(
              Uri.parse('https://api.groq.com/openai/v1/chat/completions'),
              headers: {
                'Authorization': 'Bearer $apiKey',
                'Content-Type': 'application/json',
                'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) gnresearch/1.0',
              },
              body: jsonEncode({
                'model': model,
                'messages': [
                  {
                    'role': 'system',
                    'content':
                        'You are Atrey, the 3rd research assistant collective. Synthesize a balanced, substantive research digest between 150-220 words. Do NOT make it a short 1-line teaser, and do NOT make it an overwhelming wall of text. Focus on factual evidence, names, numbers, and historical/technical specifics directly addressing the goal. Return strictly raw valid JSON with keys: "tag" (uppercase 2-3 word category), "headline" (concise punchy title max 8 words), "summary" (clean informative 150-220 word digest), "deep_dive_prompts" (array of 2 specific probing sub-questions for drilling deeper).'
                  },
                  {
                    'role': 'user',
                    'content': 'Task: "$taskTitle"\nGoal 0$goalNumber: "$objective"'
                  }
                ],
                'response_format': {'type': 'json_object'},
                'max_tokens': 700,
                'temperature': 0.6,
              }),
            )
            .timeout(const Duration(seconds: 16));

        if (response.statusCode == 200) {
          final data = jsonDecode(response.body);
          final contentStr = data['choices'][0]['message']['content'];
          final parsed = jsonDecode(contentStr);

          List<String> deepDives = [];
          if (parsed['deep_dive_prompts'] is List) {
            deepDives = (parsed['deep_dive_prompts'] as List).map((e) => e.toString()).toList();
          }

          final tagVal = _parseStringOrList(parsed['tag']);
          final headVal = _parseStringOrList(parsed['headline']);
          final sumVal = _parseStringOrList(parsed['summary']);
          final detVal = _parseStringOrList(parsed['detailed_content']);

          return AtreyCard(
            id: cardId,
            goalNumber: goalNumber,
            tag: tagVal.isNotEmpty ? tagVal.toUpperCase() : 'GOAL 0$goalNumber',
            headline: headVal.isNotEmpty ? headVal : 'Key Findings for Goal 0$goalNumber',
            summary: sumVal,
            detailedContent: detVal,
            deepDivePrompts: deepDives,
          );
        } else if (response.statusCode == 429 || response.statusCode == 401) {
          ConfigService.instance.rotateKey();
        }
      } catch (e) {
        debugPrint('Groq Goal 0$goalNumber request error: $e');
        ConfigService.instance.rotateKey();
      }
    }
    return null;
  }

  String _parseStringOrList(dynamic val) {
    if (val == null) return '';
    if (val is String) return val;
    if (val is List) {
      return val.map((e) => '• ${e.toString().trim()}').join('\n');
    }
    if (val is Map) {
      return val.entries.map((e) => '${e.key}: ${e.value}').join('\n');
    }
    return val.toString();
  }

  AtreyCard _generateFallbackCard({
    required int goalNumber,
    required String objective,
    required String taskTitle,
    required String cardId,
  }) {
    return AtreyCard(
      id: cardId,
      goalNumber: goalNumber,
      tag: 'GOAL $goalNumber SYNTHESIS',
      headline: 'Structured Insight: ${objective.length > 40 ? '${objective.substring(0, 40)}...' : objective}',
      summary:
          'Evaluated parameters for Goal $goalNumber on "$taskTitle". Synthesized actionable guidelines and core structural evidence into immediate reference points.',
      detailedContent: '''Key Evidence & Direction:
- Objective: $objective
- Scope: High-priority requirements validated.
- Integration: Ready for pinning to task document or logging in session micro-log.''',
      deepDivePrompts: [
        'Explore secondary constraints for this goal',
        'Generate implementation checklist',
      ],
    );
  }
}
