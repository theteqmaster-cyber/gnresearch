import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../core/app_icons.dart';
import '../core/theme.dart';
import '../models/workspace_project.dart';
import '../services/config_service.dart';
import '../services/database_service.dart';
import '../services/grounded_chat_service.dart';
import '../services/rag_index_service.dart';
import '../services/workspace_mirror_service.dart';
import '../services/workspace_telemetry_service.dart';
import '../widgets/lab_brand_mark.dart';
import '../widgets/rich_markdown_view.dart';

/// Grounded AI Engineering Studio v3.0:
/// - True Rich Markdown + Syntax-Tinted Code Cards with 1-click Copy
/// - Searchable Context Scope Pinboard (pin up to 4 projects)
/// - Interactive Right-Side Citation Peek Drawer (inspect matched source chunks & files)
class GroundedChatRoom extends StatefulWidget {
  final String? initialPinnedFolder;
  final ValueChanged<String> onOpenProjectFolder;
  final ValueChanged<String>? onToast;

  const GroundedChatRoom({
    super.key,
    this.initialPinnedFolder,
    required this.onOpenProjectFolder,
    this.onToast,
  });

  @override
  State<GroundedChatRoom> createState() => _GroundedChatRoomState();
}

class _GroundedChatRoomState extends State<GroundedChatRoom> {
  final _promptCtrl = TextEditingController();
  final _scopeSearchCtrl = TextEditingController();
  final _scrollCtrl = ScrollController();

  List<GroundedSession> _sessions = [];
  GroundedSession? _activeSession;
  List<GroundedMessage> _messages = [];
  List<String> _pinnedFolders = [];
  String _selectedModel = ConfigService.instance.groqModel;

  bool _streaming = false;
  String _streamingText = '';
  List<GroundedCitation> _streamingCitations = [];
  String _streamingModel = '';
  int? _lastLatencyMs;
  StreamSubscription<GroundedStreamEvent>? _sub;

  // Interactive right-side Source Peek Drawer
  GroundedCitation? _peekCitation;
  String _peekFullPreview = '';

  @override
  void initState() {
    super.initState();
    _loadSessions(pinFolder: widget.initialPinnedFolder);
  }

