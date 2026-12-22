import 'package:flutter/material.dart';
import 'package:flutter_markdown/flutter_markdown.dart';
import '../services/pi_service.dart';
import '../theme.dart';

class MReadScreen extends StatefulWidget {
  final PiService pi;
  final String? initialQuery;
  final int queryNonce;

  const MReadScreen({
    super.key,
    required this.pi,
    this.initialQuery,
    this.queryNonce = 0,
  });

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
  bool _bootstrapping = false;
  String _picsMode = 'auto'; // auto | off
  final Map<int, List<int>> _quizDraftAnswers = {};

  @override
  void initState() {
    super.initState();
    widget.pi.addListener(_onPiUpdate);
    if (widget.pi.connected) _bootstrap();
  }

  void _onPiUpdate() {
    // Guard against infinite bootstrap loop when Gateway/mRead is offline or returns 0 courses!
    if (widget.pi.connected && !_bootstrapped && !_bootstrapping) {
      _bootstrap();
    }
  }

  @override
  void didUpdateWidget(covariant MReadScreen oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.initialQuery != null &&
        widget.initialQuery!.isNotEmpty &&
        (widget.initialQuery != oldWidget.initialQuery || widget.queryNonce != oldWidget.queryNonce)) {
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
    if (_bootstrapping) return;
    _bootstrapping = true;
    try {
      await Future.wait([
        _loadCourses(),
        _loadSessions(autoOpenLatest: widget.initialQuery == null || widget.initialQuery!.isEmpty),
      ]);
      _bootstrapped = true;
      if (widget.initialQuery != null && widget.initialQuery!.isNotEmpty && _messages.isEmpty) {
        _ask(widget.initialQuery!);
      }
    } finally {
      _bootstrapping = false;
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
      _messages.add({'role': 'user', 'content': prompt, 'citations': [], 'images': []});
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
      picsMode: _picsMode,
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
          'images': (res['images'] as List?) ?? [],
          'model': (res['model'] ?? '').toString(),
        });
      } else {
        _messages.add({
          'role': 'assistant',
          'content': '⚠️ ${res['error'] ?? 'Could not reach Cannai\'s mRead.'}',
          'citations': [],
          'images': [],
        });
      }
    });
    _scrollBottom();
  }

  Future<void> _launchQuiz() async {
    if (_sending) return;
    final topicCtrl = TextEditingController();
    final go = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: MpColors.surface,
        title: const Text('⚡ Generate 5Q Grounded Quiz'),
        content: TextField(
          controller: topicCtrl,
          decoration: InputDecoration(hintText: 'Optional topic for $_courseLabel'),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: const Text('Generate')),
        ],
      ),
    );
    final topic = topicCtrl.text.trim();
    topicCtrl.dispose();
    if (go != true || !mounted) return;

    setState(() => _sending = true);
    _scrollBottom();
    final res = await widget.pi.mreadQuiz(
      courseFilter: _courseSlug,
      sessionId: _sessionId,
      topic: topic,
    );
    if (!mounted) return;
    setState(() {
      _sending = false;
      if (res['ok'] == true && res['quiz'] is Map) {
        if (res['session_id'] != null) _sessionId = res['session_id'].toString();
        if (res['sessions'] is List) {
          _sessions = (res['sessions'] as List).map((e) => Map<String, dynamic>.from(e as Map)).toList();
        }
        final qz = Map<String, dynamic>.from(res['quiz'] as Map);
        _messages.add({
          'role': 'assistant',
          'msg_type': 'quiz',
          'content': (qz['quiz_title'] ?? '5Q Quiz').toString(),
          'quiz': qz,
          'citations': (res['citations'] as List?) ?? [],
        });
      } else {
        _messages.add({
          'role': 'assistant',
          'content': '⚠️ ${res['error'] ?? 'Quiz generation unavailable.'}',
          'citations': [],
        });
      }
    });
    _scrollBottom();
  }

  void _showImageDialog(String url, String caption) {
    showDialog(
      context: context,
      builder: (ctx) => Dialog(
        backgroundColor: MpColors.surface,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            InteractiveViewer(
              maxScale: 4.0,
              child: Image.network(
                url,
                fit: BoxFit.contain,
                errorBuilder: (_, _, _) => const Padding(
                  padding: EdgeInsets.all(24),
                  child: Icon(Icons.broken_image_outlined, size: 42, color: MpColors.muted),
                ),
              ),
            ),
            Padding(
              padding: const EdgeInsets.all(12),
              child: Text(caption, style: const TextStyle(fontSize: 12.5, color: MpColors.muted)),
            ),
          ],
        ),
      ),
    );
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
                        decoration: const InputDecoration(hintText: 'Filter indexed courses...', prefixIcon: Icon(Icons.search_rounded)),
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
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setSheetState) => DraggableScrollableSheet(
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
                          final pinned = s['pinned'] == 1 || s['pinned'] == true;
                          final qScore = s['last_quiz_score']?.toString();
                          return ListTile(
                            selected: active,
                            selectedTileColor: MpColors.indigo.withValues(alpha: 0.16),
                            title: Text(
                              '${pinned ? '📌 ' : ''}${s['title'] ?? 'Study Session'}',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 14),
                            ),
                            subtitle: Text(
                              '${s['course_label'] ?? 'All Courses'} • ${s['message_count'] ?? 0} msgs${qScore != null ? ' • ⚡ $qScore' : ''}',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(fontSize: 12, color: MpColors.muted),
                            ),
                            trailing: Row(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                IconButton(
                                  tooltip: pinned ? 'Unpin' : 'Pin',
                                  icon: Icon(
                                    pinned ? Icons.push_pin_rounded : Icons.push_pin_outlined,
                                    size: 18,
                                    color: pinned ? MpColors.amber : MpColors.muted,
                                  ),
                                  onPressed: () async {
                                    final r = await widget.pi.mreadUpdateSession(sid, pinned: pinned ? 0 : 1);
                                    if (!mounted) return;
                                    if (r['ok'] == true && r['sessions'] is List) {
                                      setState(() {
                                        _sessions = (r['sessions'] as List).map((e) => Map<String, dynamic>.from(e as Map)).toList();
                                      });
                                      if (ctx.mounted) setSheetState(() {});
                                    }
                                  },
                                ),
                                IconButton(
                                  icon: const Icon(Icons.delete_outline_rounded, size: 19, color: MpColors.rose),
                                  onPressed: () async {
                                    final r = await widget.pi.mreadDeleteSession(sid);
                                    if (!mounted) return;
                                    if (r['ok'] == true) {
                                      setState(() {
                                        _sessions = ((r['sessions'] as List?) ?? []).map((e) => Map<String, dynamic>.from(e as Map)).toList();
                                        if (_sessionId == sid) _newChat();
                                      });
                                      if (ctx.mounted) Navigator.pop(ctx);
                                    }
                                  },
                                ),
                              ],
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
      ),
    );
  }

  Widget _buildQuizCard(Map<String, dynamic> quiz) {
    final attemptId = (quiz['attempt_id'] as num?)?.toInt() ?? 0;
    final questions = ((quiz['questions'] as List?) ?? []).whereType<Map>().toList();
    final submitted = quiz['submitted'] == true;
    final answers = submitted
        ? ((quiz['user_answers'] as List?) ?? []).map((e) => (e as num).toInt()).toList()
        : _quizDraftAnswers.putIfAbsent(attemptId, () => List<int>.filled(questions.length, -1));

    return Container(
      margin: const EdgeInsets.only(top: 6),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: MpColors.card,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: MpColors.purple.withValues(alpha: 0.45)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Expanded(
                child: Text(
                  '⚡ ${quiz['quiz_title'] ?? '5Q Grounded Quiz'}',
                  style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w800),
                ),
              ),
              if (submitted)
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 3),
                  decoration: BoxDecoration(
                    color: MpColors.emerald.withValues(alpha: 0.2),
                    borderRadius: BorderRadius.circular(99),
                  ),
                  child: Text(
                    'Score ${quiz['score']}/${quiz['total']}',
                    style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w800, color: MpColors.emerald),
                  ),
                ),
            ],
          ),
          const SizedBox(height: 10),
          ...List.generate(questions.length, (qi) {
            final q = questions[qi];
            final opts = ((q['options'] as List?) ?? []).map((e) => e.toString()).toList();
            final picked = qi < answers.length ? answers[qi] : -1;
            final correct = (q['correct_index'] as num?)?.toInt() ?? -1;
            return Container(
              margin: const EdgeInsets.only(bottom: 10),
              padding: const EdgeInsets.all(11),
              decoration: BoxDecoration(
                color: MpColors.bg,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: MpColors.border),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('${qi + 1}. ${q['question'] ?? ''}', style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.w700)),
                  const SizedBox(height: 6),
                  ...List.generate(opts.length, (oi) {
                    Color? bg;
                    Color border = MpColors.border;
                    if (submitted) {
                      if (oi == correct) {
                        bg = MpColors.emerald.withValues(alpha: 0.2);
                        border = MpColors.emerald;
                      } else if (oi == picked) {
                        bg = MpColors.rose.withValues(alpha: 0.2);
                        border = MpColors.rose;
                      }
                    } else if (oi == picked) {
                      bg = MpColors.indigo.withValues(alpha: 0.28);
                      border = MpColors.indigo;
                    }
                    return GestureDetector(
                      onTap: submitted
                          ? null
                          : () => setState(() {
                                if (qi < answers.length) answers[qi] = oi;
                              }),
                      child: Container(
                        width: double.infinity,
                        margin: const EdgeInsets.only(top: 5),
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                        decoration: BoxDecoration(
                          color: bg ?? Colors.white.withValues(alpha: 0.03),
                          borderRadius: BorderRadius.circular(9),
                          border: Border.all(color: border),
                        ),
                        child: Text(
                          '${String.fromCharCode(65 + oi)}. ${opts[oi]}',
                          style: const TextStyle(fontSize: 13),
                        ),
                      ),
                    );
                  }),
                  if (submitted && (q['explanation'] ?? '').toString().isNotEmpty) ...[
                    const SizedBox(height: 6),
                    Text('💡 ${q['explanation']}', style: const TextStyle(fontSize: 12, color: MpColors.muted)),
                  ],
                ],
              ),
            );
          }),
          if (!submitted)
            Align(
              alignment: Alignment.centerRight,
              child: FilledButton(
                onPressed: () async {
                  final res = await widget.pi.mreadSubmitQuiz(attemptId, answers);
                  if (!mounted) return;
                  if (res['ok'] == true) {
                    setState(() {
                      quiz['submitted'] = true;
                      quiz['score'] = res['score'];
                      quiz['total'] = res['total'];
                      quiz['user_answers'] = res['user_answers'] ?? answers;
                      if (res['sessions'] is List) {
                        _sessions = (res['sessions'] as List).map((e) => Map<String, dynamic>.from(e as Map)).toList();
                      }
                    });
                    ScaffoldMessenger.of(context).showSnackBar(
                      SnackBar(content: Text('Quiz graded: ${res['score']}/${res['total']}')),
                    );
                  }
                },
                child: const Text('Submit & Grade'),
              ),
            ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(10, 8, 8, 8),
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
                        const Text("Cannai's mRead", style: TextStyle(fontSize: 16.5, fontWeight: FontWeight.w800)),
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
                tooltip: _picsMode == 'auto' ? 'Study Visuals: Auto' : 'Study Visuals: Off',
                onPressed: () => setState(() => _picsMode = _picsMode == 'auto' ? 'off' : 'auto'),
                icon: Icon(
                  _picsMode == 'auto' ? Icons.image_rounded : Icons.hide_image_outlined,
                  size: 20,
                  color: _picsMode == 'auto' ? MpColors.emerald : MpColors.muted,
                ),
              ),
              IconButton(
                tooltip: 'Generate 5Q Quiz',
                onPressed: _sending ? null : _launchQuiz,
                icon: const Icon(Icons.bolt_rounded, color: MpColors.amber),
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
                          'Ask anything from your indexed iLearn notes, view internal vault/slide diagrams, or tap ⚡ for a 5Q quiz.',
                          textAlign: TextAlign.center,
                          style: TextStyle(color: MpColors.muted, height: 1.5),
                        ),
                        const SizedBox(height: 16),
                        Wrap(
                          spacing: 10,
                          children: [
                            OutlinedButton.icon(
                              onPressed: _showHistorySheet,
                              icon: const Icon(Icons.history_rounded, size: 18),
                              label: Text('History (${_sessions.length})'),
                            ),
                            FilledButton.tonalIcon(
                              onPressed: _launchQuiz,
                              icon: const Icon(Icons.bolt_rounded, size: 18),
                              label: const Text('5Q Quiz'),
                            ),
                          ],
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
                    final images = ((m['images'] as List?) ?? []).whereType<Map>().toList();
                    final quiz = m['quiz'] is Map ? Map<String, dynamic>.from(m['quiz'] as Map) : null;
                    return Padding(
                      padding: const EdgeInsets.only(bottom: 20),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Text("CANNAI'S MREAD", style: TextStyle(fontSize: 10.5, fontWeight: FontWeight.w800, color: MpColors.purple, letterSpacing: 0.6)),
                          const SizedBox(height: 6),
                          if (quiz != null)
                            _buildQuizCard(quiz)
                          else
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
                          if (images.isNotEmpty) ...[
                            const SizedBox(height: 10),
                            SizedBox(
                              height: 148,
                              child: ListView.separated(
                                scrollDirection: Axis.horizontal,
                                itemCount: images.length,
                                separatorBuilder: (_, _) => const SizedBox(width: 10),
                                itemBuilder: (_, idx) {
                                  final im = images[idx];
                                  final u = widget.pi.mreadPicUrl(im);
                                  final cap = (im['caption'] ?? im['title'] ?? 'Study Visual').toString();
                                  return GestureDetector(
                                    onTap: () => _showImageDialog(u, cap),
                                    child: Container(
                                      width: 210,
                                      decoration: BoxDecoration(
                                        color: MpColors.card,
                                        borderRadius: BorderRadius.circular(12),
                                        border: Border.all(color: MpColors.border),
                                      ),
                                      clipBehavior: Clip.antiAlias,
                                      child: Column(
                                        crossAxisAlignment: CrossAxisAlignment.start,
                                        children: [
                                          Expanded(
                                            child: Image.network(
                                              u,
                                              width: double.infinity,
                                              fit: BoxFit.cover,
                                              errorBuilder: (_, _, _) => const Center(child: Icon(Icons.image_not_supported_outlined, color: MpColors.muted)),
                                            ),
                                          ),
                                          Padding(
                                            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),
                                            child: Text(
                                              cap,
                                              maxLines: 1,
                                              overflow: TextOverflow.ellipsis,
                                              style: const TextStyle(fontSize: 11, color: MpColors.muted),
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
