import 'package:flutter/material.dart';
import 'services/pi_service.dart';
import 'theme.dart';
import 'screens/home_screen.dart';
import 'screens/music_screen.dart';
import 'screens/qlinker_screen.dart';
import 'screens/mread_screen.dart';
import 'screens/pi_library_screen.dart';
import 'screens/camera_screen.dart';
import 'screens/system_screen.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const MasterPiApp());
}

class MasterPiApp extends StatefulWidget {
  const MasterPiApp({super.key});

  @override
  State<MasterPiApp> createState() => _MasterPiAppState();
}

class _MasterPiAppState extends State<MasterPiApp> with WidgetsBindingObserver {
  final PiService _pi = PiService();

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _pi.init();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      if (_pi.connected) {
        _pi.refreshStatus();
      } else {
        _pi.discoverPi(forceScan: false);
      }
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _pi.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Master Pi',
      debugShowCheckedModeBanner: false,
      theme: buildMasterPiTheme(),
      home: MasterPiShell(pi: _pi),
    );
  }
}

class MasterPiShell extends StatefulWidget {
  final PiService pi;
  const MasterPiShell({super.key, required this.pi});

  @override
  State<MasterPiShell> createState() => _MasterPiShellState();
}

class _MasterPiShellState extends State<MasterPiShell> {
  int _tab = 0;
  String? _musicQuery;
  String? _qlinkerQuery;
  String? _mreadQuery;

  void _switchTab(int idx, {String? initialQuery}) {
    setState(() {
      _tab = idx;
      if (initialQuery != null && initialQuery.isNotEmpty) {
        if (idx == 1) _musicQuery = initialQuery;
        if (idx == 2) _qlinkerQuery = initialQuery;
        if (idx == 3) _mreadQuery = initialQuery;
      }
    });
  }

  void _openMoreSheet() {
    showModalBottomSheet(
      context: context,
      backgroundColor: MpColors.surface,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(20))),
      builder: (ctx) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 12),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              ListTile(
                leading: const Icon(Icons.library_books_rounded, color: MpColors.emerald),
                title: const Text('Pi Library (Offline Vault)', style: TextStyle(fontWeight: FontWeight.w700)),
                subtitle: Text('${widget.pi.piLib['count'] ?? 0} saved docs on Pi SD'),
                onTap: () {
                  Navigator.pop(ctx);
                  Navigator.push(context, MaterialPageRoute(builder: (_) => PiLibraryScreen(pi: widget.pi)));
                },
              ),
              ListTile(
                leading: const Icon(Icons.videocam_rounded, color: MpColors.amber),
                title: const Text('IMX500 Live Camera', style: TextStyle(fontWeight: FontWeight.w700)),
                subtitle: const Text('Smooth live preview & instant snapshots'),
                onTap: () {
                  Navigator.pop(ctx);
                  Navigator.push(context, MaterialPageRoute(builder: (_) => CameraScreen(pi: widget.pi)));
                },
              ),
              ListTile(
                leading: const Icon(Icons.qr_code_2_rounded, color: MpColors.indigo),
                title: const Text('Pi & QR System Control', style: TextStyle(fontWeight: FontWeight.w700)),
                subtitle: const Text('Discovery, Gateway Pairing, BT3401 & Power'),
                onTap: () {
                  Navigator.pop(ctx);
                  Navigator.push(context, MaterialPageRoute(builder: (_) => SystemScreen(pi: widget.pi)));
                },
              ),
            ],
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: widget.pi,
      builder: (ctx, _) {
        final mus = widget.pi.music;
        final tr = mus['current_track'] as Map?;
        final showMiniBar = _tab != 1 && tr != null && mus['play_state'] != 'stopped';

        return Scaffold(
          body: SafeArea(
            child: Column(
              children: [
                Expanded(
                  child: IndexedStack(
                    index: _tab,
                    children: [
                      HomeScreen(pi: widget.pi, onSwitchTab: _switchTab),
                      MusicScreen(pi: widget.pi, initialQuery: _musicQuery),
                      QLinkerScreen(pi: widget.pi, initialQuery: _qlinkerQuery),
                      MReadScreen(pi: widget.pi, initialQuery: _mreadQuery),
                    ],
                  ),
                ),
                if (showMiniBar) _miniNowPlayingBar(tr),
              ],
            ),
          ),
          bottomNavigationBar: NavigationBar(
            selectedIndex: _tab,
            onDestinationSelected: (idx) {
              if (idx == 4) {
                _openMoreSheet();
              } else {
                setState(() => _tab = idx);
              }
            },
            destinations: const [
              NavigationDestination(icon: Icon(Icons.home_outlined), selectedIcon: Icon(Icons.home_rounded), label: 'Home'),
              NavigationDestination(icon: Icon(Icons.music_note_outlined), selectedIcon: Icon(Icons.music_note_rounded), label: 'Music'),
              NavigationDestination(icon: Icon(Icons.forum_outlined), selectedIcon: Icon(Icons.forum_rounded), label: 'QLinker'),
              NavigationDestination(icon: Icon(Icons.psychology_outlined), selectedIcon: Icon(Icons.psychology_rounded), label: 'mRead'),
              NavigationDestination(icon: Icon(Icons.apps_rounded), label: 'More'),
            ],
          ),
        );
      },
    );
  }

  Widget _miniNowPlayingBar(Map tr) {
    final tid = tr['id']?.toString() ?? '';
    final dur = widget.pi.liveDurationSec;
    final pos = widget.pi.liveElapsedSec;
    final ratio = dur > 0 ? (pos / dur).clamp(0.0, 1.0) : 0.0;

    return GestureDetector(
      onTap: () => setState(() => _tab = 1),
      child: Container(
        decoration: const BoxDecoration(
          color: Color(0xFF0E1526),
          border: Border(top: BorderSide(color: MpColors.border)),
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            LinearProgressIndicator(
              value: ratio,
              minHeight: 2.5,
              backgroundColor: Colors.white.withValues(alpha: 0.08),
              valueColor: const AlwaysStoppedAnimation(MpColors.purple),
            ),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
              child: Row(
                children: [
                  ClipRRect(
                    borderRadius: BorderRadius.circular(7),
                    child: Image.network(
                      widget.pi.artUrl(tid),
                      width: 38,
                      height: 38,
                      fit: BoxFit.cover,
                      errorBuilder: (_, _, _) => Container(width: 38, height: 38, color: MpColors.card, child: const Icon(Icons.music_note_rounded, size: 18)),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          (tr['title'] ?? tr['filename'] ?? 'Track').toString(),
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w700),
                        ),
                        Text(
                          (tr['artist'] ?? 'Local Music').toString(),
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontSize: 11, color: MpColors.sky),
                        ),
                      ],
                    ),
                  ),
                  IconButton(
                    visualDensity: VisualDensity.compact,
                    onPressed: () => widget.pi.musicCmd('toggle'),
                    icon: Icon(widget.pi.isPlaying ? Icons.pause_rounded : Icons.play_arrow_rounded),
                  ),
                  IconButton(
                    visualDensity: VisualDensity.compact,
                    onPressed: () => widget.pi.musicCmd('next'),
                    icon: const Icon(Icons.skip_next_rounded),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