  @override
  void didUpdateWidget(covariant GroundedChatRoom oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.initialPinnedFolder != null &&
        widget.initialPinnedFolder != oldWidget.initialPinnedFolder) {
      _pinOnlyFolder(widget.initialPinnedFolder!);
    }
  }

  @override
  void dispose() {
    _sub?.cancel();
    _promptCtrl.dispose();
    _scopeSearchCtrl.dispose();
    _scrollCtrl.dispose();
    super.dispose();
  }

  void _toast(String msg) {
    if (widget.onToast != null) {
      widget.onToast!(msg);
    } else if (mounted) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));
    }
  }

  void _loadSessions({String? pinFolder}) {
    final list = DatabaseService.instance.listGroundedSessions();
    if (list.isEmpty) {
      final created = DatabaseService.instance.createGroundedSession(
        title: pinFolder != null ? 'Focus: $pinFolder' : 'R&D Architect Thread',
        pinnedFolders: pinFolder != null ? [pinFolder] : const [],
        model: _selectedModel,
      );
      _sessions = [created];
      _selectSession(created);
    } else {
      _sessions = list;
      _selectSession(list.first);
      if (pinFolder != null && !_pinnedFolders.contains(pinFolder)) {
        _pinOnlyFolder(pinFolder);
      }
    }
  }

  void _selectSession(GroundedSession s) {
    setState(() {
      _activeSession = s;
      _pinnedFolders = List<String>.from(s.pinnedFolders);
      _selectedModel = ConfigService.availableModels.any((m) => m.id == s.model)
          ? s.model
          : ConfigService.availableModels.first.id;
      _messages = DatabaseService.instance.getGroundedMessages(s.id);
      _peekCitation = null;
    });
    _scrollToBottom();
  }

  void _createNewSession() {
    final created = DatabaseService.instance.createGroundedSession(
      title: 'New R&D Thread',
      pinnedFolders: _pinnedFolders,
      model: _selectedModel,
    );
    _sessions = DatabaseService.instance.listGroundedSessions();
    _selectSession(created);
  }

  void _pinOnlyFolder(String folder) {
    setState(() => _pinnedFolders = [folder]);
    if (_activeSession != null) {
      DatabaseService.instance.updateGroundedSession(
        sessionId: _activeSession!.id,
        pinnedFolders: _pinnedFolders,
      );
    }
  }

  void _togglePin(String folder) {
    final next = List<String>.from(_pinnedFolders);
    if (next.contains(folder)) {
      next.remove(folder);
    } else {
      if (next.length >= 4) next.removeAt(0);
      next.add(folder);
    }
    setState(() => _pinnedFolders = next);
    if (_activeSession != null) {
      DatabaseService.instance.updateGroundedSession(
        sessionId: _activeSession!.id,
        pinnedFolders: next,
      );
    }
  }

  void _openCitationPeek(GroundedCitation cite) {
    setState(() {
      _peekCitation = cite;
      _peekFullPreview = cite.fullPath.isNotEmpty
          ? WorkspaceTelemetryService.instance.readSafePreview(cite.fullPath)
          : cite.excerpt;
    });
  }

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollCtrl.hasClients) {
        _scrollCtrl.animateTo(
          _scrollCtrl.position.maxScrollExtent + 120,
          duration: const Duration(milliseconds: 220),
          curve: Curves.easeOut,
        );
      }
    });
  }

  Future<void> _sendPrompt([String? overrideText]) async {
    if (_streaming || _activeSession == null) return;
    final text = (overrideText ?? _promptCtrl.text).trim();
    if (text.isEmpty) return;
    _promptCtrl.clear();

    // Auto-title fresh thread from first prompt
    if (_messages.isEmpty) {
      final shortTitle = text.length > 34 ? '${text.substring(0, 34)}...' : text;
      DatabaseService.instance.updateGroundedSession(
        sessionId: _activeSession!.id,
        title: shortTitle,
      );
      _sessions = DatabaseService.instance.listGroundedSessions();
    }

    final prior = List<GroundedMessage>.from(_messages);
    final optimisticUser = GroundedMessage(
      id: 'tmp_${DateTime.now().millisecondsSinceEpoch}',
      sessionId: _activeSession!.id,
      role: 'user',
      content: text,
      model: _selectedModel,
      createdAt: DateTime.now(),
    );

    final sw = Stopwatch()..start();
    setState(() {
      _messages = [..._messages, optimisticUser];
      _streaming = true;
      _streamingText = '';
      _streamingCitations = [];
      _streamingModel = _selectedModel;
    });
    _scrollToBottom();

    _sub?.cancel();
    _sub = GroundedChatService.instance
        .streamGroundedReply(
          sessionId: _activeSession!.id,
          prompt: text,
          pinnedFolders: _pinnedFolders,
          preferredModel: _selectedModel,
          priorMessages: prior,
        )
        .listen(
      (ev) {
        if (!mounted) return;
        if (ev.type == 'citations') {
          setState(() => _streamingCitations = ev.citations);
        } else if (ev.type == 'delta') {
          setState(() {
            _streamingText += ev.text;
            if (ev.modelUsed.isNotEmpty) _streamingModel = ev.modelUsed;
          });
          _scrollToBottom();
        } else if (ev.type == 'done') {
          sw.stop();
          setState(() {
            _streaming = false;
            _lastLatencyMs = sw.elapsedMilliseconds;
            _messages = DatabaseService.instance.getGroundedMessages(_activeSession!.id);
            _sessions = DatabaseService.instance.listGroundedSessions();
          });
          _scrollToBottom();
        } else if (ev.type == 'error') {
          sw.stop();
          setState(() {
            _streaming = false;
            _messages = DatabaseService.instance.getGroundedMessages(_activeSession!.id);
          });
          _toast(ev.text);
        }
      },
      onError: (e) {
        if (!mounted) return;
        setState(() => _streaming = false);
        _toast('Stream error: $e');
      },
    );
  }

  Future<void> _openApiKeyDialog() async {
    final p = AppTheme.palette;
    final ctrl = TextEditingController();
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: p.surface,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(15),
          side: BorderSide(color: p.borderStrong),
        ),
        title: Text('Groq API Key Settings',
            style: TextStyle(color: p.textPrimary, fontWeight: FontWeight.w800, fontSize: 16)),
        content: SizedBox(
          width: 400,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Active source: ${ConfigService.instance.keySource}',
                style: TextStyle(fontSize: 12, color: p.emerald, fontFamily: 'monospace'),
              ),
              const SizedBox(height: 10),
              TextField(
                controller: ctrl,
                obscureText: true,
                style: TextStyle(color: p.textPrimary, fontSize: 12.5),
                decoration: InputDecoration(
                  hintText: 'Optional override GROQ_API_KEY (gsk_...)',
                  hintStyle: TextStyle(color: p.textMuted, fontSize: 12),
                  filled: true,
                  fillColor: p.bg,
                  border: OutlineInputBorder(borderRadius: BorderRadius.circular(9)),
                ),
              ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: Text('Close', style: TextStyle(color: p.textSecondary)),
          ),
          ElevatedButton(
            onPressed: () => Navigator.pop(ctx, true),
            style: ElevatedButton.styleFrom(backgroundColor: p.sky, foregroundColor: Colors.white),
            child: const Text('Save Key'),
          ),
        ],
      ),
    );
    if (ok == true && ctrl.text.trim().isNotEmpty) {
      await ConfigService.instance.setCustomApiKey(ctrl.text.trim());
      _toast('Saved Groq API key to vault/config.json');
      setState(() {});
    }
  }

  @override
  Widget build(BuildContext context) {
    final p = AppTheme.palette;
    final projects = WorkspaceMirrorService.instance.projects.value;
    final scopeQ = _scopeSearchCtrl.text.trim().toLowerCase();
    final filteredScope = scopeQ.isEmpty
        ? projects
        : projects
            .where((pr) =>
                pr.displayName.toLowerCase().contains(scopeQ) ||
                pr.folderName.toLowerCase().contains(scopeQ))
            .toList();

    return Padding(
      padding: const EdgeInsets.fromLTRB(18, 14, 18, 14),
      child: Row(
        children: [
          // LEFT SIDEBAR: THREADS + SEARCHABLE CONTEXT SCOPE PINBOARD
          SizedBox(
            width: 264,
            child: Column(
              children: [
                // THREADS
                Expanded(
                  flex: 4,
                  child: Container(
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: p.surface,
                      borderRadius: BorderRadius.circular(14),
                      border: Border.all(color: p.border),
                    ),
                    child: Column(
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(
                              'THREADS',
                              style: TextStyle(
                                fontSize: 10,
                                fontWeight: FontWeight.w800,
                                letterSpacing: 1.0,
                                color: p.textMuted,
                              ),
                            ),
                            InkWell(
                              onTap: _createNewSession,
                              borderRadius: BorderRadius.circular(7),
                              child: Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                decoration: BoxDecoration(
                                  color: p.accentPrimary.withValues(alpha: 0.16),
                                  borderRadius: BorderRadius.circular(7),
                                  border: Border.all(color: p.accentPrimary.withValues(alpha: 0.45)),
                                ),
                                child: Text(
                                  '+ New',
                                  style: TextStyle(
                                    fontSize: 10.5,
                                    fontWeight: FontWeight.w800,
                                    color: p.accentPrimary,
                                  ),
                                ),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 8),
                        Expanded(
                          child: ListView.builder(
                            itemCount: _sessions.length,
                            itemBuilder: (_, i) {
                              final s = _sessions[i];
                              final active = _activeSession?.id == s.id;
                              return InkWell(
                                onTap: () => _selectSession(s),
                                borderRadius: BorderRadius.circular(9),
                                child: Container(
                                  margin: const EdgeInsets.only(bottom: 4),
                                  padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 8),
                                  decoration: BoxDecoration(
                                    color: active
                                        ? p.accentPrimary.withValues(alpha: 0.14)
                                        : Colors.transparent,
                                    borderRadius: BorderRadius.circular(9),
                                    border: Border.all(
                                      color: active
                                          ? p.accentPrimary.withValues(alpha: 0.45)
                                          : Colors.transparent,
                                    ),
                                  ),
                                  child: Row(
                                    children: [
                                      Expanded(
                                        child: Column(
                                          crossAxisAlignment: CrossAxisAlignment.start,
                                          children: [
                                            Text(
                                              s.title,
                                              maxLines: 1,
                                              overflow: TextOverflow.ellipsis,
                                              style: TextStyle(
                                                fontSize: 12,
                                                fontWeight:
                                                    active ? FontWeight.w700 : FontWeight.w500,
                                                color: p.textPrimary,
                                              ),
                                            ),
                                            Text(
                                              '${s.messageCount} msgs · ${WorkspaceTelemetryService.formatRelativeTime(s.updatedAt)}',
                                              style: TextStyle(fontSize: 10, color: p.textMuted),
                                            ),
                                          ],
                                        ),
                                      ),
                                      if (_sessions.length > 1)
                                        IconButton(
                                          onPressed: () {
                                            DatabaseService.instance.deleteGroundedSession(s.id);
                                            _loadSessions();
                                          },
                                          icon: Icon(AppIcons.trash, size: 13.5, color: p.textMuted),
                                          visualDensity: VisualDensity.compact,
                                        ),
                                    ],
                                  ),
                                ),
                              );
                            },
                          ),
                        ),
                      ],
                    ),
                  ),
                ),

                const SizedBox(height: 12),

                // SEARCHABLE CONTEXT SCOPE PINBOARD
                Expanded(
                  flex: 6,
                  child: Container(
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: p.surface,
                      borderRadius: BorderRadius.circular(14),
                      border: Border.all(color: p.border),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(
                              'CONTEXT SCOPE',
                              style: TextStyle(
                                fontSize: 10,
                                fontWeight: FontWeight.w800,
                                letterSpacing: 1.0,
                                color: p.textMuted,
                              ),
                            ),
                            if (_pinnedFolders.isNotEmpty)
                              InkWell(
                                onTap: () {
                                  setState(() => _pinnedFolders = []);
                                  if (_activeSession != null) {
                                    DatabaseService.instance.updateGroundedSession(
                                      sessionId: _activeSession!.id,
                                      pinnedFolders: const [],
                                    );
                                  }
                                },
                                child: Text(
                                  'Clear (${_pinnedFolders.length})',
                                  style: TextStyle(
                                    fontSize: 10.5,
                                    fontWeight: FontWeight.w700,
                                    color: p.rose,
                                  ),
                                ),
                              ),
                          ],
                        ),
                        const SizedBox(height: 4),
                        Text(
                          _pinnedFolders.isEmpty
                              ? 'All ${projects.length} folders (pin up to 4)'
                              : 'Focused on ${_pinnedFolders.length} pinned project(s)',
                          style: TextStyle(fontSize: 10.5, color: p.textMuted),
                        ),
                        const SizedBox(height: 7),
                        SizedBox(
                          height: 32,
                          child: TextField(
                            controller: _scopeSearchCtrl,
                            onChanged: (_) => setState(() {}),
                            style: TextStyle(fontSize: 11.5, color: p.textPrimary),
                            decoration: InputDecoration(
                              isDense: true,
                              prefixIcon: Icon(AppIcons.search, size: 13.5, color: p.textMuted),
                              hintText: 'Filter projects to pin...',
                              hintStyle: TextStyle(fontSize: 11, color: p.textMuted),
                              filled: true,
                              fillColor: p.bg,
                              contentPadding: const EdgeInsets.symmetric(vertical: 6),
                              border: OutlineInputBorder(
                                borderRadius: BorderRadius.circular(8),
                                borderSide: BorderSide(color: p.border),
                              ),
                              enabledBorder: OutlineInputBorder(
                                borderRadius: BorderRadius.circular(8),
                                borderSide: BorderSide(color: p.border),
                              ),
                            ),
                          ),
                        ),
                        const SizedBox(height: 7),
                        Expanded(
                          child: ListView.builder(
                            itemCount: filteredScope.length,
                            itemBuilder: (_, idx) {
                              final pr = filteredScope[idx];
                              final pinned = _pinnedFolders.contains(pr.folderName);
                              final col = p.categoryColor(pr.category);
                              return InkWell(
                                onTap: () => _togglePin(pr.folderName),
                                borderRadius: BorderRadius.circular(7),
                                child: Container(
                                  margin: const EdgeInsets.only(bottom: 3),
                                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),
                                  decoration: BoxDecoration(
                                    color: pinned
                                        ? col.withValues(alpha: p.isDark ? 0.16 : 0.10)
                                        : Colors.transparent,
                                    borderRadius: BorderRadius.circular(7),
                                    border: Border.all(
                                      color: pinned ? col.withValues(alpha: 0.5) : Colors.transparent,
                                    ),
                                  ),
                                  child: Row(
                                    children: [
                                      Icon(
                                        pinned ? AppIcons.pinFilled : AppIcons.pin,
                                        size: 13,
                                        color: pinned ? col : p.textMuted,
                                      ),
                                      const SizedBox(width: 7),
                                      Expanded(
                                        child: Text(
                                          pr.displayName,
                                          maxLines: 1,
                                          overflow: TextOverflow.ellipsis,
                                          style: TextStyle(
                                            fontSize: 11.5,
                                            fontWeight:
                                                pinned ? FontWeight.w700 : FontWeight.w500,
                                            color: pinned ? p.textPrimary : p.textSecondary,
                                          ),
                                        ),
                                      ),
                                    ],
                                  ),
                                ),
                              );
                            },
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),

          const SizedBox(width: 14),

          // CENTER: GROUNDED ENGINEERING CHAT STUDIO
          Expanded(
            child: Column(
              children: [
                // STUDIO HEADER
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
                  decoration: BoxDecoration(
                    color: p.surface,
                    borderRadius: BorderRadius.circular(14),
                    border: Border.all(color: p.border),
                  ),
                  child: Row(
                    children: [
                      Icon(AppIcons.chat, size: 18, color: p.sky),
                      const SizedBox(width: 9),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'Grounded R&D Architect',
                              style: TextStyle(
                                fontSize: 15,
                                fontWeight: FontWeight.w800,
                                color: p.textPrimary,
                              ),
                            ),
                            Text(
                              _pinnedFolders.isEmpty
                                  ? 'BM25 retrieval over all ${projects.length} mirrored folders'
                                  : 'Pinned scope: ${_pinnedFolders.join(", ")}',
                              style: TextStyle(fontSize: 11, color: p.textMuted),
                              overflow: TextOverflow.ellipsis,
                            ),
                          ],
                        ),
                      ),
                      LabBadge(
                        label:
                            'BM25: ${RagIndexService.instance.chunkCount.value} chunks / ${RagIndexService.instance.indexedDocCount.value} docs',
                        color: p.emerald,
                      ),
                      const SizedBox(width: 8),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 9),
                        decoration: BoxDecoration(
                          color: p.bg,
                          borderRadius: BorderRadius.circular(9),
                          border: Border.all(color: p.border),
                        ),
                        child: DropdownButtonHideUnderline(
                          child: DropdownButton<String>(
                            value: _selectedModel,
                            dropdownColor: p.surfaceElevated,
                            style: TextStyle(
                              fontSize: 11.5,
                              fontWeight: FontWeight.w700,
                              color: p.textPrimary,
                            ),
                            items: ConfigService.availableModels
                                .map((m) => DropdownMenuItem(
                                      value: m.id,
                                      child: Text('${m.badge} · ${m.id.split("/").last}'),
                                    ))
                                .toList(),
                            onChanged: (v) {
                              if (v == null) return;
                              setState(() => _selectedModel = v);
                              ConfigService.instance.setGroqModel(v);
                              if (_activeSession != null) {
                                DatabaseService.instance.updateGroundedSession(
                                  sessionId: _activeSession!.id,
                                  model: v,
                                );
                              }
                            },
                          ),
                        ),
                      ),
                      const SizedBox(width: 6),
                      IconButton(
                        tooltip: 'Groq API Key Settings',
                        onPressed: _openApiKeyDialog,
                        icon: Icon(AppIcons.key, size: 16, color: p.textSecondary),
                        visualDensity: VisualDensity.compact,
                      ),
                    ],
                  ),
                ),

                const SizedBox(height: 12),

                // MESSAGES CANVAS
                Expanded(
                  child: Container(
                    decoration: BoxDecoration(
                      color: p.surface,
                      borderRadius: BorderRadius.circular(14),
                      border: Border.all(color: p.border),
                    ),
                    child: (_messages.isEmpty && !_streaming)
                        ? _buildWelcomeState(p)
                        : ListView.builder(
                            controller: _scrollCtrl,
                            padding: const EdgeInsets.all(18),
                            itemCount: _messages.length + (_streaming ? 1 : 0),
                            itemBuilder: (_, idx) {
                              if (_streaming && idx == _messages.length) {
                                return _buildAssistantCard(
                                  content: _streamingText.isEmpty
                                      ? '_Searching BM25 index & streaming grounded reply..._'
                                      : _streamingText,
                                  citations: _streamingCitations,
                                  model: _streamingModel,
                                  isLive: true,
                                  isLatest: true,
                                  p: p,
                                );
                              }
                              final msg = _messages[idx];
                              if (msg.role == 'user') {
                                return _buildUserBubble(msg.content, p);
                              }
                              return _buildAssistantCard(
                                content: msg.content,
                                citations: msg.citations,
                                model: msg.model,
                                timestamp: msg.createdAt,
                                isLive: false,
                                isLatest: idx == _messages.length - 1,
                                p: p,
                              );
                            },
                          ),
                  ),
                ),

                const SizedBox(height: 10),

                // COMPOSER BAR
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                  decoration: BoxDecoration(
                    color: p.surface,
                    borderRadius: BorderRadius.circular(14),
                    border: Border.all(color: p.borderStrong.withValues(alpha: 0.75)),
                  ),
                  child: Row(
                    children: [
                      Expanded(
                        child: TextField(
                          controller: _promptCtrl,
                          enabled: !_streaming,
                          minLines: 1,
                          maxLines: 4,
                          onSubmitted: (_) => _sendPrompt(),
                          style: TextStyle(fontSize: 13.5, color: p.textPrimary),
                          decoration: InputDecoration(
                            border: InputBorder.none,
                            hintText: _pinnedFolders.isEmpty
                                ? 'Ask Grounded AI across all 49 gnresearch projects or plan your next architecture...'
                                : 'Ask strictly about ${_pinnedFolders.join(", ")}...',
                            hintStyle: TextStyle(fontSize: 13, color: p.textMuted),
                          ),
                        ),
                      ),
                      const SizedBox(width: 10),
                      ElevatedButton.icon(
                        onPressed: _streaming ? null : () => _sendPrompt(),
                        icon: Icon(_streaming ? AppIcons.loader : AppIcons.send, size: 15),
                        label: Text(
                          _streaming ? 'Streaming...' : 'Send',
                          style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w700),
                        ),
                        style: ElevatedButton.styleFrom(
                          backgroundColor: p.sky,
                          foregroundColor: Colors.white,
                          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 11),
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),

          // RIGHT COLLAPSIBLE CITATION SOURCE PEEK DRAWER
          if (_peekCitation != null) ...[
            const SizedBox(width: 14),
            SizedBox(
              width: 340,
              child: _buildSourcePeekDrawer(_peekCitation!, p),
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildWelcomeState(LabPalette p) {
    const prompts = [
      'Summarize my top active Flagship & AI builds and their next steps',
      'Compare MCR Core and Wakina architectures across my workspace',
      'Which projects still need manifests or completion sprints?',
      'Design a new Flutter companion reusing patterns from my existing apps',
    ];
    return Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 620),
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const LabBrandMark(size: 48),
              const SizedBox(height: 14),
              Text(
                'Grounded R&D Engineering Studio',
                style: TextStyle(
                  fontSize: 19,
                  fontWeight: FontWeight.w800,
                  color: p.textPrimary,
                ),
              ),
              const SizedBox(height: 6),
              Text(
                'Every answer is strictly grounded in your live .gnresearch.json manifests and local Markdown docs via BM25 — click any citation pill to inspect the exact source chunk.',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 12.8, color: p.textSecondary, height: 1.5),
              ),
              const SizedBox(height: 18),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                alignment: WrapAlignment.center,
                children: prompts
                    .map((q) => InkWell(
                          onTap: () => _sendPrompt(q),
                          borderRadius: BorderRadius.circular(10),
                          child: Container(
                            width: 280,
                            padding: const EdgeInsets.all(11),
                            decoration: BoxDecoration(
                              color: p.surfaceElevated,
                              borderRadius: BorderRadius.circular(10),
                              border: Border.all(color: p.border),
                            ),
                            child: Text(
                              q,
                              style: TextStyle(
                                fontSize: 12,
                                fontWeight: FontWeight.w600,
                                color: p.textPrimary,
                                height: 1.35,
                              ),
                            ),
                          ),
                        ))
                    .toList(),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildUserBubble(String content, LabPalette p) {
    return Align(
      alignment: Alignment.centerRight,
      child: Container(
        margin: const EdgeInsets.only(bottom: 14, left: 80),
        padding: const EdgeInsets.symmetric(horizontal: 15, vertical: 11),
        decoration: BoxDecoration(
          gradient: LinearGradient(
            colors: [
              p.accentPrimary.withValues(alpha: p.isDark ? 0.28 : 0.90),
              p.accentSecondary.withValues(alpha: p.isDark ? 0.24 : 0.85),
            ],
          ),
          borderRadius: const BorderRadius.only(
            topLeft: Radius.circular(14),
            topRight: Radius.circular(14),
            bottomLeft: Radius.circular(14),
            bottomRight: Radius.circular(4),
          ),
          border: Border.all(color: p.accentPrimary.withValues(alpha: 0.45)),
        ),
        child: SelectableText(
          content,
          style: TextStyle(
            fontSize: 13.2,
            fontWeight: FontWeight.w500,
            color: p.isDark ? Colors.white : Colors.white,
            height: 1.45,
          ),
        ),
      ),
    );
  }

  Widget _buildAssistantCard({
    required String content,
    required List<GroundedCitation> citations,
    required String model,
    DateTime? timestamp,
    required bool isLive,
    required bool isLatest,
    required LabPalette p,
  }) {
    return Container(
      margin: const EdgeInsets.only(bottom: 16, right: 24),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: p.surfaceElevated,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(
          color: isLive ? p.sky.withValues(alpha: 0.55) : p.border,
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          RichMarkdownView(markdown: content, onCopyCode: _toast),

          // INTERACTIVE GROUNDED CITATIONS
          if (citations.isNotEmpty) ...[
            const SizedBox(height: 14),
            Divider(color: p.border, height: 1),
            const SizedBox(height: 10),
            Text(
              'GROUNDED SOURCES (CLICK TO PEEK)',
              style: TextStyle(
                fontSize: 9.5,
                fontWeight: FontWeight.w800,
                letterSpacing: 0.9,
                color: p.textMuted,
              ),
            ),
            const SizedBox(height: 7),
            Wrap(
              spacing: 6,
              runSpacing: 6,
              children: citations.map((c) {
                final active = _peekCitation?.fullPath == c.fullPath &&
                    _peekCitation?.sourceFile == c.sourceFile;
                return InkWell(
                  onTap: () => _openCitationPeek(c),
                  borderRadius: BorderRadius.circular(8),
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 5),
                    decoration: BoxDecoration(
                      color: active
                          ? p.sky.withValues(alpha: 0.20)
                          : p.bg,
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(
                        color: active ? p.sky : p.borderStrong.withValues(alpha: 0.7),
                      ),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(AppIcons.document, size: 12, color: p.sky),
                        const SizedBox(width: 5),
                        Text(
                          '${c.projectFolder}/${c.sourceFile}',
                          style: TextStyle(
                            fontSize: 11,
                            fontFamily: 'monospace',
                            fontWeight: FontWeight.w600,
                            color: p.textPrimary,
                          ),
                        ),
                      ],
                    ),
                  ),
                );
              }).toList(),
            ),
          ],

          // TELEMETRY FOOTER + COPY + SMART FOLLOW-UPS
          const SizedBox(height: 10),
          Row(
            children: [
              Text(
                'Model: ${model.isEmpty ? _selectedModel : model}'
                '${isLatest && _lastLatencyMs != null && !isLive ? " · ${(_lastLatencyMs! / 1000).toStringAsFixed(1)}s" : ""}'
                '${citations.isNotEmpty ? " · ${citations.length} sources" : ""}',
                style: TextStyle(
                  fontSize: 10.5,
                  fontFamily: 'monospace',
                  color: p.textMuted,
                ),
              ),
              const Spacer(),
              if (!isLive)
                InkWell(
                  onTap: () {
                    Clipboard.setData(ClipboardData(text: content));
                    _toast('Copied full reply');
                  },
                  borderRadius: BorderRadius.circular(6),
                  child: Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(AppIcons.copy, size: 12, color: p.textMuted),
                        const SizedBox(width: 4),
                        Text('Copy', style: TextStyle(fontSize: 10.5, color: p.textMuted)),
                      ],
                    ),
                  ),
                ),
            ],
          ),

          if (isLatest && !isLive) ...[
            const SizedBox(height: 10),
            Wrap(
              spacing: 6,
              runSpacing: 6,
              children: [
                _followUpChip('Break into concrete build steps', p),
                _followUpChip('Which existing files can I reuse?', p),
                _followUpChip('Identify risks or missing pieces', p),
              ],
            ),
          ],
        ],
      ),
    );
  }

  Widget _followUpChip(String prompt, LabPalette p) {
    return InkWell(
      onTap: () => _sendPrompt(prompt),
      borderRadius: BorderRadius.circular(999),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
        decoration: BoxDecoration(
          color: p.bg,
          borderRadius: BorderRadius.circular(999),
          border: Border.all(color: p.borderStrong.withValues(alpha: 0.7)),
        ),
        child: Text(
          '→ $prompt',
          style: TextStyle(fontSize: 11, fontWeight: FontWeight.w600, color: p.sky),
        ),
      ),
    );
  }

  Widget _buildSourcePeekDrawer(GroundedCitation cite, LabPalette p) {
    return Container(
      decoration: BoxDecoration(
        color: p.surface,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: p.sky.withValues(alpha: 0.55)),
      ),
      clipBehavior: Clip.antiAlias,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 10),
            decoration: BoxDecoration(
              color: p.surfaceElevated,
              border: Border(bottom: BorderSide(color: p.border)),
            ),
            child: Row(
              children: [
                Icon(AppIcons.document, size: 15, color: p.sky),
                const SizedBox(width: 8),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Source Peek',
                        style: TextStyle(
                          fontSize: 12.5,
                          fontWeight: FontWeight.w800,
                          color: p.textPrimary,
                        ),
                      ),
                      Text(
                        '${cite.projectFolder}/${cite.sourceFile}',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontSize: 10.5,
                          fontFamily: 'monospace',
                          color: p.sky,
                        ),
                      ),
                    ],
                  ),
                ),
                IconButton(
                  onPressed: () => setState(() => _peekCitation = null),
                  icon: Icon(AppIcons.close, size: 16, color: p.textMuted),
                  visualDensity: VisualDensity.compact,
                ),
              ],
            ),
          ),

          // Matched Excerpt
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(12),
            color: p.sky.withValues(alpha: p.isDark ? 0.10 : 0.06),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      'BM25 MATCHED EXCERPT',
                      style: TextStyle(
                        fontSize: 9.5,
                        fontWeight: FontWeight.w800,
                        letterSpacing: 0.9,
                        color: p.sky,
                      ),
                    ),
                    LabBadge(label: 'SCORE ${cite.score.toStringAsFixed(1)}', color: p.emerald),
                  ],
                ),
                const SizedBox(height: 6),
                Text(
                  cite.excerpt,
                  style: TextStyle(fontSize: 11.8, color: p.textPrimary, height: 1.45),
                ),
              ],
            ),
          ),

          Divider(color: p.border, height: 1),

          // Full File Preview
          Expanded(
            child: Container(
              width: double.infinity,
              color: p.codeBg,
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(12),
                child: SelectableText(
                  _peekFullPreview,
                  style: TextStyle(
                    fontSize: 11.2,
                    fontFamily: 'monospace',
                    height: 1.5,
                    color: p.codeText,
                  ),
                ),
              ),
            ),
          ),

          // Drawer Footer Actions
          Container(
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(
              color: p.surfaceElevated,
              border: Border(top: BorderSide(color: p.border)),
            ),
            child: Row(
              children: [
                Expanded(
                  child: ElevatedButton.icon(
                    onPressed: () => widget.onOpenProjectFolder(cite.projectFolder),
                    icon: const Icon(AppIcons.mirror, size: 13.5),
                    label: const Text('Open in Mirror', style: TextStyle(fontSize: 11.5)),
                    style: ElevatedButton.styleFrom(
                      backgroundColor: p.sky,
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(vertical: 9),
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                OutlinedButton.icon(
                  onPressed: () => WorkspaceMirrorService.instance.openFile(cite.fullPath),
                  icon: Icon(AppIcons.external, size: 13.5, color: p.textPrimary),
                  label: Text('File', style: TextStyle(fontSize: 11.5, color: p.textPrimary)),
                  style: OutlinedButton.styleFrom(side: BorderSide(color: p.borderStrong)),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
