import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../services/pi_service.dart';
import '../theme.dart';
import '../widgets/wakina_logo.dart';
import 'viewer_screen.dart';

class PiLibraryScreen extends StatefulWidget {
  final PiService pi;
  const PiLibraryScreen({super.key, required this.pi});

  @override
  State<PiLibraryScreen> createState() => _PiLibraryScreenState();
}

class _PiLibraryScreenState extends State<PiLibraryScreen> {
  final _searchCtrl = TextEditingController();
  Timer? _debounce;
  List<Map<String, dynamic>> _items = [];
  Map<String, dynamic> _stats = {};
  bool _loading = true;
  bool _uploading = false;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _debounce?.cancel();
    _searchCtrl.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    if (!mounted) return;
    setState(() => _loading = true);
    final q = Uri.encodeQueryComponent(_searchCtrl.text.trim());
    final res = await widget.pi.getJson('/api/pi_library/list?q=$q');
    if (!mounted) return;
    setState(() {
      _loading = false;
      if (res['ok'] == true) {
        _items = ((res['items'] as List?) ?? []).map((e) => Map<String, dynamic>.from(e as Map)).toList();
        _stats = Map<String, dynamic>.from((res['stats'] as Map?) ?? {});
      }
    });
  }

  Future<void> _download(Map<String, dynamic> it) async {
    final id = (it['safe_id'] ?? it['id']).toString();
    final fname = (it['file_name'] ?? '${it['title']}.${it['extension'] ?? 'md'}').toString();
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Downloading $fname...')));
    final err = await widget.pi.downloadAndOpen('/api/pi_library/file?id=${Uri.encodeQueryComponent(id)}&download=1', fname);
    if (!mounted) return;
    if (err != null) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(err)));
  }

  Future<void> _delete(Map<String, dynamic> it) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: MpColors.surface,
        title: const Text('Remove Offline Copy?'),
        content: Text('Remove "${it['title']}" from Master Pi SD card? (Original in iLearn is untouched.)'),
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
    if (ok != true || !mounted) return;
    final res = await widget.pi.postJson('/api/pi_library/delete', {'id': (it['safe_id'] ?? it['id']).toString()});
    if (!mounted) return;
    if (res['ok'] == true) {
      await widget.pi.refreshStatus();
      if (mounted) _load();
    }
  }

  Future<void> _uploadFromPhone() async {
    if (_uploading) return;
    HapticFeedback.lightImpact();
    final picked = await widget.pi.pickLocalFile();
    if (picked == null || !mounted) return;
    setState(() => _uploading = true);
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text('Uploading "${picked['name']}" to Wakina Library...')),
    );
    final res = await widget.pi.uploadPickedFileToPiLibrary(picked);
    if (!mounted) return;
    setState(() => _uploading = false);
    if (res['ok'] == true) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('✓ Uploaded "${picked['name']}" to Wakina SD!')),
      );
      _load();
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text((res['error'] ?? 'Upload failed').toString())),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('📚 Wakina Library'),
            Text(
              '${_stats['count'] ?? _items.length} offline docs • ${_stats['total_mb'] ?? 0} MB on Wakina SD',
              style: const TextStyle(fontSize: 11.5, color: MpColors.emerald, fontWeight: FontWeight.w600),
            ),
          ],
        ),
        actions: [
          IconButton(
            tooltip: 'Upload File from Phone to Wakina',
            onPressed: _uploading ? null : _uploadFromPhone,
            icon: _uploading
                ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                : const Icon(Icons.upload_file_rounded, color: MpColors.sky),
          ),
          IconButton(onPressed: _load, icon: const Icon(Icons.refresh_rounded)),
        ],
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 8, 16, 10),
            child: TextField(
              controller: _searchCtrl,
              onChanged: (_) {
                _debounce?.cancel();
                _debounce = Timer(const Duration(milliseconds: 180), _load);
              },
              decoration: const InputDecoration(
                hintText: 'Search offline Pi Library...',
                prefixIcon: Icon(Icons.search_rounded),
              ),
            ),
          ),
          Expanded(
            child: _loading
                ? ListView(
                    padding: const EdgeInsets.all(16),
                    children: const [
                      WakinaShimmer(height: 108),
                      SizedBox(height: 10),
                      WakinaShimmer(height: 108),
                      SizedBox(height: 10),
                      WakinaShimmer(height: 108),
                    ],
                  )
                : _items.isEmpty
                    ? const Center(
                        child: Padding(
                          padding: EdgeInsets.all(28),
                          child: Text(
                            'No offline files saved yet.\n\nSearch any note or PDF in QLinker and tap "Add to Pi" to save it here for 100% offline reading.',
                            textAlign: TextAlign.center,
                            style: TextStyle(color: MpColors.muted, height: 1.6),
                          ),
                        ),
                      )
                    : RefreshIndicator(
                        onRefresh: _load,
                        child: ListView.builder(
                          padding: const EdgeInsets.fromLTRB(16, 4, 16, 28),
                          itemCount: _items.length,
                          itemBuilder: (_, i) {
                            final it = _items[i];
                            final ext = (it['extension'] ?? 'doc').toString().toUpperCase();
                            final kind = (it['viewable_kind'] ?? '').toString();
                            final col = kind == 'pdf' ? MpColors.rose : (kind == 'download' ? MpColors.amber : MpColors.emerald);
                            return Container(
                              margin: const EdgeInsets.only(bottom: 12),
                              padding: const EdgeInsets.all(16),
                              decoration: BoxDecoration(
                                color: MpColors.card,
                                borderRadius: BorderRadius.circular(16),
                                border: Border.all(color: MpColors.border),
                              ),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  InkWell(
                                    onTap: () async {
                                      final changed = await Navigator.push<bool>(
                                        context,
                                        MaterialPageRoute(
                                          builder: (_) => ViewerScreen(pi: widget.pi, origin: 'pi_library', doc: it),
                                        ),
                                      );
                                      if (changed == true) _load();
                                    },
                                    child: Row(
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      children: [
                                        Container(
                                          width: 44,
                                          height: 44,
                                          decoration: BoxDecoration(
                                            color: col.withValues(alpha: 0.16),
                                            borderRadius: BorderRadius.circular(12),
                                          ),
                                          child: Icon(
                                            kind == 'pdf'
                                                ? Icons.picture_as_pdf_rounded
                                                : (kind == 'download' ? Icons.insert_drive_file_rounded : Icons.description_rounded),
                                            color: col,
                                          ),
                                        ),
                                        const SizedBox(width: 12),
                                        Expanded(
                                          child: Column(
                                            crossAxisAlignment: CrossAxisAlignment.start,
                                            children: [
                                              Text((it['title'] ?? 'Document').toString(), style: const TextStyle(fontSize: 15.5, fontWeight: FontWeight.w800)),
                                              const SizedBox(height: 3),
                                              Text(
                                                '${it['course'] ?? 'General'} • $ext • ${fmtBytes(it['size'] as num?)}',
                                                style: const TextStyle(fontSize: 12, color: MpColors.sky),
                                              ),
                                              if ((it['preview'] ?? '').toString().isNotEmpty) ...[
                                                const SizedBox(height: 6),
                                                Text(
                                                  it['preview'].toString(),
                                                  maxLines: 2,
                                                  overflow: TextOverflow.ellipsis,
                                                  style: const TextStyle(fontSize: 12, color: MpColors.muted, height: 1.4),
                                                ),
                                              ],
                                            ],
                                          ),
                                        ),
                                      ],
                                    ),
                                  ),
                                  const SizedBox(height: 12),
                                  Row(
                                    children: [
                                      Expanded(
                                        child: FilledButton.tonalIcon(
                                          onPressed: () async {
                                            final changed = await Navigator.push<bool>(
                                              context,
                                              MaterialPageRoute(
                                                builder: (_) => ViewerScreen(pi: widget.pi, origin: 'pi_library', doc: it),
                                              ),
                                            );
                                            if (changed == true) _load();
                                          },
                                          icon: const Icon(Icons.visibility_rounded, size: 17),
                                          label: const Text('Open'),
                                        ),
                                      ),
                                      const SizedBox(width: 8),
                                      OutlinedButton.icon(
                                        onPressed: () => _download(it),
                                        icon: const Icon(Icons.download_rounded, size: 17),
                                        label: const Text('Download'),
                                      ),
                                      const SizedBox(width: 6),
                                      IconButton(
                                        onPressed: () => _delete(it),
                                        icon: const Icon(Icons.delete_outline_rounded, color: MpColors.rose),
                                      ),
                                    ],
                                  ),
                                ],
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
}

