import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../services/pi_service.dart';
import '../theme.dart';

class CameraScreen extends StatefulWidget {
  final PiService pi;
  const CameraScreen({super.key, required this.pi});

  @override
  State<CameraScreen> createState() => _CameraScreenState();
}

class _CameraScreenState extends State<CameraScreen> {
  bool _streaming = false;
  bool _snapping = false;
  Uint8List? _frameBytes;
  double _fps = 0;
  int _framesInWindow = 0;
  DateTime _fpsStart = DateTime.now();
  List<Map<String, dynamic>> _snapshots = [];

  @override
  void initState() {
    super.initState();
    _loadSnapshots();
  }

  @override
  void dispose() {
    if (_streaming) {
      _streaming = false;
      widget.pi.stopCamera(force: false);
    }
    super.dispose();
  }

  Future<void> _loadSnapshots() async {
    final res = await widget.pi.listCameraSnapshots();
    if (!mounted) return;
    if (res['ok'] == true && res['snapshots'] is List) {
      setState(() {
        _snapshots = (res['snapshots'] as List).map((e) => Map<String, dynamic>.from(e as Map)).toList();
      });
    }
  }

  Future<void> _startLoop() async {
    HapticFeedback.lightImpact();
    setState(() {
      _streaming = true;
      _fps = 0;
      _framesInWindow = 0;
      _fpsStart = DateTime.now();
    });

    while (_streaming && mounted) {
      final t0 = DateTime.now();
      final bytes = await widget.pi.fetchCameraFrame();
      if (!_streaming || !mounted) break;
      if (bytes != null) {
        _framesInWindow++;
        final elapsed = DateTime.now().difference(_fpsStart).inMilliseconds / 1000.0;
        if (elapsed >= 1.5) {
          _fps = _framesInWindow / elapsed;
          _framesInWindow = 0;
          _fpsStart = DateTime.now();
        }
        setState(() => _frameBytes = bytes);
        final spent = DateTime.now().difference(t0).inMilliseconds;
        final wait = (85 - spent).clamp(15, 85);
        await Future.delayed(Duration(milliseconds: wait));
      } else {
        await Future.delayed(const Duration(milliseconds: 500));
      }
    }
  }

  Future<void> _stopLoop() async {
    HapticFeedback.lightImpact();
    setState(() {
      _streaming = false;
      _fps = 0;
    });
    await widget.pi.stopCamera();
  }

