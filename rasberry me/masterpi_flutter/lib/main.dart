import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'services/pi_service.dart';
import 'theme.dart';
import 'screens/home_screen.dart';
import 'screens/write_screen.dart';
import 'screens/music_screen.dart';
import 'screens/qlinker_screen.dart';
import 'screens/mread_screen.dart';
import 'screens/voice_screen.dart';
import 'screens/pi_library_screen.dart';
import 'screens/camera_screen.dart';
import 'screens/system_screen.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const WakinaApp());
}

class WakinaApp extends StatefulWidget {
  const WakinaApp({super.key});

  @override
  State<WakinaApp> createState() => _WakinaAppState();
}

class _WakinaAppState extends State<WakinaApp> with WidgetsBindingObserver {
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
      title: 'Wakina',
      debugShowCheckedModeBanner: false,
      theme: buildMasterPiTheme(),
      home: WakinaShell(pi: _pi),
    );
  }
}

class WakinaShell extends StatefulWidget {
  final PiService pi;
  const WakinaShell({super.key, required this.pi});

  @override
  State<WakinaShell> createState() => _WakinaShellState();
}

class _WakinaShellState extends State<WakinaShell> {
  // Tabs: 0=Home, 1=Wakina Write, 2=Music, 3=QLinker (More opens sheet with mRead/Voice/Library/Camera/System)
  int _tab = 0;
  int _queryNonce = 0;
  String? _writeTitle;
  String? _musicQuery;
  String? _qlinkerQuery;

