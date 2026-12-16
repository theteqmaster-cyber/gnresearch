import 'package:flutter/material.dart';
import 'package:flutter_markdown/flutter_markdown.dart';
import '../services/pi_service.dart';
import '../theme.dart';

class MReadScreen extends StatefulWidget {
  final PiService pi;
  final String? initialQuery;

  const MReadScreen({super.key, required this.pi, this.initialQuery});

  @override
  State<MReadScreen> createState() => _MReadScreenState();
}

class _MReadScreenState extends State<MReadScreen> {
  final _inputCtrl = TextEditingController();
  final _scrollCtrl = ScrollController();

  List<Map<String, dynamic>> _courses = [];
  int _totalDocs = 0;
  String _courseSlug = '__ALL__';
  String _courseLabel = 'All Indexed Courses';

  List<Map<String, dynamic>> _sessions = [];
  String _sessionId = '';
  List<Map<String, dynamic>> _messages = [];
  bool _sending = false;
  bool _offlineCache = false;
  bool _bootstrapped = false;

  @override
  void initState() {
    super.initState();
    widget.pi.addListener(_onPiUpdate);
    if (widget.pi.connected) _bootstrap();
  }

  void _onPiUpdate() {
    if (widget.pi.connected && (!_bootstrapped || _courses.isEmpty)) {
      _bootstrap();
    }
  }

