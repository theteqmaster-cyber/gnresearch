import 'dart:async';
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:uuid/uuid.dart';
import '../core/app_icons.dart';
import '../core/theme.dart';
import '../models/workspace_project.dart';
import '../services/config_service.dart';
import '../services/database_service.dart';
import '../services/grounded_chat_service.dart';
import '../services/rag_index_service.dart';
import '../services/workspace_mirror_service.dart';
import '../widgets/glass_container.dart';
import '../widgets/icon_first_button.dart';

/// mRead-Inspired Grounded Cross-Project AI Architect.
/// Streams live answers grounded strictly in .gnresearch.json manifests + workspace markdown docs.
class GroundedChatRoom extends StatefulWidget {
  final String? initialPinnedFolder;
  final Function(String folderName) onOpenProjectFolder;

  const GroundedChatRoom({
    super.key,
    this.initialPinnedFolder,
    required this.onOpenProjectFolder,
  });

  @override
  State<GroundedChatRoom> createState() => _GroundedChatRoomState();
}

class _GroundedChatRoomState extends State<GroundedChatRoom> {
  final TextEditingController _inputCtrl = TextEditingController();
  final ScrollController _scrollCtrl = ScrollController();

  List<GroundedSession> _sessions = [];
  GroundedSession? _activeSession;
  List<GroundedMessage> _messages = [];
  List<String> _pinnedFolders = [];
  String _selectedModel = ConfigService.instance.groqModel;

