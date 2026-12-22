import 'package:flutter/material.dart';
import 'package:flutter_markdown/flutter_markdown.dart';
import '../services/pi_service.dart';
import '../theme.dart';

class ViewerScreen extends StatefulWidget {
  final PiService pi;
  final String origin; // 'ilearn' | 'pi_library'
  final Map<String, dynamic> doc;

  const ViewerScreen({
    super.key,
    required this.pi,
    required this.origin,
    required this.doc,
  });

  @override
  State<ViewerScreen> createState() => _ViewerScreenState();
}

class _ViewerScreenState extends State<ViewerScreen> {
  bool _loading = true;
  bool _busyAction = false;
  bool _inPiLib = false;
  String? _error;
  String? _textContent;
  late Map<String, dynamic> _meta;

  @override
  void initState() {
    super.initState();
    _meta = Map<String, dynamic>.from(widget.doc);
    _inPiLib = widget.origin == 'pi_library' || _meta['in_pi_library'] == true;
    _load();
  }

  String get _docId => (_meta['safe_id'] ?? _meta['id'] ?? '').toString();
  String get _ext => (_meta['extension'] ?? 'doc').toString().toLowerCase();
  String get _kind => (_meta['viewable_kind'] ?? (_meta['is_text'] == true ? 'markdown' : 'download')).toString();
  String get _fileName => (_meta['file_name'] ?? '${_meta['title'] ?? 'document'}.$_ext').toString();

  String get _downloadRelUrl {
    if (widget.origin == 'pi_library') {
      return '/api/pi_library/file?id=${Uri.encodeQueryComponent(_docId)}&download=1';
    }
    return '/api/ilearn/download?id=${Uri.encodeQueryComponent((_meta['id'] ?? '').toString())}&source=${Uri.encodeQueryComponent((_meta['source'] ?? '').toString())}';
  }

  String get _streamRelUrl {
    if (widget.origin == 'pi_library') {
      return '/api/pi_library/file?id=${Uri.encodeQueryComponent(_docId)}';
    }
    return '/api/ilearn/stream?id=${Uri.encodeQueryComponent((_meta['id'] ?? '').toString())}&source=${Uri.encodeQueryComponent((_meta['source'] ?? '').toString())}';
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    if (widget.origin == 'pi_library') {
      final d = await widget.pi.getJson('/api/pi_library/item?id=${Uri.encodeQueryComponent(_docId)}');
      if (!mounted) return;
      if (d['ok'] == true) {
        if (d['item'] is Map) _meta = {..._meta, ...Map<String, dynamic>.from(d['item'])};
        _textContent = d['content']?.toString();
      } else {
        _error = d['error']?.toString() ?? 'Unable to open offline file';
      }
    } else if (_kind == 'markdown' || _kind == 'text') {
      final id = (_meta['id'] ?? '').toString();
      final src = (_meta['source'] ?? '').toString();
      final d = await widget.pi.getJson(
        '/api/ilearn/note?id=${Uri.encodeQueryComponent(id)}&source=${Uri.encodeQueryComponent(src)}',
      );
      if (!mounted) return;
      if (d['ok'] == true || d['success'] == true) {
        _textContent = (d['content'] ?? '').toString();
      } else {
        _error = d['error']?.toString() ?? 'Could not fetch document';
      }
    }
    if (mounted) setState(() => _loading = false);
  }

