import 'dart:async';
import 'dart:typed_data';
import 'package:flutter/material.dart';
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

  @override
  void dispose() {
    if (_streaming) {
      _streaming = false;
      widget.pi.stopCamera();
    }
    super.dispose();
  }

  Future<void> _startLoop() async {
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
    setState(() {
      _streaming = false;
      _fps = 0;
    });
    await widget.pi.stopCamera();
  }

  Future<void> _snapAndOpen() async {
    setState(() => _snapping = true);
    final name = 'masterpi_snap_${DateTime.now().millisecondsSinceEpoch}.jpg';
    final err = await widget.pi.downloadAndOpen('/api/camera/snapshot', name);
    if (!mounted) return;
    setState(() => _snapping = false);
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(err ?? 'Saved & opened $name')),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF03060C),
      appBar: AppBar(
        backgroundColor: const Color(0xFF060A13),
        title: const Text('IMX500 Live Camera'),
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
                            'Pinch to zoom once live. Auto-sleeps on exit to keep Pi 4 thermals cool.',
                            textAlign: TextAlign.center,
                            style: TextStyle(color: MpColors.muted, fontSize: 13),
                          ),
                        ],
                      ),
                    ),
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
                  onPressed: _snapping ? null : _snapAndOpen,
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