  void _switchTab(int idx, {String? initialQuery}) {
    if (idx == 99) {
      Navigator.push(
        context,
        MaterialPageRoute(builder: (_) => VoiceScreen(pi: widget.pi, initialQuery: initialQuery)),
      );
      return;
    }
    if (idx == 98) {
      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => Scaffold(
            appBar: AppBar(title: const Text("Cannai's mRead")),
            body: MReadScreen(pi: widget.pi, initialQuery: initialQuery, queryNonce: ++_queryNonce),
          ),
        ),
      );
      return;
    }
    setState(() {
      _tab = idx;
      if (initialQuery != null && initialQuery.isNotEmpty) {
        _queryNonce++;
        if (idx == 1) _writeTitle = initialQuery;
        if (idx == 2) _musicQuery = initialQuery;
        if (idx == 3) _qlinkerQuery = initialQuery;
      }
    });
  }

  void _showQuickSinkPicker() {
    final sinks = ((widget.pi.audio['sinks'] as List?) ?? [])
        .map((e) => Map<String, dynamic>.from(e as Map))
        .toList();
    if (sinks.isEmpty) return;
    HapticFeedback.selectionClick();
    showModalBottomSheet(
      context: context,
      backgroundColor: MpColors.surface,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(20))),
      builder: (ctx) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(18, 16, 18, 18),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('Wakina Speaker Output', style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800)),
              const SizedBox(height: 10),
              ...sinks.map((s) {
                final isDef = s['default'] == true;
                return ListTile(
                  leading: Icon(
                    isDef ? Icons.volume_up_rounded : Icons.speaker_outlined,
                    color: isDef ? MpColors.emerald : MpColors.muted,
                  ),
                  title: Text((s['label'] ?? s['name'] ?? 'Sink').toString(), style: const TextStyle(fontWeight: FontWeight.w700)),
                  trailing: isDef ? const Icon(Icons.check_circle_rounded, color: MpColors.emerald) : null,
                  onTap: () {
                    Navigator.pop(ctx);
                    HapticFeedback.lightImpact();
                    widget.pi.setSink((s['id'] as num).toInt());
                  },
                );
              }),
            ],
          ),
        ),
      ),
    );
  }

  void _openMoreSheet() {
    HapticFeedback.selectionClick();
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
                leading: const Icon(Icons.psychology_rounded, color: MpColors.purple),
                title: const Text("Cannai's mRead", style: TextStyle(fontWeight: FontWeight.w700)),
                subtitle: const Text('Grounded study AI, visual cards & 5Q quizzes'),
                onTap: () {
                  Navigator.pop(ctx);
                  _switchTab(98);
                },
              ),
              ListTile(
                leading: const Icon(Icons.mic_rounded, color: MpColors.rose),
                title: const Text('Wakina Voice', style: TextStyle(fontWeight: FontWeight.w700)),
                subtitle: const Text('Talk on phone mic → live web search → Wakina speaker'),
                onTap: () {
                  Navigator.pop(ctx);
                  Navigator.push(context, MaterialPageRoute(builder: (_) => VoiceScreen(pi: widget.pi)));
                },
              ),
              ListTile(
                leading: const Icon(Icons.library_books_rounded, color: MpColors.emerald),
                title: const Text('Wakina Library (Offline Vault)', style: TextStyle(fontWeight: FontWeight.w700)),
                subtitle: Text('${widget.pi.piLib['count'] ?? 0} saved docs • Upload files from phone'),
                onTap: () {
                  Navigator.pop(ctx);
                  Navigator.push(context, MaterialPageRoute(builder: (_) => PiLibraryScreen(pi: widget.pi)));
                },
              ),
              ListTile(
                leading: const Icon(Icons.videocam_rounded, color: MpColors.amber),
                title: const Text('IMX500 Live Camera & Gallery', style: TextStyle(fontWeight: FontWeight.w700)),
                subtitle: const Text('Live preview, snapshot gallery & Share'),
                onTap: () {
                  Navigator.pop(ctx);
                  Navigator.push(context, MaterialPageRoute(builder: (_) => CameraScreen(pi: widget.pi)));
                },
              ),
              ListTile(
                leading: const Icon(Icons.qr_code_2_rounded, color: MpColors.indigo),
                title: const Text('Wakina & QR System Control', style: TextStyle(fontWeight: FontWeight.w700)),
                subtitle: const Text('Discovery, Gateway Pairing, Voice Key, BT3401 & Power'),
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
        final showMiniBar = _tab != 2 && tr != null && mus['play_state'] != 'stopped';

        return Scaffold(
          body: SafeArea(
            child: Column(
              children: [
                Expanded(
                  child: IndexedStack(
                    index: _tab,
                    children: [
                      HomeScreen(pi: widget.pi, onSwitchTab: _switchTab),
                      WriteScreen(pi: widget.pi, initialTitle: _writeTitle, queryNonce: _queryNonce),
                      MusicScreen(pi: widget.pi, initialQuery: _musicQuery, queryNonce: _queryNonce),
                      QLinkerScreen(pi: widget.pi, initialQuery: _qlinkerQuery, queryNonce: _queryNonce),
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
              HapticFeedback.selectionClick();
              if (idx == 4) {
                _openMoreSheet();
              } else {
                setState(() => _tab = idx);
              }
            },
            destinations: const [
              NavigationDestination(icon: Icon(Icons.home_outlined), selectedIcon: Icon(Icons.home_rounded), label: 'Home'),
              NavigationDestination(icon: Icon(Icons.edit_note_outlined), selectedIcon: Icon(Icons.edit_note_rounded), label: 'Write'),
              NavigationDestination(icon: Icon(Icons.music_note_outlined), selectedIcon: Icon(Icons.music_note_rounded), label: 'Music'),
              NavigationDestination(icon: Icon(Icons.forum_outlined), selectedIcon: Icon(Icons.forum_rounded), label: 'QLinker'),
              NavigationDestination(icon: Icon(Icons.apps_rounded), label: 'More'),
            ],
          ),
        );
      },
    );
  }

  Widget _miniNowPlayingBar(Map tr) {
    final tid = tr['id']?.toString() ?? '';
    final activeLbl = (widget.pi.audio['active_label'] ?? 'BT3401').toString();

    return GestureDetector(
      onTap: () => setState(() => _tab = 2),
      onHorizontalDragEnd: (details) {
        final vx = details.primaryVelocity ?? 0;
        if (vx < -240) {
          HapticFeedback.lightImpact();
          widget.pi.musicCmd('next');
        } else if (vx > 240) {
          HapticFeedback.lightImpact();
          widget.pi.musicCmd('prev');
        }
      },
      onVerticalDragEnd: (details) {
        if ((details.primaryVelocity ?? 0) > 280) {
          HapticFeedback.mediumImpact();
          widget.pi.musicCmd('stop');
        }
      },
      child: Container(
        decoration: const BoxDecoration(
          color: Color(0xFF0E1526),
          border: Border(top: BorderSide(color: MpColors.border)),
        ),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            ValueListenableBuilder<double>(
              valueListenable: widget.pi.progressTick,
              builder: (_, pos, _) {
                final dur = widget.pi.liveDurationSec;
                final ratio = dur > 0 ? (pos / dur).clamp(0.0, 1.0) : 0.0;
                return LinearProgressIndicator(
                  value: ratio,
                  minHeight: 2.5,
                  backgroundColor: Colors.white.withValues(alpha: 0.08),
                  valueColor: const AlwaysStoppedAnimation(MpColors.purple),
                );
              },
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
                        Row(
                          children: [
                            Flexible(
                              child: Text(
                                (tr['artist'] ?? 'Local Music').toString(),
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: const TextStyle(fontSize: 11, color: MpColors.sky),
                              ),
                            ),
                            const SizedBox(width: 6),
                            GestureDetector(
                              onTap: _showQuickSinkPicker,
                              child: Container(
                                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 1),
                                decoration: BoxDecoration(
                                  color: MpColors.emerald.withValues(alpha: 0.16),
                                  borderRadius: BorderRadius.circular(99),
                                ),
                                child: Text(
                                  activeLbl,
                                  style: const TextStyle(fontSize: 9.5, fontWeight: FontWeight.w800, color: MpColors.emerald),
                                ),
                              ),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                  IconButton(
                    visualDensity: VisualDensity.compact,
                    onPressed: () { HapticFeedback.lightImpact(); widget.pi.musicCmd('toggle'); },
                    icon: Icon(widget.pi.isPlaying ? Icons.pause_rounded : Icons.play_arrow_rounded),
                  ),
                  IconButton(
                    visualDensity: VisualDensity.compact,
                    onPressed: () { HapticFeedback.lightImpact(); widget.pi.musicCmd('next'); },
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