  Future<void> _snapAndSave() async {
    HapticFeedback.mediumImpact();
    setState(() => _snapping = true);
    final res = await widget.pi.saveCameraSnapshot();
    if (!mounted) return;
    setState(() => _snapping = false);
    if (res['ok'] == true) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('📷 Saved ${res['name']} to Wakina Gallery')),
      );
      _loadSnapshots();
    } else {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text((res['error'] ?? 'Snapshot failed').toString())),
      );
    }
  }

  void _openSnapshotSheet(Map<String, dynamic> snap) {
    final name = (snap['name'] ?? '').toString();
    final url = widget.pi.snapshotUrl(name);
    showDialog(
      context: context,
      builder: (ctx) => Dialog(
        backgroundColor: MpColors.surface,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
        clipBehavior: Clip.antiAlias,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            AspectRatio(
              aspectRatio: 4 / 3,
              child: InteractiveViewer(
                child: Image.network(url, fit: BoxFit.contain),
              ),
            ),
            Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(name, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700)),
                  const SizedBox(height: 10),
                  Row(
                    children: [
                      Expanded(
                        child: FilledButton.icon(
                          onPressed: () async {
                            final local = await widget.pi.downloadToCache(
                              '/api/camera/snapshot_file?name=${Uri.encodeQueryComponent(name)}',
                              name,
                            );
                            if (local != null) {
                              await widget.pi.shareLocalFile(local, mime: 'image/jpeg', title: 'Share Wakina Photo');
                            }
                          },
                          icon: const Icon(Icons.share_rounded, size: 17),
                          label: const Text('Share'),
                        ),
                      ),
                      const SizedBox(width: 8),
                      OutlinedButton.icon(
                        style: OutlinedButton.styleFrom(
                          foregroundColor: MpColors.rose,
                          side: BorderSide(color: MpColors.rose.withValues(alpha: 0.45)),
                        ),
                        onPressed: () async {
                          Navigator.pop(ctx);
                          await widget.pi.deleteCameraSnapshot(name);
                          _loadSnapshots();
                        },
                        icon: const Icon(Icons.delete_outline_rounded, size: 17),
                        label: const Text('Delete'),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF03060C),
      appBar: AppBar(
        backgroundColor: const Color(0xFF060A13),
        title: const Text('Wakina IMX500 Camera'),
        actions: [
          Container(
            margin: const EdgeInsets.only(right: 14),
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
            decoration: BoxDecoration(
              color: (_streaming ? MpColors.emerald : MpColors.dim).withValues(alpha: 0.18),
              borderRadius: BorderRadius.circular(99),
            ),
            child: Text(
              _streaming ? (_fps > 0 ? '● LIVE ${_fps.toStringAsFixed(1)} FPS' : '● LIVE') : 'IDLE (COOL)',
              style: TextStyle(
                fontSize: 11,
                fontWeight: FontWeight.w800,
                color: _streaming ? MpColors.emerald : MpColors.muted,
              ),
            ),
          ),
        ],
      ),
      body: Column(
        children: [
          Expanded(
            child: Center(
              child: _frameBytes != null
                  ? InteractiveViewer(
                      minScale: 1.0,
                      maxScale: 4.0,
                      child: Image.memory(
                        _frameBytes!,
                        gaplessPlayback: true,
                        fit: BoxFit.contain,
                      ),
                    )
                  : Padding(
                      padding: const EdgeInsets.all(28),
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(
                            _streaming ? Icons.videocam_rounded : Icons.videocam_off_rounded,
                            size: 62,
                            color: _streaming ? MpColors.sky : MpColors.dim,
                          ),
                          const SizedBox(height: 14),
                          Text(
                            _streaming ? 'Waking Sony IMX500 sensor...' : 'Sony IMX500 Standing By',
                            style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800),
                          ),
                          const SizedBox(height: 8),
                          const Text(
                            'Pinch to zoom once live. Tap Snap to archive photos straight into Wakina Gallery & share anywhere.',
                            textAlign: TextAlign.center,
                            style: TextStyle(color: MpColors.muted, fontSize: 13),
                          ),
                        ],
                      ),
                    ),
            ),
          ),
          // IMX500 On-Pi Snapshot Gallery Strip
          if (_snapshots.isNotEmpty)
            Container(
              height: 88,
              padding: const EdgeInsets.symmetric(vertical: 8),
              decoration: const BoxDecoration(
                color: Color(0xFF060B15),
                border: Border(top: BorderSide(color: MpColors.border)),
              ),
              child: ListView.separated(
                scrollDirection: Axis.horizontal,
                padding: const EdgeInsets.symmetric(horizontal: 14),
                itemCount: _snapshots.length,
                separatorBuilder: (_, _) => const SizedBox(width: 8),
                itemBuilder: (_, i) {
                  final s = _snapshots[i];
                  final name = (s['name'] ?? '').toString();
                  return GestureDetector(
                    onTap: () => _openSnapshotSheet(s),
                    child: ClipRRect(
                      borderRadius: BorderRadius.circular(10),
                      child: Image.network(
                        widget.pi.snapshotUrl(name),
                        width: 96,
                        height: 70,
                        fit: BoxFit.cover,
                        errorBuilder: (_, _, _) => Container(width: 96, color: MpColors.card),
                      ),
                    ),
                  );
                },
              ),
            ),
          Container(
            padding: const EdgeInsets.fromLTRB(18, 14, 18, 22),
            decoration: const BoxDecoration(
              color: Color(0xFF070B13),
              border: Border(top: BorderSide(color: MpColors.border)),
            ),
            child: Row(
              children: [
                Expanded(
                  child: FilledButton.icon(
                    style: FilledButton.styleFrom(
                      backgroundColor: _streaming ? MpColors.rose : MpColors.indigo,
                      padding: const EdgeInsets.symmetric(vertical: 14),
                    ),
                    onPressed: _streaming ? _stopLoop : _startLoop,
                    icon: Icon(_streaming ? Icons.stop_rounded : Icons.play_arrow_rounded),
                    label: Text(_streaming ? 'Stop Live View' : 'Start Live View'),
                  ),
                ),
                const SizedBox(width: 12),
                FilledButton.tonalIcon(
                  style: FilledButton.styleFrom(
                    backgroundColor: MpColors.emerald.withValues(alpha: 0.2),
                    foregroundColor: MpColors.emerald,
                    padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 14),
                  ),
                  onPressed: _snapping ? null : _snapAndSave,
                  icon: _snapping
                      ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                      : const Icon(Icons.camera_alt_rounded),
                  label: const Text('Snap'),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