  @override
  void didUpdateWidget(covariant MReadScreen oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.initialQuery != null &&
        widget.initialQuery!.isNotEmpty &&
        widget.initialQuery != oldWidget.initialQuery) {
      _ask(widget.initialQuery!);
    }
  }

  @override
  void dispose() {
    widget.pi.removeListener(_onPiUpdate);
    _inputCtrl.dispose();
    _scrollCtrl.dispose();
    super.dispose();
  }

  Future<void> _bootstrap() async {
    _bootstrapped = true;
    await Future.wait([
      _loadCourses(),
      _loadSessions(autoOpenLatest: widget.initialQuery == null || widget.initialQuery!.isEmpty),
    ]);
    if (widget.initialQuery != null && widget.initialQuery!.isNotEmpty && _messages.isEmpty) {
      _ask(widget.initialQuery!);
    }
  }

  Future<void> _loadCourses() async {
    final res = await widget.pi.mreadCourses();
    if (!mounted) return;
    if (res['ok'] == true) {
      setState(() {
        _totalDocs = (res['total_docs'] as num?)?.toInt() ?? 0;
        _courses = ((res['courses'] as List?) ?? []).map((e) => Map<String, dynamic>.from(e as Map)).toList();
      });
    }
  }

  Future<void> _loadSessions({bool autoOpenLatest = false}) async {
    final res = await widget.pi.mreadSessions();
    if (!mounted) return;
    if (res['ok'] == true) {
      final list = ((res['sessions'] as List?) ?? []).map((e) => Map<String, dynamic>.from(e as Map)).toList();
      setState(() {
        _sessions = list;
        _offlineCache = res['offline_cache'] == true;
      });
      if (autoOpenLatest && _sessionId.isEmpty && list.isNotEmpty) {
        await _openSession(list.first['id'].toString());
      }
    }
  }

  Future<void> _openSession(String sid) async {
    setState(() => _sessionId = sid);
    final res = await widget.pi.mreadSession(sid);
    if (!mounted) return;
    if (res['ok'] == true) {
      final sess = Map<String, dynamic>.from((res['session'] as Map?) ?? {});
      setState(() {
        _offlineCache = res['offline_cache'] == true;
        _courseSlug = (sess['course_filter'] ?? '__ALL__').toString();
        _courseLabel = (sess['course_label'] ?? 'All Indexed Courses').toString();
        _messages = ((res['messages'] as List?) ?? []).map((e) => Map<String, dynamic>.from(e as Map)).toList();
      });
      _scrollBottom();
    }
  }

  void _newChat() {
    setState(() {
      _sessionId = '';
      _messages = [];
    });
  }

  void _scrollBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollCtrl.hasClients) {
        _scrollCtrl.animateTo(
          _scrollCtrl.position.maxScrollExtent,
          duration: const Duration(milliseconds: 220),
          curve: Curves.easeOut,
        );
      }
    });
  }

  Future<void> _ask(String raw) async {
    final prompt = raw.trim();
    if (prompt.isEmpty || _sending) return;
    setState(() {
      _messages.add({'role': 'user', 'content': prompt, 'citations': []});
      _sending = true;
    });
    _scrollBottom();

    final hist = _messages
        .take(_messages.length - 1)
        .map((m) => {'role': m['role'].toString(), 'content': m['content'].toString()})
        .toList();

    final res = await widget.pi.mreadAsk(
      prompt: prompt,
      courseFilter: _courseSlug,
      sessionId: _sessionId,
      history: hist.length > 6 ? hist.sublist(hist.length - 6) : hist,
    );
    if (!mounted) return;
    setState(() {
      _sending = false;
      if (res['ok'] == true) {
        if (res['session_id'] != null) _sessionId = res['session_id'].toString();
        if (res['sessions'] is List) {
          _sessions = (res['sessions'] as List).map((e) => Map<String, dynamic>.from(e as Map)).toList();
        }
        _messages.add({
          'role': 'assistant',
          'content': (res['answer'] ?? '').toString(),
          'citations': (res['citations'] as List?) ?? [],
          'model': (res['model'] ?? '').toString(),
        });
      } else {
        _messages.add({
          'role': 'assistant',
          'content': '⚠️ ${res['error'] ?? 'Could not reach Cannai\'s mRead.'}',
          'citations': [],
        });
      }
    });
    _scrollBottom();
  }

  void _showCoursePicker() {
    String q = '';
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: MpColors.surface,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(20))),
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setModalState) {
          final filtered = _courses.where((c) {
            final name = (c['label'] ?? c['course'] ?? c['slug'] ?? '').toString().toLowerCase();
            return q.isEmpty || name.contains(q.toLowerCase());
          }).toList();
          return DraggableScrollableSheet(
            initialChildSize: 0.72,
            maxChildSize: 0.92,
            minChildSize: 0.4,
            expand: false,
            builder: (_, sc) => Column(
              children: [
                Padding(
                  padding: const EdgeInsets.fromLTRB(16, 16, 16, 10),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text('Focus Course Scope', style: TextStyle(fontSize: 17, fontWeight: FontWeight.w800)),
                      const SizedBox(height: 10),
                      TextField(
                        onChanged: (v) => setModalState(() => q = v),
                        decoration: const InputDecoration(hintText: 'Filter 52 indexed courses...', prefixIcon: Icon(Icons.search_rounded)),
                      ),
                    ],
                  ),
                ),
                Expanded(
                  child: ListView(
                    controller: sc,
                    children: [
                      ListTile(
                        leading: Icon(Icons.all_inclusive_rounded, color: _courseSlug == '__ALL__' ? MpColors.sky : MpColors.muted),
                        title: Text('All Indexed Courses ($_totalDocs docs)', style: const TextStyle(fontWeight: FontWeight.w700)),
                        selected: _courseSlug == '__ALL__',
                        onTap: () {
                          setState(() {
                            _courseSlug = '__ALL__';
                            _courseLabel = 'All Indexed Courses';
                          });
                          Navigator.pop(ctx);
                        },
                      ),
                      ...filtered.map((c) {
                        final slug = (c['slug'] ?? '').toString();
                        final label = (c['label'] ?? c['course'] ?? slug).toString();
                        final cnt = c['doc_count'] ?? 0;
                        return ListTile(
                          title: Text(label, style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w600)),
                          trailing: Text('$cnt docs', style: const TextStyle(fontSize: 12, color: MpColors.muted)),
                          selected: _courseSlug == slug,
                          onTap: () {
                            setState(() {
                              _courseSlug = slug;
                              _courseLabel = label;
                            });
                            Navigator.pop(ctx);
                          },
                        );
                      }),
                    ],
                  ),
                ),
              ],
            ),
          );
        },
      ),
    );
  }

  void _showHistorySheet() {
    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: MpColors.surface,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(20))),
      builder: (ctx) => DraggableScrollableSheet(
        initialChildSize: 0.72,
        maxChildSize: 0.92,
        minChildSize: 0.4,
        expand: false,
        builder: (_, sc) => Column(
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(18, 16, 12, 10),
              child: Row(
                children: [
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text('Persistent Chat History', style: TextStyle(fontSize: 17, fontWeight: FontWeight.w800)),
                        Text(
                          _offlineCache ? 'Viewing offline Pi cache' : '${_sessions.length} threads synced across all devices',
                          style: const TextStyle(fontSize: 12, color: MpColors.muted),
                        ),
                      ],
                    ),
                  ),
                  FilledButton.icon(
                    onPressed: () {
                      Navigator.pop(ctx);
                      _newChat();
                    },
                    icon: const Icon(Icons.add_rounded, size: 17),
                    label: const Text('New Chat'),
                  ),
                ],
              ),
            ),
            const Divider(height: 1, color: MpColors.border),
            Expanded(
              child: _sessions.isEmpty
                  ? const Center(child: Text('No saved conversations yet.', style: TextStyle(color: MpColors.muted)))
                  : ListView.builder(
                      controller: sc,
                      itemCount: _sessions.length,
                      itemBuilder: (_, i) {
                        final s = _sessions[i];
                        final sid = s['id'].toString();
                        final active = sid == _sessionId;
                        return ListTile(
                          selected: active,
                          selectedTileColor: MpColors.indigo.withValues(alpha: 0.16),
                          title: Text((s['title'] ?? 'Study Session').toString(), maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 14)),
                          subtitle: Text(
                            '${s['course_label'] ?? 'All Courses'} • ${s['message_count'] ?? 0} msgs',
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(fontSize: 12, color: MpColors.muted),
                          ),
                          trailing: IconButton(
                            icon: const Icon(Icons.delete_outline_rounded, size: 19, color: MpColors.rose),
                            onPressed: () async {
                              final r = await widget.pi.mreadDeleteSession(sid);
                              if (r['ok'] == true) {
                                setState(() {
                                  _sessions = ((r['sessions'] as List?) ?? []).map((e) => Map<String, dynamic>.from(e as Map)).toList();
                                  if (_sessionId == sid) _newChat();
                                });
                                if (ctx.mounted) Navigator.pop(ctx);
                              }
                            },
                          ),
                          onTap: () {
                            Navigator.pop(ctx);
                            _openSession(sid);
                          },
                        );
                      },
                    ),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(12, 8, 12, 8),
          child: Row(
            children: [
              IconButton(
                tooltip: 'Chat History (Synced)',
                onPressed: _showHistorySheet,
                icon: const Icon(Icons.history_rounded, color: MpColors.sky),
              ),
              Expanded(
                child: InkWell(
                  onTap: _showCoursePicker,
                  borderRadius: BorderRadius.circular(10),
                  child: Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 4),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text("Cannai's mRead", style: TextStyle(fontSize: 17, fontWeight: FontWeight.w800)),
                        Row(
                          children: [
                            Flexible(
                              child: Text(
                                _courseLabel,
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: const TextStyle(fontSize: 11.5, color: MpColors.purple, fontWeight: FontWeight.w600),
                              ),
                            ),
                            const Icon(Icons.arrow_drop_down_rounded, size: 16, color: MpColors.purple),
                          ],
                        ),
                      ],
                    ),
                  ),
                ),
              ),
              IconButton(
                tooltip: 'New Chat',
                onPressed: _newChat,
                icon: const Icon(Icons.add_comment_rounded, color: MpColors.emerald),
              ),
            ],
          ),
        ),
        const Divider(height: 1, color: MpColors.border),
        Expanded(
          child: _messages.isEmpty
              ? Center(
                  child: Padding(
                    padding: const EdgeInsets.all(28),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Icon(Icons.psychology_rounded, size: 52, color: MpColors.purple),
                        const SizedBox(height: 14),
                        const Text("Cannai's mRead", style: TextStyle(fontSize: 20, fontWeight: FontWeight.w800)),
                        const SizedBox(height: 8),
                        const Text(
                          'Ask anything from your indexed iLearn notes. Your chat history stays synced across laptop, phone & Master Pi.',
                          textAlign: TextAlign.center,
                          style: TextStyle(color: MpColors.muted, height: 1.5),
                        ),
                        const SizedBox(height: 16),
                        OutlinedButton.icon(
                          onPressed: _showHistorySheet,
                          icon: const Icon(Icons.history_rounded, size: 18),
                          label: Text('Browse History (${_sessions.length})'),
                        ),
                      ],
                    ),
                  ),
                )
              : ListView.builder(
                  controller: _scrollCtrl,
                  padding: const EdgeInsets.fromLTRB(16, 14, 16, 20),
                  itemCount: _messages.length + (_sending ? 1 : 0),
                  itemBuilder: (_, i) {
                    if (i >= _messages.length) {
                      return const Padding(
                        padding: EdgeInsets.symmetric(vertical: 12),
                        child: Row(
                          children: [
                            SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)),
                            SizedBox(width: 10),
                            Text('Searching indexed notes & reasoning...', style: TextStyle(color: MpColors.muted)),
                          ],
                        ),
                      );
                    }
                    final m = _messages[i];
                    final isUser = m['role'] == 'user';
                    if (isUser) {
                      return Align(
                        alignment: Alignment.centerRight,
                        child: Container(
                          margin: const EdgeInsets.only(bottom: 14, left: 48),
                          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                          decoration: BoxDecoration(
                            color: MpColors.indigo.withValues(alpha: 0.34),
                            borderRadius: const BorderRadius.only(
                              topLeft: Radius.circular(16),
                              topRight: Radius.circular(16),
                              bottomLeft: Radius.circular(16),
                              bottomRight: Radius.circular(4),
                            ),
                            border: Border.all(color: MpColors.indigo.withValues(alpha: 0.45)),
                          ),
                          child: Text(m['content'].toString(), style: const TextStyle(fontSize: 14.5)),
                        ),
                      );
                    }
                    final cites = (m['citations'] as List?) ?? [];
                    return Padding(
                      padding: const EdgeInsets.only(bottom: 20),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Text("CANNAI'S MREAD", style: TextStyle(fontSize: 10.5, fontWeight: FontWeight.w800, color: MpColors.purple, letterSpacing: 0.6)),
                          const SizedBox(height: 6),
                          MarkdownBody(
                            data: m['content'].toString(),
                            selectable: true,
                            styleSheet: MarkdownStyleSheet(
                              p: const TextStyle(fontSize: 14.5, height: 1.6, color: Color(0xFFE2E8F0)),
                              code: const TextStyle(fontFamily: 'monospace', fontSize: 12.5, backgroundColor: MpColors.card),
                              codeblockDecoration: BoxDecoration(
                                color: const Color(0xFF060912),
                                borderRadius: BorderRadius.circular(10),
                                border: Border.all(color: MpColors.border),
                              ),
                            ),
                          ),
                          if (cites.isNotEmpty) ...[
                            const SizedBox(height: 10),
                            Wrap(
                              spacing: 6,
                              runSpacing: 6,
                              children: cites.take(5).map((c) {
                                final t = c is Map ? (c['title'] ?? 'Source').toString() : c.toString();
                                return Container(
                                  padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
                                  decoration: BoxDecoration(
                                    color: MpColors.sky.withValues(alpha: 0.14),
                                    borderRadius: BorderRadius.circular(99),
                                    border: Border.all(color: MpColors.sky.withValues(alpha: 0.3)),
                                  ),
                                  child: Text('📄 $t', style: const TextStyle(fontSize: 11, color: MpColors.sky, fontWeight: FontWeight.w600)),
                                );
                              }).toList(),
                            ),
                          ],
                        ],
                      ),
                    );
                  },
                ),
        ),
        Container(
          padding: const EdgeInsets.fromLTRB(14, 8, 14, 12),
          decoration: const BoxDecoration(
            color: MpColors.bg,
            border: Border(top: BorderSide(color: MpColors.border)),
          ),
          child: Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _inputCtrl,
                  onSubmitted: (v) {
                    _inputCtrl.clear();
                    _ask(v);
                  },
                  decoration: const InputDecoration(hintText: "Ask Cannai's mRead..."),
                ),
              ),
              const SizedBox(width: 8),
              IconButton.filled(
                style: IconButton.styleFrom(backgroundColor: MpColors.purple),
                onPressed: _sending
                    ? null
                    : () {
                        final v = _inputCtrl.text;
                        _inputCtrl.clear();
                        _ask(v);
                      },
                icon: const Icon(Icons.send_rounded, color: Colors.white),
              ),
            ],
          ),
        ),
      ],
    );
  }
}

