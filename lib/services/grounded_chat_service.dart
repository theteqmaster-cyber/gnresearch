import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:uuid/uuid.dart';
import '../models/workspace_project.dart';
import 'config_service.dart';
import 'database_service.dart';
import 'rag_index_service.dart';
import 'workspace_mirror_service.dart';

class GroundedStreamEvent {
  final String type; // 'citations' | 'delta' | 'done' | 'error'
  final String text;
  final List<GroundedCitation> citations;
  final String modelUsed;

  const GroundedStreamEvent({
    required this.type,
    this.text = '',
    this.citations = const [],
    this.modelUsed = '',
  });
}

/// mRead-inspired Grounded Cross-Project AI Chat with live SSE streaming & SQLite history.
class GroundedChatService {
  static final GroundedChatService instance = GroundedChatService._internal();
  GroundedChatService._internal();

  static const _uuid = Uuid();

  /// Streams a grounded answer strictly backed by gnresearch manifests & markdown chunks.
  Stream<GroundedStreamEvent> streamGroundedReply({
    required String sessionId,
    required String prompt,
    required List<String> pinnedFolders,
    required String preferredModel,
    required List<GroundedMessage> priorMessages,
  }) async* {
    final apiKey = ConfigService.instance.activeGroqKey;
    if (apiKey.isEmpty) {
      yield const GroundedStreamEvent(
        type: 'error',
        text:
            'No GROQ_API_KEY detected. Add GROQ_API_KEY to ~/.env or click API Key Settings.',
      );
      return;
    }

    // 1. Retrieve grounded BM25 chunks + compact catalog overview
    final projects = WorkspaceMirrorService.instance.projects.value;
    final hits = RagIndexService.instance.retrieve(
      query: prompt,
      pinnedFolders: pinnedFolders,
      topK: 8,
    );

    final citations = hits.map((pair) {
      final ch = pair.$1;
      final excerpt = ch.text.replaceAll('\n', ' ').trim();
      return GroundedCitation(
        projectFolder: ch.projectFolder,
        projectName: ch.projectName,
        sourceFile: ch.sourceFile,
        fullPath: ch.fullPath,
        score: pair.$2,
        excerpt: excerpt.length > 140 ? '${excerpt.substring(0, 140)}...' : excerpt,
      );
    }).toList();

    yield GroundedStreamEvent(type: 'citations', citations: citations);

    final catalogText = RagIndexService.instance.buildCompactCatalogOverview(projects);
    final evidenceBuf = StringBuffer();
    for (int i = 0; i < hits.length; i++) {
      final ch = hits[i].$1;
      evidenceBuf.writeln(
          '--- SOURCE [${i + 1}]: ${ch.projectFolder}/${ch.sourceFile} (Project: ${ch.projectName}) ---');
      evidenceBuf.writeln(ch.text);
      evidenceBuf.writeln();
    }

    final scopeNote = pinnedFolders.isEmpty
        ? 'Scope: All projects in ~/Desktop/gnresearch.'
        : 'Scope: Pinned focus projects [${pinnedFolders.join(", ")}].';

    final systemPrompt = '''
You are the gnresearch Grounded R&D Architect — powered by live local workspace intelligence.
Your job is to help the user inspect existing projects, recall exact engineering solutions, check completion status, and plan ambitious new projects by reusing verified components already built inside gnresearch.

STRICT GROUNDING RULES:
1. Ground every factual claim about the user's projects ONLY in the LIVE CATALOG and RETRIEVED EVIDENCE below.
2. Cite exact folders/files inline like `[tv casty/.gnresearch.json]` or `[eyeC/README.md]` whenever referencing project details.
3. Never invent files, metrics, or features that are not in the evidence. If a folder has no manifest yet, say so honestly.
4. When planning a new project, explicitly map out which existing gnresearch modules/patterns can be reused and what new gaps must be built.
5. Be concise, practical, and structured (bullet points, crisp headers). Strictly avoid emojis.

$scopeNote

$catalogText

RETRIEVED GROUNDED EVIDENCE:
$evidenceBuf
''';

    // Build message history (last 4 prior turns within TPM headroom, matching mRead)
    final messages = <Map<String, String>>[
      {'role': 'system', 'content': systemPrompt},
    ];
    final recent = priorMessages.length > 6
        ? priorMessages.sublist(priorMessages.length - 6)
        : priorMessages;
    for (final m in recent) {
      final trimmed = m.content.length > 1800
          ? '${m.content.substring(0, 1800)}...'
          : m.content;
      messages.add({'role': m.role, 'content': trimmed});
    }
    messages.add({'role': 'user', 'content': prompt});

    // Save user prompt immediately to SQLite
    final userMsg = GroundedMessage(
      id: _uuid.v4(),
      sessionId: sessionId,
      role: 'user',
      content: prompt,
      model: preferredModel,
      createdAt: DateTime.now(),
    );
    DatabaseService.instance.insertGroundedMessage(userMsg);

    // 2. Stream via Groq SSE with automatic rate-limit model fallback
    final modelOrder = ConfigService.instance.getFallbackModelOrder(preferredModel);
    String lastError = '';
    String fullReply = '';
    String usedModel = preferredModel;

    for (final modelId in modelOrder) {
      usedModel = modelId;
      fullReply = '';
      lastError = '';

      final client = HttpClient();
      client.connectionTimeout = const Duration(seconds: 20);
      try {
        final req = await client.postUrl(
          Uri.parse('https://api.groq.com/openai/v1/chat/completions'),
        );
        req.headers.set('Authorization', 'Bearer ${ConfigService.instance.activeGroqKey}');
        req.headers.set('Content-Type', 'application/json');
        req.headers.set('Accept', 'text/event-stream');

        final payload = <String, dynamic>{
          'model': modelId,
          'messages': messages,
          'stream': true,
          'temperature': 0.35,
          'max_tokens': 1600,
        };
        req.add(utf8.encode(jsonEncode(payload)));

        final resp = await req.close().timeout(const Duration(seconds: 45));
        if (resp.statusCode != 200) {
          final errBody = await resp.transform(utf8.decoder).join();
          lastError = _extractGroqError(errBody, resp.statusCode);
          if (resp.statusCode == 429 || resp.statusCode == 401 || resp.statusCode == 404) {
            ConfigService.instance.rotateKey();
            client.close(force: true);
            continue;
          }
          client.close(force: true);
          break;
        }

        // Parse SSE stream line-by-line
        await for (final line in resp.transform(utf8.decoder).transform(const LineSplitter())) {
          final trimmed = line.trim();
          if (trimmed.isEmpty) continue;
          if (trimmed == 'data: [DONE]') break;
          if (trimmed.startsWith('data: ')) {
            try {
              final chunk = jsonDecode(trimmed.substring(6));
              if (chunk is Map) {
                if (chunk['error'] != null) {
                  lastError = chunk['error']['message']?.toString() ?? 'Stream error';
                  break;
                }
                final choices = chunk['choices'];
                if (choices is List && choices.isNotEmpty) {
                  final delta = choices[0]['delta']?['content']?.toString() ?? '';
                  if (delta.isNotEmpty) {
                    fullReply += delta;
                    yield GroundedStreamEvent(
                      type: 'delta',
                      text: delta,
                      modelUsed: modelId,
                    );
                  }
                }
              }
            } catch (_) {}
          }
        }

        client.close();
        if (fullReply.isNotEmpty && lastError.isEmpty) {
          break;
        }
      } catch (e) {
        lastError = e.toString();
        client.close(force: true);
      }
    }

    if (fullReply.isEmpty) {
      yield GroundedStreamEvent(
        type: 'error',
        text: lastError.isNotEmpty ? lastError : 'Failed to receive response from Groq API.',
      );
      return;
    }

    // Persist assistant reply + exact citations
    final assistantMsg = GroundedMessage(
      id: _uuid.v4(),
      sessionId: sessionId,
      role: 'assistant',
      content: fullReply,
      citations: citations,
      model: usedModel,
      createdAt: DateTime.now(),
    );
    DatabaseService.instance.insertGroundedMessage(assistantMsg);

    yield GroundedStreamEvent(
      type: 'done',
      text: fullReply,
      citations: citations,
      modelUsed: usedModel,
    );
  }

  String _extractGroqError(String rawBody, int statusCode) {
    try {
      final decoded = jsonDecode(rawBody);
      if (decoded is Map && decoded['error']?['message'] != null) {
        return 'HTTP $statusCode: ${decoded['error']['message']}';
      }
    } catch (_) {}
    return 'HTTP $statusCode: ${rawBody.length > 180 ? rawBody.substring(0, 180) : rawBody}';
  }
}