  Future<void> _downloadAndOpen() async {
    setState(() => _busyAction = true);
    final err = await widget.pi.downloadAndOpen(_downloadRelUrl, _fileName);
    if (!mounted) return;
    setState(() => _busyAction = false);
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(err ?? 'Opened $_fileName')),
    );
  }

  Future<void> _pinToPi() async {
    setState(() => _busyAction = true);
    final res = await widget.pi.importToPiLibrary(_meta);
    if (!mounted) return;
    setState(() {
      _busyAction = false;
      if (res['ok'] == true) _inPiLib = true;
    });
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(res['ok'] == true ? 'Saved offline to Pi Library!' : (res['error']?.toString() ?? 'Save failed'))),
    );
  }

  Future<void> _removePi() async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: MpColors.surface,
        title: const Text('Remove Offline Copy?'),
        content: const Text('This removes only the local copy on Master Pi. Original in iLearn is untouched.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancel')),
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: MpColors.rose),
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('Remove'),
          ),
        ],
      ),
    );
    if (ok != true) return;
    final res = await widget.pi.postJson('/api/pi_library/delete', {'id': _docId});
    await widget.pi.refreshStatus();
    if (!mounted) return;
    if (res['ok'] == true) {
      Navigator.pop(context, true);
    }
  }

  @override
  Widget build(BuildContext context) {
    final title = (_meta['title'] ?? 'Document').toString();
    final course = (_meta['course'] ?? 'General').toString();
    final size = fmtBytes(_meta['size'] as num?);

    return Scaffold(
      appBar: AppBar(
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(title, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 16)),
            Text(
              '$course • ${_ext.toUpperCase()} • $size',
              style: const TextStyle(fontSize: 11, color: MpColors.muted, fontWeight: FontWeight.w500),
            ),
          ],
        ),
        actions: [
          IconButton(
            tooltip: 'Download & Open',
            onPressed: _busyAction ? null : _downloadAndOpen,
            icon: const Icon(Icons.download_rounded, color: MpColors.sky),
          ),
          if (widget.origin == 'ilearn')
            IconButton(
              tooltip: _inPiLib ? 'Saved in Pi Library' : 'Add to Pi Library',
              onPressed: (_busyAction || _inPiLib) ? null : _pinToPi,
              icon: Icon(
                _inPiLib ? Icons.check_circle_rounded : Icons.bookmark_add_rounded,
                color: MpColors.emerald,
              ),
            ),
          if (widget.origin == 'pi_library')
            IconButton(
              tooltip: 'Remove Copy',
              onPressed: _busyAction ? null : _removePi,
              icon: const Icon(Icons.delete_outline_rounded, color: MpColors.rose),
            ),
        ],
      ),
      body: _buildBody(),
    );
  }

  Widget _buildBody() {
    if (_loading) {
      return const Center(child: CircularProgressIndicator());
    }
    if (_error != null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(28),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.error_outline_rounded, size: 48, color: MpColors.amber),
              const SizedBox(height: 12),
              Text(_error!, textAlign: TextAlign.center, style: const TextStyle(color: MpColors.muted)),
              const SizedBox(height: 18),
              FilledButton.icon(
                onPressed: _downloadAndOpen,
                icon: const Icon(Icons.download_rounded),
                label: const Text('Try Direct Download'),
              ),
            ],
          ),
        ),
      );
    }

    if (_textContent != null) {
      if (_kind == 'markdown') {
        return Markdown(
          data: _textContent!,
          selectable: true,
          padding: const EdgeInsets.fromLTRB(20, 16, 20, 40),
          styleSheet: MarkdownStyleSheet(
            p: const TextStyle(fontSize: 15, height: 1.65, color: Color(0xFFE2E8F0)),
            h1: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800, color: Colors.white),
            h2: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700, color: Colors.white),
            h3: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700, color: MpColors.sky),
            code: const TextStyle(
              fontFamily: 'monospace',
              fontSize: 13,
              backgroundColor: Color(0xFF151F33),
              color: Color(0xFF93C5FD),
            ),
            codeblockDecoration: BoxDecoration(
              color: const Color(0xFF060912),
              borderRadius: BorderRadius.circular(12),
              border: Border.all(color: MpColors.border),
            ),
            blockquoteDecoration: BoxDecoration(
              color: MpColors.sky.withValues(alpha: 0.08),
              border: const Border(left: BorderSide(color: MpColors.sky, width: 3)),
            ),
          ),
        );
      }
      return SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(18, 16, 18, 40),
        child: SelectableText(
          _textContent!,
          style: const TextStyle(fontFamily: 'monospace', fontSize: 13.5, height: 1.6, color: Color(0xFFE2E8F0)),
        ),
      );
    }

    if (_kind == 'image') {
      return Center(
        child: InteractiveViewer(
          minScale: 0.5,
          maxScale: 5.0,
          child: Image.network(
            '${widget.pi.baseUrl}$_streamRelUrl',
            fit: BoxFit.contain,
            loadingBuilder: (_, child, prog) => prog == null
                ? child
                : const Center(child: CircularProgressIndicator()),
            errorBuilder: (_, _, _) => Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Icon(Icons.broken_image_outlined, size: 48, color: MpColors.amber),
                const SizedBox(height: 10),
                const Text('Image could not be loaded right now.', style: TextStyle(color: MpColors.muted)),
                const SizedBox(height: 14),
                FilledButton.icon(
                  onPressed: _downloadAndOpen,
                  icon: const Icon(Icons.download_rounded),
                  label: const Text('Try Download'),
                ),
              ],
            ),
          ),
        ),
      );
    }

    // PDF or binary file -> clean native Download & Open card
    final isPdf = _kind == 'pdf';
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(28),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 82,
              height: 82,
              decoration: BoxDecoration(
                color: (isPdf ? MpColors.rose : MpColors.amber).withValues(alpha: 0.16),
                borderRadius: BorderRadius.circular(22),
                border: Border.all(color: (isPdf ? MpColors.rose : MpColors.amber).withValues(alpha: 0.4)),
              ),
              child: Icon(
                isPdf ? Icons.picture_as_pdf_rounded : Icons.insert_drive_file_rounded,
                size: 42,
                color: isPdf ? MpColors.rose : MpColors.amber,
              ),
            ),
            const SizedBox(height: 18),
            Text(
              (_meta['title'] ?? _fileName).toString(),
              textAlign: TextAlign.center,
              style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 8),
            Text(
              isPdf
                  ? 'Tap below to download and open this PDF smoothly in your phone\'s native PDF reader.'
                  : '.${_ext.toUpperCase()} files open best externally. Download to open on your phone${widget.origin == 'ilearn' ? ' or pin to Pi Library.' : '.'}',
              textAlign: TextAlign.center,
              style: const TextStyle(color: MpColors.muted, height: 1.5),
            ),
            const SizedBox(height: 24),
            FilledButton.icon(
              style: FilledButton.styleFrom(
                backgroundColor: MpColors.indigo,
                padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 14),
              ),
              onPressed: _busyAction ? null : _downloadAndOpen,
              icon: _busyAction
                  ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                  : const Icon(Icons.download_rounded),
              label: Text(_busyAction ? 'Downloading...' : 'Download & Open (${fmtBytes(_meta['size'] as num?)})'),
            ),
            if (widget.origin == 'ilearn') ...[
              const SizedBox(height: 12),
              OutlinedButton.icon(
                style: OutlinedButton.styleFrom(
                  foregroundColor: MpColors.emerald,
                  side: BorderSide(color: MpColors.emerald.withValues(alpha: 0.5)),
                  padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
                ),
                onPressed: (_busyAction || _inPiLib) ? null : _pinToPi,
                icon: Icon(_inPiLib ? Icons.check_circle_rounded : Icons.bookmark_add_rounded),
                label: Text(_inPiLib ? 'Saved in Pi Library' : 'Add to Pi Library (Offline)'),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