  bool _isStreaming = false;
  StreamSubscription<GroundedStreamEvent>? _streamSub;
  String _streamError = '';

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
      _startNewThread(pinned: [widget.initialPinnedFolder!]);
    }
  }

  @override
  void dispose() {
    _streamSub?.cancel();
    _inputCtrl.dispose();
    _scrollCtrl.dispose();
    super.dispose();
  }

  void _loadSessions({String? pinFolder}) {
    final sessions = DatabaseService.instance.listGroundedSessions();
    setState(() {
      _sessions = sessions;
    });

    if (pinFolder != null && pinFolder.isNotEmpty) {
      _startNewThread(pinned: [pinFolder]);
    } else if (sessions.isNotEmpty) {
      _selectSession(sessions.first);
    } else {
      _startNewThread();
    }
  }

  void _startNewThread({List<String> pinned = const []}) {
    _streamSub?.cancel();
    final title = pinned.isNotEmpty
        ? 'Focus: ${pinned.join(", ")}'
        : 'R&D Planning Thread';
    final sess = DatabaseService.instance.createGroundedSession(
      title: title,
      pinnedFolders: pinned,
      model: _selectedModel,
    );
    setState(() {
      _activeSession = sess;
      _pinnedFolders = List.from(pinned);
      _messages = [];
      _isStreaming = false;
      _streamError = '';
      _sessions = DatabaseService.instance.listGroundedSessions();
    });
  }

  void _selectSession(GroundedSession sess) {
    _streamSub?.cancel();
    final msgs = DatabaseService.instance.getGroundedMessages(sess.id);
    setState(() {
      _activeSession = sess;
      _pinnedFolders = List.from(sess.pinnedFolders);
      _selectedModel = sess.model;
      _messages = msgs;
      _isStreaming = false;
      _streamError = '';
    });
    _scrollToBottom();
  }

  void _togglePin(String folderName) {
    setState(() {
      if (_pinnedFolders.contains(folderName)) {
        _pinnedFolders.remove(folderName);
      } else {
        if (_pinnedFolders.length >= 4) _pinnedFolders.removeAt(0);
        _pinnedFolders.add(folderName);
      }
    });
    if (_activeSession != null) {
      DatabaseService.instance.updateGroundedSession(
        sessionId: _activeSession!.id,
        pinnedFolders: _pinnedFolders,
      );
    }
  }

  void _sendPrompt(String raw) {
    final prompt = raw.trim();
    if (prompt.isEmpty || _isStreaming) return;
    _inputCtrl.clear();

    if (_activeSession == null) {
      _startNewThread(pinned: _pinnedFolders);
    }
    final sess = _activeSession!;

    // Auto-title fresh thread on first prompt
    if (_messages.isEmpty) {
      final cleanTitle =
          prompt.length > 44 ? '${prompt.substring(0, 44)}...' : prompt;
      DatabaseService.instance.updateGroundedSession(
        sessionId: sess.id,
        title: cleanTitle,
      );
    }

    final prior = List<GroundedMessage>.from(_messages);
    final userMsg = GroundedMessage(
      id: const Uuid().v4(),
      sessionId: sess.id,
      role: 'user',
      content: prompt,
      model: _selectedModel,
      createdAt: DateTime.now(),
    );
    final assistantPlaceholder = GroundedMessage(
      id: 'streaming_${const Uuid().v4()}',
      sessionId: sess.id,
      role: 'assistant',
      content: '',
      model: _selectedModel,
      createdAt: DateTime.now(),
    );

    setState(() {
      _messages.add(userMsg);
      _messages.add(assistantPlaceholder);
      _isStreaming = true;
      _streamError = '';
    });
    _scrollToBottom();

    _streamSub?.cancel();
    _streamSub = GroundedChatService.instance
        .streamGroundedReply(
          sessionId: sess.id,
          prompt: prompt,
          pinnedFolders: _pinnedFolders,
          preferredModel: _selectedModel,
          priorMessages: prior,
        )
        .listen(
      (ev) {
        if (!mounted) return;
        if (ev.type == 'citations') {
          setState(() {
            _messages[_messages.length - 1] =
                _messages.last.copyWith(citations: ev.citations);
          });
        } else if (ev.type == 'delta') {
          setState(() {
            _messages[_messages.length - 1] = _messages.last.copyWith(
              content: _messages.last.content + ev.text,
              model: ev.modelUsed,
            );
          });
          _scrollToBottom();
        } else if (ev.type == 'done') {
          setState(() {
            _messages[_messages.length - 1] = _messages.last.copyWith(
              content: ev.text,
              citations: ev.citations,
              model: ev.modelUsed,
            );
            _isStreaming = false;
            _sessions = DatabaseService.instance.listGroundedSessions();
          });
          _scrollToBottom();
        } else if (ev.type == 'error') {
          setState(() {
            if (_messages.isNotEmpty && _messages.last.content.isEmpty) {
              _messages.removeLast();
            }
            _isStreaming = false;
            _streamError = ev.text;
          });
        }
      },
      onError: (e) {
        if (!mounted) return;
        setState(() {
          _isStreaming = false;
          _streamError = e.toString();
        });
      },
    );
  }

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollCtrl.hasClients) {
        _scrollCtrl.animateTo(
          _scrollCtrl.position.maxScrollExtent,
          duration: const Duration(milliseconds: 140),
          curve: Curves.easeOut,
        );
      }
    });
  }

  void _showApiKeyDialog() {
    final keyCtrl = TextEditingController();
    showDialog(
      context: context,
      builder: (ctx) => Dialog(
        backgroundColor: Colors.transparent,
        child: GlassContainer(
          width: 440,
          padding: const EdgeInsets.all(20),
          backgroundColor: Colors.white.withValues(alpha: 0.97),
          borderRadius: AppTheme.radiusCard,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Groq API Key Configuration',
                style: TextStyle(fontSize: 15.5, fontWeight: FontWeight.w700, color: AppTheme.textPrimary),
              ),
              const SizedBox(height: 6),
              Text(
                ConfigService.instance.hasGroqKey
                    ? 'Active key detected from: ${ConfigService.instance.keySource}'
                    : 'No key detected. Set GROQ_API_KEY in ~/.env or paste a key below (saved locally in gnresearch_vault/config.json).',
                style: const TextStyle(fontSize: 12, color: AppTheme.textSecondary),
              ),
              const SizedBox(height: 14),
              TextField(
                controller: keyCtrl,
                obscureText: true,
                style: const TextStyle(fontSize: 13),
                decoration: InputDecoration(
                  labelText: 'Optional Override GROQ_API_KEY (gsk_...)',
                  filled: true,
                  fillColor: AppTheme.ceramicBackground,
                  border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(8),
                    borderSide: const BorderSide(color: AppTheme.ceramicBorder),
                  ),
                ),
              ),
              const SizedBox(height: 16),
              Row(
                mainAxisAlignment: MainAxisAlignment.end,
                children: [
                  TextButton(
                    onPressed: () => Navigator.of(ctx).pop(),
                    child: const Text('Close'),
                  ),
                  const SizedBox(width: 8),
                  ElevatedButton(
                    onPressed: () async {
                      if (keyCtrl.text.trim().isNotEmpty) {
                        await ConfigService.instance.setCustomApiKey(keyCtrl.text.trim());
                      }
                      if (ctx.mounted) Navigator.of(ctx).pop();
                      if (mounted) setState(() {});
                    },
                    style: ElevatedButton.styleFrom(
                      backgroundColor: AppTheme.accentSlate,
                      foregroundColor: Colors.white,
                      elevation: 0,
                    ),
                    child: const Text('Save'),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final allProjects = WorkspaceMirrorService.instance.projects.value;
    final chunks = RagIndexService.instance.chunkCount.value;
    final docs = RagIndexService.instance.indexedDocCount.value;

    return Padding(
      padding: const EdgeInsets.fromLTRB(20, 14, 20, 14),
      child: Row(
        children: [
          // --- LEFT RAIL: THREADS & PINNED PROJECT CONTEXT ---
          SizedBox(
            width: 245,
            child: Column(
              children: [
                // Threads Card
                Expanded(
                  flex: 5,
                  child: GlassContainer(
                    padding: const EdgeInsets.all(12),
                    borderRadius: AppTheme.radiusCard,
                    backgroundColor: Colors.white.withValues(alpha: 0.85),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            const Text(
                              'THREADS',
                              style: TextStyle(
                                fontSize: 10,
                                fontWeight: FontWeight.w700,
                                letterSpacing: 0.8,
                                color: AppTheme.textMuted,
                              ),
                            ),
                            InkWell(
                              onTap: () => _startNewThread(),
                              borderRadius: BorderRadius.circular(6),
                              child: Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                decoration: BoxDecoration(
                                  color: AppTheme.accentSlate,
                                  borderRadius: BorderRadius.circular(6),
                                ),
                                child: const Row(
                                  mainAxisSize: MainAxisSize.min,
                                  children: [
                                    Icon(AppIcons.add, size: 12, color: Colors.white),
                                    SizedBox(width: 3),
                                    Text('New', style: TextStyle(fontSize: 10.5, fontWeight: FontWeight.w600, color: Colors.white)),
                                  ],
                                ),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 8),
                        Expanded(
                          child: ListView.builder(
                            itemCount: _sessions.length,
                            itemBuilder: (context, idx) {
                              final s = _sessions[idx];
                              final isSel = _activeSession?.id == s.id;
                              return Padding(
                                padding: const EdgeInsets.only(bottom: 4),
                                child: InkWell(
                                  onTap: () => _selectSession(s),
                                  borderRadius: BorderRadius.circular(8),
                                  child: Container(
                                    padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 7),
                                    decoration: BoxDecoration(
                                      color: isSel ? AppTheme.ceramicBackground : Colors.transparent,
                                      borderRadius: BorderRadius.circular(8),
                                      border: isSel ? Border.all(color: AppTheme.ceramicBorder) : null,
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
                                                  fontSize: 11.5,
                                                  fontWeight: isSel ? FontWeight.w600 : FontWeight.w500,
                                                  color: AppTheme.textPrimary,
                                                ),
                                              ),
                                              Text(
                                                '${s.messageCount} msgs • ${DateFormat('MMM d').format(s.updatedAt)}',
                                                style: const TextStyle(fontSize: 9.5, color: AppTheme.textMuted),
                                              ),
                                            ],
                                          ),
                                        ),
                                        InkWell(
                                          onTap: () {
                                            DatabaseService.instance.deleteGroundedSession(s.id);
                                            _loadSessions();
                                          },
                                          child: const Icon(AppIcons.trash, size: 13, color: AppTheme.textMuted),
                                        ),
                                      ],
                                    ),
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

                const SizedBox(height: 10),

                // Pinned Projects Context Scope (mRead pinnedDocIds pattern)
                Expanded(
                  flex: 6,
                  child: GlassContainer(
                    padding: const EdgeInsets.all(12),
                    borderRadius: AppTheme.radiusCard,
                    backgroundColor: Colors.white.withValues(alpha: 0.85),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            const Text(
                              'CONTEXT SCOPE',
                              style: TextStyle(
                                fontSize: 10,
                                fontWeight: FontWeight.w700,
                                letterSpacing: 0.8,
                                color: AppTheme.textMuted,
                              ),
                            ),
                            if (_pinnedFolders.isNotEmpty)
                              InkWell(
                                onTap: () {
                                  setState(() => _pinnedFolders.clear());
                                  if (_activeSession != null) {
                                    DatabaseService.instance.updateGroundedSession(
                                      sessionId: _activeSession!.id,
                                      pinnedFolders: const [],
                                    );
                                  }
                                },
                                child: const Text(
                                  'All',
                                  style: TextStyle(fontSize: 10.5, fontWeight: FontWeight.w600, color: AppTheme.accentSlate),
                                ),
                              ),
                          ],
                        ),
                        const SizedBox(height: 3),
                        Text(
                          _pinnedFolders.isEmpty
                              ? 'Searching all ${allProjects.length} folders (tap to pin up to 4)'
                              : 'Focused on ${_pinnedFolders.length} pinned project(s)',
                          style: const TextStyle(fontSize: 10, color: AppTheme.textMuted),
                        ),
                        const SizedBox(height: 8),
                        Expanded(
                          child: ListView.builder(
                            itemCount: allProjects.length,
                            itemBuilder: (context, idx) {
                              final pr = allProjects[idx];
                              final pinned = _pinnedFolders.contains(pr.folderName);
                              return Padding(
                                padding: const EdgeInsets.only(bottom: 3),
                                child: InkWell(
                                  onTap: () => _togglePin(pr.folderName),
                                  borderRadius: BorderRadius.circular(6),
                                  child: Container(
                                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 5),
                                    decoration: BoxDecoration(
                                      color: pinned
                                          ? AppTheme.accentSlate.withValues(alpha: 0.1)
                                          : Colors.transparent,
                                      borderRadius: BorderRadius.circular(6),
                                    ),
                                    child: Row(
                                      children: [
                                        Icon(
                                          pinned ? AppIcons.pinFilled : AppIcons.pin,
                                          size: 12,
                                          color: pinned ? AppTheme.accentSlate : AppTheme.textMuted,
                                        ),
                                        const SizedBox(width: 6),
                                        Expanded(
                                          child: Text(
                                            pr.displayName,
                                            maxLines: 1,
                                            overflow: TextOverflow.ellipsis,
                                            style: TextStyle(
                                              fontSize: 11,
                                              fontWeight: pinned ? FontWeight.w700 : FontWeight.w500,
                                              color: pinned ? AppTheme.textPrimary : AppTheme.textSecondary,
                                            ),
                                          ),
                                        ),
                                      ],
                                    ),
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

          // --- MAIN GROUNDED CHAT CANVAS ---
          Expanded(
            child: Column(
              children: [
                // Top Control Strip
                Row(
                  children: [
                    const Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Grounded R&D Architect',
                          style: TextStyle(
                            fontSize: 19,
                            fontWeight: FontWeight.w700,
                            letterSpacing: -0.3,
                            color: AppTheme.textPrimary,
                          ),
                        ),
                        Text(
                          'BM25 retrieval over .gnresearch.json manifests + workspace markdown docs',
                          style: TextStyle(fontSize: 11, color: AppTheme.textMuted),
                        ),
                      ],
                    ),
                    const Spacer(),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 5),
                      decoration: BoxDecoration(
                        color: AppTheme.accentPillBg,
                        borderRadius: BorderRadius.circular(7),
                      ),
                      child: Text(
                        'BM25: $chunks chunks / $docs docs',
                        style: const TextStyle(
                          fontSize: 10.5,
                          fontWeight: FontWeight.w600,
                          color: AppTheme.textSecondary,
                        ),
                      ),
                    ),
                    const SizedBox(width: 8),
                    Container(
                      height: 32,
                      padding: const EdgeInsets.symmetric(horizontal: 10),
                      decoration: BoxDecoration(
                        color: Colors.white,
                        borderRadius: BorderRadius.circular(8),
                        border: Border.all(color: AppTheme.ceramicBorder),
                      ),
                      child: DropdownButtonHideUnderline(
                        child: DropdownButton<String>(
                          value: ConfigService.availableModels.any((m) => m.id == _selectedModel)
                              ? _selectedModel
                              : ConfigService.availableModels.first.id,
                          style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600, color: AppTheme.textPrimary),
                          items: ConfigService.availableModels
                              .map((m) => DropdownMenuItem(value: m.id, child: Text('${m.badge} • ${m.id.split("/").last}')))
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
                    IconFirstButton(
                      icon: AppIcons.key,
                      tooltip: ConfigService.instance.hasGroqKey
                          ? 'Groq Key Active (${ConfigService.instance.keySource})'
                          : 'Configure Groq API Key',
                      isActive: ConfigService.instance.hasGroqKey,
                      size: 32,
                      iconSize: 15,
                      onTap: _showApiKeyDialog,
                    ),
                  ],
                ),

                const SizedBox(height: 10),

                // Chat Feed
                Expanded(
                  child: GlassContainer(
                    padding: const EdgeInsets.all(16),
                    borderRadius: AppTheme.radiusCard,
                    backgroundColor: Colors.white.withValues(alpha: 0.86),
                    child: _messages.isEmpty
                        ? _buildEmptyStarter()
                        : ListView.builder(
                            controller: _scrollCtrl,
                            itemCount: _messages.length,
                            itemBuilder: (context, idx) => _buildChatMessage(_messages[idx]),
                          ),
                  ),
                ),

                if (_streamError.isNotEmpty) ...[
                  const SizedBox(height: 6),
                  Container(
                    width: double.infinity,
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
                    decoration: BoxDecoration(
                      color: const Color(0xFFFEE2E2),
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Text(
                      _streamError,
                      style: const TextStyle(fontSize: 11.5, color: Color(0xFF991B1B)),
                    ),
                  ),
                ],

                const SizedBox(height: 10),

                // Prompt Composer
                GlassContainer(
                  padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                  borderRadius: 12,
                  backgroundColor: Colors.white.withValues(alpha: 0.96),
                  child: Row(
                    children: [
                      Expanded(
                        child: TextField(
                          controller: _inputCtrl,
                          enabled: !_isStreaming,
                          onSubmitted: _sendPrompt,
                          style: const TextStyle(fontSize: 13.5, color: AppTheme.textPrimary),
                          decoration: InputDecoration(
                            hintText: _pinnedFolders.isEmpty
                                ? 'Ask about any gnresearch project or plan your next big build...'
                                : 'Ask grounded questions scoped to ${_pinnedFolders.join(", ")}...',
                            hintStyle: const TextStyle(fontSize: 12.5, color: AppTheme.textMuted),
                            border: InputBorder.none,
                            isDense: true,
                          ),
                        ),
                      ),
                      const SizedBox(width: 8),
                      ElevatedButton.icon(
                        onPressed: _isStreaming ? null : () => _sendPrompt(_inputCtrl.text),
                        style: ElevatedButton.styleFrom(
                          backgroundColor: AppTheme.accentSlate,
                          foregroundColor: Colors.white,
                          elevation: 0,
                          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                        ),
                        icon: Icon(_isStreaming ? AppIcons.loader : AppIcons.send, size: 14),
                        label: Text(_isStreaming ? 'Streaming...' : 'Send',
                            style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildEmptyStarter() {
    final starters = _pinnedFolders.isNotEmpty
        ? [
            'Summarize ${_pinnedFolders.first}: architecture, solved problems, and next steps.',
            'What key files and technical decisions define ${_pinnedFolders.first}?',
            'How could I extend ${_pinnedFolders.first} into a bigger v2 milestone?',
          ]
        : [
            'Summarize TV Casty — what problem did it solve and what stack does it run?',
            'Audit what is active, paused, or unfinished across all gnresearch folders.',
            'Plan my next big project by combining reusable pieces I already built in gnresearch.',
          ];

    return Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 560),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(AppIcons.atrey, size: 32, color: AppTheme.accentSlate),
            const SizedBox(height: 12),
            const Text(
              'Ask Anything Grounded in Your Real Work',
              style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700, color: AppTheme.textPrimary),
            ),
            const SizedBox(height: 6),
            const Text(
              'Every answer retrieves BM25-ranked chunks from your .gnresearch.json manifests and project docs with inline citations.',
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 12.5, color: AppTheme.textSecondary),
            ),
            const SizedBox(height: 18),
            for (final s in starters)
              Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: InkWell(
                  onTap: () => _sendPrompt(s),
                  borderRadius: BorderRadius.circular(10),
                  child: Container(
                    width: double.infinity,
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 11),
                    decoration: BoxDecoration(
                      color: AppTheme.ceramicBackground,
                      borderRadius: BorderRadius.circular(10),
                      border: Border.all(color: AppTheme.ceramicBorder),
                    ),
                    child: Row(
                      children: [
                        Expanded(
                          child: Text(s, style: const TextStyle(fontSize: 12.5, color: AppTheme.textPrimary)),
                        ),
                        const Icon(AppIcons.arrowRight, size: 14, color: AppTheme.textMuted),
                      ],
                    ),
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }

  Widget _buildChatMessage(GroundedMessage msg) {
    final isUser = msg.role == 'user';
    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: Column(
        crossAxisAlignment: isUser ? CrossAxisAlignment.end : CrossAxisAlignment.start,
        children: [
          Container(
            constraints: const BoxConstraints(maxWidth: 760),
            padding: const EdgeInsets.symmetric(horizontal: 15, vertical: 12),
            decoration: BoxDecoration(
              color: isUser ? AppTheme.accentSlate : AppTheme.ceramicBackground,
              borderRadius: BorderRadius.circular(12),
              border: isUser ? null : Border.all(color: AppTheme.ceramicBorder),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                SelectableText(
                  msg.content.isEmpty ? 'Retrieving grounded context...' : msg.content,
                  style: TextStyle(
                    fontSize: 13,
                    color: isUser ? Colors.white : AppTheme.textPrimary,
                    height: 1.5,
                  ),
                ),
                if (!isUser && msg.citations.isNotEmpty) ...[
                  const SizedBox(height: 10),
                  const Text(
                    'GROUNDED SOURCES',
                    style: TextStyle(
                      fontSize: 9,
                      fontWeight: FontWeight.w700,
                      letterSpacing: 0.7,
                      color: AppTheme.textMuted,
                    ),
                  ),
                  const SizedBox(height: 5),
                  Wrap(
                    spacing: 6,
                    runSpacing: 5,
                    children: msg.citations.take(6).map((c) {
                      return InkWell(
                        onTap: () => widget.onOpenProjectFolder(c.projectFolder),
                        borderRadius: BorderRadius.circular(6),
                        child: Container(
                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                          decoration: BoxDecoration(
                            color: Colors.white,
                            borderRadius: BorderRadius.circular(6),
                            border: Border.all(color: AppTheme.ceramicBorder),
                          ),
                          child: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              const Icon(AppIcons.document, size: 11, color: AppTheme.accentSlate),
                              const SizedBox(width: 4),
                              Text(
                                '${c.projectFolder}/${c.sourceFile}',
                                style: const TextStyle(
                                  fontSize: 10.5,
                                  fontWeight: FontWeight.w600,
                                  color: AppTheme.accentSlate,
                                ),
                              ),
                            ],
                          ),
                        ),
                      );
                    }).toList(),
                  ),
                ],
                if (!isUser && msg.model.isNotEmpty) ...[
                  const SizedBox(height: 6),
                  Text(
                    'Model: ${msg.model} • ${DateFormat('HH:mm').format(msg.createdAt)}',
                    style: const TextStyle(fontSize: 9.5, color: AppTheme.textMuted),
                  ),
                ],
              ],
            ),
          ),
        ],
      ),
    );
  }
}

