import 'dart:async';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_markdown/flutter_markdown.dart';
import 'package:path_provider/path_provider.dart';
import '../services/pi_service.dart';
import '../theme.dart';
import '../widgets/wakina_logo.dart';

const _noteColors = <String, Color>{
  'cyan': Color(0xFF38BDF8),
  'purple': Color(0xFFA855F7),
  'emerald': Color(0xFF10B981),
  'amber': Color(0xFFF59E0B),
  'rose': Color(0xFFF43F5E),
  'indigo': Color(0xFF818CF8),
};

class WriteScreen extends StatefulWidget {
  final PiService pi;
  final String? initialTitle;
  final int queryNonce;

  const WriteScreen({
    super.key,
    required this.pi,
    this.initialTitle,
    this.queryNonce = 0,
  });

  @override
  State<WriteScreen> createState() => _WriteScreenState();
}

class _WriteScreenState extends State<WriteScreen> {
  final _searchCtrl = TextEditingController();
  Timer? _debounce;
  String _folder = 'all';
  bool _pinnedOnly = false;
  bool _loading = true;
  bool _offline = false;
  bool _syncing = false;
  List<Map<String, dynamic>> _notes = [];
  List<Map<String, dynamic>> _folders = [];

  @override
  void initState() {
    super.initState();
    _notes = widget.pi.cachedWriteNotes;
    _loading = _notes.isEmpty;
    _load();
    if (widget.initialTitle != null && widget.initialTitle!.trim().isNotEmpty) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        _openEditor(newTitle: widget.initialTitle!.trim());
      });
    }
  }

  @override
  void didUpdateWidget(covariant WriteScreen oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.initialTitle != null &&
        widget.initialTitle!.trim().isNotEmpty &&
        (widget.initialTitle != oldWidget.initialTitle || widget.queryNonce != oldWidget.queryNonce)) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        _openEditor(newTitle: widget.initialTitle!.trim());
      });
    }
  }

  @override
  void dispose() {
    _debounce?.cancel();
    _searchCtrl.dispose();
    super.dispose();
  }

  void _snack(String msg) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(msg), duration: const Duration(milliseconds: 1900)),
    );
  }

  Future<void> _load() async {
    final res = await widget.pi.listWriteNotes(
      q: _searchCtrl.text.trim(),
      folder: _folder,
      pinnedOnly: _pinnedOnly,
    );
    if (!mounted) return;
    setState(() {
      _loading = false;
      _offline = res['offline'] == true;
      _notes = ((res['notes'] as List?) ?? []).map((e) => Map<String, dynamic>.from(e as Map)).toList();
      final stats = (res['stats'] as Map?) ?? {};
      final rawF = (stats['folders'] as List?) ?? [];
      if (rawF.isNotEmpty) {
        _folders = rawF.map((e) => Map<String, dynamic>.from(e as Map)).toList();
      }
    });
  }

  Future<void> _syncNow() async {
    if (_syncing) return;
    HapticFeedback.lightImpact();
    setState(() => _syncing = true);
    final res = await widget.pi.syncWriteNow(forceAll: true);
    if (!mounted) return;
    setState(() => _syncing = false);
    if (res['ok'] == true) {
      _snack('Synced ${res['synced_count'] ?? 0} note(s) to iLearn & Gateway');
      _load();
    } else {
      _snack((res['error'] ?? 'PC Gateway offline — safely stored on Wakina Pi').toString());
    }
  }

  Future<void> _openEditor({Map<String, dynamic>? note, String? newTitle}) async {
    HapticFeedback.selectionClick();
    final changed = await Navigator.push<bool>(
      context,
      MaterialPageRoute(
        builder: (_) => _WakinaNoteEditorScreen(
          pi: widget.pi,
          initialNote: note,
          initialTitle: newTitle,
          defaultFolder: _folder == 'all' ? 'Inbox' : _folder,
        ),
      ),
    );
    if (changed == true || mounted) _load();
  }

  @override
  Widget build(BuildContext context) {
    final ws = widget.pi.writeStats;
    final pendingPi = (ws['pending_sync'] as num?)?.toInt() ?? 0;
    final pendingPhone = widget.pi.pendingOfflineDrafts;

    return Scaffold(
      backgroundColor: Colors.transparent,
      floatingActionButton: FloatingActionButton.extended(
        backgroundColor: MpColors.sky,
        foregroundColor: const Color(0xFF060B16),
        onPressed: () => _openEditor(),
        icon: const Icon(Icons.edit_rounded, size: 20),
        label: const Text('New Note', style: TextStyle(fontWeight: FontWeight.w800)),
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 10, 10, 4),
            child: Row(
              children: [
                const WakinaLogo(size: 30),
                const SizedBox(width: 10),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text('Wakina Write', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w800, letterSpacing: -0.3)),
                      Text(
                        _offline
                            ? 'Offline mode • $pendingPhone phone draft(s) queued'
                            : (pendingPi > 0
                                ? '${_notes.length} notes • $pendingPi queued for iLearn'
                                : '${_notes.length} notes • Synced to iLearn'),
                        style: TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.w600,
                          color: _offline ? MpColors.amber : (pendingPi > 0 ? MpColors.sky : MpColors.emerald),
                        ),
                      ),
                    ],
                  ),
                ),
                IconButton(
                  tooltip: 'Pinned Only',
                  onPressed: () {
                    setState(() => _pinnedOnly = !_pinnedOnly);
                    _load();
                  },
                  icon: Icon(
                    _pinnedOnly ? Icons.push_pin_rounded : Icons.push_pin_outlined,
                    size: 20,
                    color: _pinnedOnly ? MpColors.amber : MpColors.muted,
                  ),
                ),
                IconButton(
                  tooltip: 'Sync to iLearn now',
                  onPressed: _syncing ? null : _syncNow,
                  icon: _syncing
                      ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                      : const Icon(Icons.sync_rounded, color: MpColors.sky, size: 22),
                ),
              ],
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 6, 16, 8),
            child: TextField(
              controller: _searchCtrl,
              onChanged: (_) {
                _debounce?.cancel();
                _debounce = Timer(const Duration(milliseconds: 140), _load);
              },
              decoration: InputDecoration(
                hintText: 'Search Wakina Write notes...',
                prefixIcon: const Icon(Icons.search_rounded, size: 20),
                suffixIcon: _searchCtrl.text.isNotEmpty
                    ? IconButton(
                        icon: const Icon(Icons.close_rounded, size: 18),
                        onPressed: () {
                          _searchCtrl.clear();
                          _load();
                        },
                      )
                    : null,
              ),
            ),
          ),
          // Folder Filter Chips
          SizedBox(
            height: 36,
            child: ListView(
              scrollDirection: Axis.horizontal,
              padding: const EdgeInsets.symmetric(horizontal: 16),
              children: [
                _folderChip('all', 'All'),
                ...(_folders.isEmpty
                    ? ['Inbox', 'Lecture', 'Ideas', 'Projects', 'Meeting'].map((f) => _folderChip(f, f))
                    : _folders.map((f) => _folderChip(
                          (f['name'] ?? 'Inbox').toString(),
                          '${f['name']} (${f['count'] ?? 0})',
                        ))),
              ],
            ),
          ),
          const SizedBox(height: 8),
          Expanded(
            child: _loading
                ? ListView(
                    padding: const EdgeInsets.all(16),
                    children: const [
                      WakinaShimmer(height: 112),
                      SizedBox(height: 10),
                      WakinaShimmer(height: 112),
                      SizedBox(height: 10),
                      WakinaShimmer(height: 112),
                    ],
                  )
                : _notes.isEmpty
                    ? Center(
                        child: Padding(
                          padding: const EdgeInsets.all(28),
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              const WakinaLogo(size: 56),
                              const SizedBox(height: 14),
                              const Text('No notes here yet', style: TextStyle(fontSize: 17, fontWeight: FontWeight.w800)),
                              const SizedBox(height: 6),
                              const Text(
                                'Tap New Note to write directly to Wakina Pi (~10 ms) — automatically syncs to iLearn & Gateway.',
                                textAlign: TextAlign.center,
                                style: TextStyle(color: MpColors.muted, fontSize: 13, height: 1.45),
                              ),
                            ],
                          ),
                        ),
                      )
                    : RefreshIndicator(
                        onRefresh: _load,
                        child: GridView.builder(
                          padding: const EdgeInsets.fromLTRB(16, 4, 16, 92),
                          gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                            crossAxisCount: 2,
                            mainAxisSpacing: 10,
                            crossAxisSpacing: 10,
                            childAspectRatio: 0.94,
                          ),
                          itemCount: _notes.length,
                          itemBuilder: (_, i) {
                            final n = _notes[i];
                            final accent = _noteColors[(n['color'] ?? 'cyan').toString()] ?? MpColors.sky;
                            final isDraft = n['offline_draft'] == true;
                            final synced = n['synced'] == true;
                            final pinned = n['pinned'] == true;
                            final when = (n['updated_at'] ?? '').toString();
                            final shortWhen = when.length >= 16 ? when.substring(5, 16).replaceAll('T', ' ') : '';

                            return InkWell(
                              borderRadius: BorderRadius.circular(16),
                              onTap: () => _openEditor(note: n),
                              child: Container(
                                decoration: BoxDecoration(
                                  color: MpColors.card,
                                  borderRadius: BorderRadius.circular(16),
                                  border: Border.all(
                                    color: pinned ? accent.withValues(alpha: 0.45) : MpColors.border,
                                  ),
                                ),
                                clipBehavior: Clip.antiAlias,
                                child: Row(
                                  children: [
                                    Container(width: 4, color: accent),
                                    Expanded(
                                      child: Padding(
                                        padding: const EdgeInsets.fromLTRB(11, 11, 11, 10),
                                        child: Column(
                                          crossAxisAlignment: CrossAxisAlignment.start,
                                          children: [
                                            Row(
                                              children: [
                                                if (pinned)
                                                  Padding(
                                                    padding: const EdgeInsets.only(right: 4),
                                                    child: Icon(Icons.push_pin_rounded, size: 13, color: accent),
                                                  ),
                                                Expanded(
                                                  child: Text(
                                                    (n['title'] ?? 'Untitled Note').toString(),
                                                    maxLines: 2,
                                                    overflow: TextOverflow.ellipsis,
                                                    style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.w800, height: 1.2),
                                                  ),
                                                ),
                                                Container(
                                                  width: 7,
                                                  height: 7,
                                                  margin: const EdgeInsets.only(left: 4),
                                                  decoration: BoxDecoration(
                                                    shape: BoxShape.circle,
                                                    color: isDraft
                                                        ? MpColors.sky
                                                        : (synced ? MpColors.emerald : MpColors.amber),
                                                  ),
                                                ),
                                              ],
                                            ),
                                            const SizedBox(height: 6),
                                            Expanded(
                                              child: Text(
                                                (n['preview'] ?? '').toString().isEmpty
                                                    ? 'Empty note...'
                                                    : n['preview'].toString(),
                                                maxLines: 4,
                                                overflow: TextOverflow.ellipsis,
                                                style: const TextStyle(fontSize: 11.5, color: MpColors.muted, height: 1.38),
                                              ),
                                            ),
                                            const SizedBox(height: 6),
                                            Row(
                                              children: [
                                                Flexible(
                                                  child: Container(
                                                    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                                    decoration: BoxDecoration(
                                                      color: accent.withValues(alpha: 0.14),
                                                      borderRadius: BorderRadius.circular(99),
                                                    ),
                                                    child: Text(
                                                      (n['folder'] ?? 'Inbox').toString(),
                                                      maxLines: 1,
                                                      overflow: TextOverflow.ellipsis,
                                                      style: TextStyle(fontSize: 10, fontWeight: FontWeight.w700, color: accent),
                                                    ),
                                                  ),
                                                ),
                                                const SizedBox(width: 4),
                                                Text(
                                                  shortWhen,
                                                  style: const TextStyle(fontSize: 9.5, color: MpColors.muted),
                                                ),
                                              ],
                                            ),
                                          ],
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
          ),
        ],
      ),
    );
  }

  Widget _folderChip(String key, String label) {
    final active = _folder.toLowerCase() == key.toLowerCase();
    return Padding(
      padding: const EdgeInsets.only(right: 6),
      child: ChoiceChip(
        selected: active,
        selectedColor: MpColors.sky.withValues(alpha: 0.24),
        label: Text(label, style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w700)),
        onSelected: (_) {
          setState(() => _folder = key);
          _load();
        },
      ),
    );
  }
}

class _WakinaNoteEditorScreen extends StatefulWidget {
  final PiService pi;
  final Map<String, dynamic>? initialNote;
  final String? initialTitle;
  final String defaultFolder;

  const _WakinaNoteEditorScreen({
    required this.pi,
    this.initialNote,
    this.initialTitle,
    required this.defaultFolder,
  });

  @override
  State<_WakinaNoteEditorScreen> createState() => _WakinaNoteEditorScreenState();
}

class _WakinaNoteEditorScreenState extends State<_WakinaNoteEditorScreen> {
  final _titleCtrl = TextEditingController();
  final _bodyCtrl = TextEditingController();
  Timer? _autoSaveTimer;

  String _noteId = '';
  String _folder = 'Inbox';
  String _color = 'cyan';
  bool _pinned = false;
  int? _version;
  bool _readMode = false;
  bool _saving = false;
  bool _dirty = false;
  String _saveBadge = 'Ready';

  @override
  void initState() {
    super.initState();
    final n = widget.initialNote;
    if (n != null) {
      _noteId = (n['id'] ?? '').toString();
      _titleCtrl.text = (n['title'] ?? '').toString();
      _bodyCtrl.text = (n['content'] ?? '').toString();
      _folder = (n['folder'] ?? widget.defaultFolder).toString();
      _color = (n['color'] ?? 'cyan').toString();
      _pinned = n['pinned'] == true;
      _version = (n['version'] as num?)?.toInt();
      _saveBadge = n['offline_draft'] == true
          ? 'Phone Draft'
          : (n['synced'] == true ? 'Synced iLearn' : 'Saved on Pi');
      if (_bodyCtrl.text.isEmpty && _noteId.isNotEmpty) {
        _hydrateFull();
      }
    } else {
      _folder = widget.defaultFolder;
      if (widget.initialTitle != null) _titleCtrl.text = widget.initialTitle!;
      _saveBadge = 'New Note';
    }
  }

  Future<void> _hydrateFull() async {
    final r = await widget.pi.getWriteNote(_noteId);
    if (!mounted) return;
    if (r['ok'] == true && r['note'] is Map) {
      final n = Map<String, dynamic>.from(r['note'] as Map);
      setState(() {
        _bodyCtrl.text = (n['content'] ?? '').toString();
        _version = (n['version'] as num?)?.toInt();
      });
    }
  }

  @override
  void dispose() {
    _autoSaveTimer?.cancel();
    _titleCtrl.dispose();
    _bodyCtrl.dispose();
    super.dispose();
  }

  void _scheduleSave() {
    _dirty = true;
    setState(() => _saveBadge = 'Editing...');
    _autoSaveTimer?.cancel();
    _autoSaveTimer = Timer(const Duration(milliseconds: 550), _saveNow);
  }

  Future<void> _saveNow() async {
    _autoSaveTimer?.cancel();
    if (_saving) return;
    if (_noteId.isEmpty && _titleCtrl.text.trim().isEmpty && _bodyCtrl.text.trim().isEmpty) return;
    setState(() => _saving = true);
    final res = await widget.pi.saveWriteNote({
      'id': _noteId,
      'title': _titleCtrl.text.trim().isEmpty ? 'Untitled Note' : _titleCtrl.text.trim(),
      'content': _bodyCtrl.text,
      'folder': _folder,
      'color': _color,
      'pinned': _pinned,
      'base_version': _version,
      'source_device': 'Wakina Android',
    });
    if (!mounted) return;
    setState(() {
      _saving = false;
      if (res['ok'] == true && res['note'] is Map) {
        final saved = Map<String, dynamic>.from(res['note'] as Map);
        _noteId = (saved['id'] ?? _noteId).toString();
        _version = (saved['version'] as num?)?.toInt();
        _dirty = false;
        _saveBadge = res['offline_draft'] == true
            ? 'Offline Draft'
            : 'Pi (${res['save_ms'] ?? 10}ms)';
      }
    });
  }

  void _insertMd(String before, [String after = '']) {
    HapticFeedback.selectionClick();
    final sel = _bodyCtrl.selection;
    final text = _bodyCtrl.text;
    final start = sel.isValid ? sel.start : text.length;
    final end = sel.isValid ? sel.end : text.length;
    final selected = text.substring(start, end);
    final replacement = '$before$selected$after';
    _bodyCtrl.value = TextEditingValue(
      text: text.replaceRange(start, end, replacement),
      selection: TextSelection.collapsed(offset: start + before.length + selected.length),
    );
    _scheduleSave();
  }

  Future<void> _shareMarkdown() async {
    HapticFeedback.lightImpact();
    final dir = await getTemporaryDirectory();
    final safe = (_titleCtrl.text.trim().isEmpty ? 'wakina_note' : _titleCtrl.text.trim())
        .replaceAll(RegExp(r'[^a-zA-Z0-9._ -]'), '_');
    final f = File('${dir.path}/$safe.md');
    await f.writeAsString('# ${_titleCtrl.text.trim()}\n\n${_bodyCtrl.text}', flush: true);
    await widget.pi.shareLocalFile(f.path, mime: 'text/markdown', title: 'Share Wakina Note');
  }

  Future<void> _pickFolderDialog() async {
    final ctrl = TextEditingController(text: _folder);
    final chosen = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: MpColors.surface,
        title: const Text('Folder or iLearn Course'),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Wrap(
              spacing: 6,
              runSpacing: 6,
              children: ['Inbox', 'Lecture', 'Ideas', 'Projects', 'Meeting', 'SCS 2210']
                  .map((f) => ActionChip(
                        label: Text(f, style: const TextStyle(fontSize: 12)),
                        onPressed: () => Navigator.pop(ctx, f),
                      ))
                  .toList(),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: ctrl,
              decoration: const InputDecoration(hintText: 'Or type custom course/folder...'),
            ),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(ctx, ctrl.text.trim()), child: const Text('Set')),
        ],
      ),
    );
    ctrl.dispose();
    if (chosen != null && chosen.isNotEmpty) {
      setState(() => _folder = chosen);
      _scheduleSave();
    }
  }

  @override
  Widget build(BuildContext context) {
    final accent = _noteColors[_color] ?? MpColors.sky;
    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (didPop, _) async {
        if (didPop) return;
        if (_dirty) await _saveNow();
        if (context.mounted) Navigator.pop(context, true);
      },
      child: Scaffold(
        appBar: AppBar(
          leading: IconButton(
            icon: const Icon(Icons.arrow_back_rounded),
            onPressed: () async {
              if (_dirty) await _saveNow();
              if (context.mounted) Navigator.pop(context, true);
            },
          ),
          title: Row(
            children: [
              GestureDetector(
                onTap: _pickFolderDialog,
                child: Container(
                  padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
                  decoration: BoxDecoration(
                    color: accent.withValues(alpha: 0.16),
                    borderRadius: BorderRadius.circular(99),
                    border: Border.all(color: accent.withValues(alpha: 0.4)),
                  ),
                  child: Text('📁 $_folder', style: TextStyle(fontSize: 11.5, color: accent, fontWeight: FontWeight.w700)),
                ),
              ),
              const SizedBox(width: 8),
              Flexible(
                child: Text(
                  _saveBadge,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(fontSize: 11, color: MpColors.emerald, fontWeight: FontWeight.w700),
                ),
              ),
            ],
          ),
          actions: [
            IconButton(
              tooltip: _readMode ? 'Edit Markdown' : 'Reader Preview',
              onPressed: () => setState(() => _readMode = !_readMode),
              icon: Icon(_readMode ? Icons.edit_rounded : Icons.visibility_rounded, color: MpColors.sky),
            ),
            IconButton(
              tooltip: 'Pin Note',
              onPressed: () {
                HapticFeedback.lightImpact();
                setState(() => _pinned = !_pinned);
                _scheduleSave();
              },
              icon: Icon(
                _pinned ? Icons.push_pin_rounded : Icons.push_pin_outlined,
                color: _pinned ? MpColors.amber : MpColors.muted,
              ),
            ),
            PopupMenuButton<String>(
              onSelected: (v) async {
                if (v == 'share') {
                  await _shareMarkdown();
                } else if (v == 'delete' && _noteId.isNotEmpty) {
                  await widget.pi.deleteWriteNote(_noteId);
                  if (context.mounted) Navigator.pop(context, true);
                } else if (_noteColors.containsKey(v)) {
                  setState(() => _color = v);
                  _scheduleSave();
                }
              },
              itemBuilder: (_) => [
                const PopupMenuItem(value: 'share', child: Text('Share .md file')),
                ..._noteColors.keys.map((k) => PopupMenuItem(
                      value: k,
                      child: Row(
                        children: [
                          Container(width: 12, height: 12, decoration: BoxDecoration(shape: BoxShape.circle, color: _noteColors[k])),
                          const SizedBox(width: 8),
                          Text('Accent: ${k[0].toUpperCase()}${k.substring(1)}'),
                        ],
                      ),
                    )),
                if (_noteId.isNotEmpty)
                  const PopupMenuItem(
                    value: 'delete',
                    child: Text('Delete Note', style: TextStyle(color: MpColors.rose)),
                  ),
              ],
            ),
          ],
        ),
        body: Column(
          children: [
            Expanded(
              child: _readMode
                  ? SingleChildScrollView(
                      padding: const EdgeInsets.fromLTRB(20, 14, 20, 32),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            _titleCtrl.text.trim().isEmpty ? 'Untitled Note' : _titleCtrl.text.trim(),
                            style: const TextStyle(fontSize: 24, fontWeight: FontWeight.w800, letterSpacing: -0.4),
                          ),
                          const SizedBox(height: 14),
                          MarkdownBody(
                            data: _bodyCtrl.text.isEmpty ? '_Empty note_' : _bodyCtrl.text,
                            selectable: true,
                            styleSheet: MarkdownStyleSheet(
                              p: const TextStyle(fontSize: 15, height: 1.65, color: Color(0xFFE2E8F0)),
                              h1: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800, color: Colors.white),
                              h2: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800, color: Colors.white),
                              code: const TextStyle(backgroundColor: Color(0xFF1E293B), color: Color(0xFF7DD3FC)),
                            ),
                          ),
                        ],
                      ),
                    )
                  : Padding(
                      padding: const EdgeInsets.fromLTRB(18, 10, 18, 6),
                      child: Column(
                        children: [
                          TextField(
                            controller: _titleCtrl,
                            onChanged: (_) => _scheduleSave(),
                            style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800, letterSpacing: -0.3),
                            decoration: const InputDecoration(
                              filled: false,
                              border: InputBorder.none,
                              enabledBorder: InputBorder.none,
                              focusedBorder: InputBorder.none,
                              hintText: 'Note title...',
                            ),
                          ),
                          const Divider(height: 1, color: MpColors.border),
                          Expanded(
                            child: TextField(
                              controller: _bodyCtrl,
                              onChanged: (_) => _scheduleSave(),
                              maxLines: null,
                              expands: true,
                              textAlignVertical: TextAlignVertical.top,
                              style: const TextStyle(fontSize: 15, height: 1.62),
                              decoration: const InputDecoration(
                                filled: false,
                                border: InputBorder.none,
                                enabledBorder: InputBorder.none,
                                focusedBorder: InputBorder.none,
                                hintText: 'Write anything — saves to Wakina Pi in ~10ms, syncs to iLearn & Gateway...',
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
            ),
            // Docked Above-Keyboard Markdown Formatting Toolbar
            if (!_readMode)
              Container(
                height: 46,
                decoration: const BoxDecoration(
                  color: MpColors.surface,
                  border: Border(top: BorderSide(color: MpColors.border)),
                ),
                child: ListView(
                  scrollDirection: Axis.horizontal,
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                  children: [
                    _fmtBtn('H1', () => _insertMd('\n# ')),
                    _fmtBtn('H2', () => _insertMd('\n## ')),
                    _fmtBtn('Bold', () => _insertMd('**', '**')),
                    _fmtBtn('Italic', () => _insertMd('*', '*')),
                    _fmtBtn('☑ Task', () => _insertMd('\n- [ ] ')),
                    _fmtBtn('• List', () => _insertMd('\n- ')),
                    _fmtBtn('Code', () => _insertMd('`', '`')),
                    _fmtBtn('Quote', () => _insertMd('\n> ')),
                  ],
                ),
              ),
          ],
        ),
      ),
    );
  }

  Widget _fmtBtn(String lbl, VoidCallback onTap) {
    return Padding(
      padding: const EdgeInsets.only(right: 6),
      child: OutlinedButton(
        style: OutlinedButton.styleFrom(
          padding: const EdgeInsets.symmetric(horizontal: 11),
          minimumSize: const Size(0, 32),
          side: const BorderSide(color: MpColors.border),
          foregroundColor: Colors.white,
        ),
        onPressed: onTap,
        child: Text(lbl, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700)),
      ),
    );
  }
}
