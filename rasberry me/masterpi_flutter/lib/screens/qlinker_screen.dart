import 'package:flutter/material.dart';
import '../services/pi_service.dart';
import '../theme.dart';
import 'viewer_screen.dart';

class QLinkerScreen extends StatefulWidget {
  final PiService pi;
  final String? initialQuery;
  final int queryNonce;

  const QLinkerScreen({
    super.key,
    required this.pi,
    this.initialQuery,
    this.queryNonce = 0,
  });

  @override
  State<QLinkerScreen> createState() => _QLinkerScreenState();
}

class _QLinkerScreenState extends State<QLinkerScreen> {
  final _inputCtrl = TextEditingController();
  final _scrollCtrl = ScrollController();
  final List<Map<String, dynamic>> _messages = [];
  bool _sending = false;
  bool _booted = false;

  @override
  void initState() {
    super.initState();
    widget.pi.addListener(_onPiUpdate);
    if (widget.pi.connected) _boot();
  }

  void _onPiUpdate() {
    if (widget.pi.connected && !_booted && !_sending) {
      _boot();
    }
  }

  void _boot() {
    _booted = true;
    _send(widget.initialQuery != null && widget.initialQuery!.isNotEmpty ? widget.initialQuery! : 'menu:root');
  }

  @override
  void didUpdateWidget(covariant QLinkerScreen oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.initialQuery != null &&
        widget.initialQuery!.isNotEmpty &&
        (widget.initialQuery != oldWidget.initialQuery || widget.queryNonce != oldWidget.queryNonce)) {
      _send(widget.initialQuery!);
    }
  }

  @override
  void dispose() {
    widget.pi.removeListener(_onPiUpdate);
    _inputCtrl.dispose();
    _scrollCtrl.dispose();
    super.dispose();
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

  Future<void> _send(String input, {String? displayLabel}) async {
    final trimmed = input.trim();
    if (trimmed.isEmpty) return;
    if (displayLabel != null || trimmed != 'menu:root') {
      setState(() => _messages.add({'role': 'user', 'text': displayLabel ?? trimmed}));
      _scrollBottom();
    }
    setState(() => _sending = true);
    final res = await widget.pi.qlinkerQuery(trimmed);
    if (!mounted) return;
    setState(() {
      _sending = false;
      _messages.add({
        'role': 'bot',
        'text': (res['text'] ?? res['error'] ?? 'Ready.').toString(),
        'chips': ((res['chips'] as List?) ?? []).map((e) => Map<String, dynamic>.from(e as Map)).toList(),
        'cards': ((res['cards'] as List?) ?? []).map((e) => Map<String, dynamic>.from(e as Map)).toList(),
      });
    });
    _scrollBottom();
  }

  Future<void> _pinDoc(Map<String, dynamic> card) async {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text('Saving "${card['title']}" to Pi Library...'), duration: const Duration(seconds: 2)),
    );
    final res = await widget.pi.importToPiLibrary(card);
    if (!mounted) return;
    if (res['ok'] == true) {
      setState(() => card['in_pi_library'] = true);
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Saved to offline Pi Library!')));
    } else {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text((res['error'] ?? 'Save failed').toString())));
    }
  }

  Future<void> _downloadDoc(Map<String, dynamic> card) async {
    final offline = card['offline_local'] == true;
    final rel = offline
        ? '/api/pi_library/file?id=${Uri.encodeQueryComponent((card['safe_id'] ?? card['id']).toString())}&download=1'
        : '/api/ilearn/download?id=${Uri.encodeQueryComponent((card['id'] ?? '').toString())}&source=${Uri.encodeQueryComponent((card['source'] ?? '').toString())}';
    final fname = (card['file_name'] ?? '${card['title'] ?? 'doc'}.${card['extension'] ?? 'md'}').toString();
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Downloading $fname...'), duration: const Duration(seconds: 2)));
    final err = await widget.pi.downloadAndOpen(rel, fname);
    if (!mounted) return;
    if (err != null) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(err)));
    }
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 10, 10, 8),
          child: Row(
            children: [
              const Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('iLearn QLinker', style: TextStyle(fontSize: 19, fontWeight: FontWeight.w800)),
                    Text('Read-only knowledgebase • View, Download or Pin to Pi', style: TextStyle(fontSize: 11.5, color: MpColors.muted)),
                  ],
                ),
              ),
              TextButton.icon(
                onPressed: () {
                  setState(() => _messages.clear());
                  _send('menu:root');
                },
                icon: const Icon(Icons.restart_alt_rounded, size: 18),
                label: const Text('Menu'),
              ),
            ],
          ),
        ),
        const Divider(height: 1, color: MpColors.border),
        Expanded(
          child: ListView.builder(
            controller: _scrollCtrl,
            padding: const EdgeInsets.fromLTRB(16, 14, 16, 18),
            itemCount: _messages.length + (_sending ? 1 : 0),
            itemBuilder: (ctx, idx) {
              if (idx >= _messages.length) {
                return const Padding(
                  padding: EdgeInsets.symmetric(vertical: 10),
                  child: Row(
                    children: [
                      SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)),
                      SizedBox(width: 10),
                      Text('Searching knowledgebase...', style: TextStyle(color: MpColors.muted)),
                    ],
                  ),
                );
              }
              final m = _messages[idx];
              if (m['role'] == 'user') {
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
                    child: Text(m['text'].toString(), style: const TextStyle(fontSize: 14)),
                  ),
                );
              }

              final chips = (m['chips'] as List<Map<String, dynamic>>?) ?? [];
              final cards = (m['cards'] as List<Map<String, dynamic>>?) ?? [];
              return Padding(
                padding: const EdgeInsets.only(bottom: 18),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const Text('QLINKER • READ-ONLY', style: TextStyle(fontSize: 10.5, fontWeight: FontWeight.w800, color: MpColors.sky, letterSpacing: 0.6)),
                    const SizedBox(height: 5),
                    Text(m['text'].toString(), style: const TextStyle(fontSize: 14.5, height: 1.5, color: Color(0xFFE2E8F0))),
                    if (chips.isNotEmpty) ...[
                      const SizedBox(height: 10),
                      Wrap(
                        spacing: 8,
                        runSpacing: 8,
                        children: chips
                            .map((c) => ActionChip(
                                  backgroundColor: MpColors.card,
                                  side: const BorderSide(color: MpColors.border),
                                  label: Text(c['label'].toString(), style: const TextStyle(fontSize: 12.5)),
                                  onPressed: () => _send(c['cmd'].toString(), displayLabel: c['label'].toString()),
                                ))
                            .toList(),
                      ),
                    ],
                    if (cards.isNotEmpty) ...[
                      const SizedBox(height: 12),
                      ...cards.map((c) => _resultCard(c)),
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
                    _send(v);
                  },
                  decoration: const InputDecoration(hintText: 'Course code (SCS 2211), topic, keyword...'),
                ),
              ),
              const SizedBox(width: 8),
              IconButton.filled(
                style: IconButton.styleFrom(backgroundColor: MpColors.indigo),
                onPressed: () {
                  final v = _inputCtrl.text;
                  _inputCtrl.clear();
                  _send(v);
                },
                icon: const Icon(Icons.send_rounded, color: Colors.white),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _resultCard(Map<String, dynamic> c) {
    final ext = (c['extension'] ?? 'doc').toString().toUpperCase();
    final offline = c['offline_local'] == true;
    final saved = offline || c['in_pi_library'] == true;
    final kind = (c['viewable_kind'] ?? '').toString();

    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: MpColors.card,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: MpColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          InkWell(
            onTap: () => Navigator.push(
              context,
              MaterialPageRoute(
                builder: (_) => ViewerScreen(pi: widget.pi, origin: offline ? 'pi_library' : 'ilearn', doc: c),
              ),
            ),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        '${offline ? '🍓 ' : ''}${c['title'] ?? 'Document'}',
                        style: const TextStyle(fontSize: 14.5, fontWeight: FontWeight.w700),
                      ),
                      const SizedBox(height: 3),
                      Text(
                        '${c['course'] ?? 'General'} • ${c['category'] ?? 'Notes'} • ${fmtBytes(c['size'] as num?)}',
                        style: const TextStyle(fontSize: 11.5, color: MpColors.muted),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 8),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                  decoration: BoxDecoration(
                    color: (kind == 'pdf' ? MpColors.rose : MpColors.sky).withValues(alpha: 0.16),
                    borderRadius: BorderRadius.circular(99),
                  ),
                  child: Text(ext, style: TextStyle(fontSize: 10.5, fontWeight: FontWeight.w800, color: kind == 'pdf' ? MpColors.rose : MpColors.sky)),
                ),
              ],
            ),
          ),
          const SizedBox(height: 10),
          Wrap(
            spacing: 8,
            runSpacing: 6,
            children: [
              FilledButton.tonalIcon(
                style: FilledButton.styleFrom(visualDensity: VisualDensity.compact),
                onPressed: () => Navigator.push(
                  context,
                  MaterialPageRoute(
                    builder: (_) => ViewerScreen(pi: widget.pi, origin: offline ? 'pi_library' : 'ilearn', doc: c),
                  ),
                ),
                icon: const Icon(Icons.visibility_rounded, size: 15),
                label: const Text('Open', style: TextStyle(fontSize: 12)),
              ),
              OutlinedButton.icon(
                style: OutlinedButton.styleFrom(visualDensity: VisualDensity.compact, side: const BorderSide(color: MpColors.border)),
                onPressed: () => _downloadDoc(c),
                icon: const Icon(Icons.download_rounded, size: 15),
                label: const Text('Download', style: TextStyle(fontSize: 12)),
              ),
              OutlinedButton.icon(
                style: OutlinedButton.styleFrom(
                  visualDensity: VisualDensity.compact,
                  foregroundColor: MpColors.emerald,
                  side: BorderSide(color: MpColors.emerald.withValues(alpha: 0.45)),
                ),
                onPressed: saved ? null : () => _pinDoc(c),
                icon: Icon(saved ? Icons.check_rounded : Icons.bookmark_add_rounded, size: 15),
                label: Text(saved ? 'In Pi Library' : 'Add to Pi', style: const TextStyle(fontSize: 12)),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

