import 'dart:async';
import 'dart:ui';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../services/pi_service.dart';
import '../theme.dart';
import '../widgets/wakina_logo.dart';

class MusicScreen extends StatefulWidget {
  final PiService pi;
  final String? initialQuery;
  final int queryNonce;

  const MusicScreen({
    super.key,
    required this.pi,
    this.initialQuery,
    this.queryNonce = 0,
  });

  @override
  State<MusicScreen> createState() => _MusicScreenState();
}

class _MusicScreenState extends State<MusicScreen> with SingleTickerProviderStateMixin {
  late TabController _tabs;
  final _searchCtrl = TextEditingController();
  Timer? _debounce;
  String _filter = 'all';
  String _category = '';
  int _page = 0;
  static const int _pageSize = 50;
  int _total = 0;
  Map<String, dynamic> _counts = {};
  List<Map<String, dynamic>> _categories = [];
  List<Map<String, dynamic>> _tracks = [];
  bool _loadingTracks = false;
  bool _tracksLoadedOnce = false;
  int _searchSeq = 0;
  double? _dragScrub;
  double? _dragVol;

  @override
  void initState() {
    super.initState();
    _tabs = TabController(length: 3, vsync: this);
    if (widget.initialQuery != null && widget.initialQuery!.isNotEmpty) {
      _searchCtrl.text = widget.initialQuery!;
      _tabs.index = 1;
    }
    widget.pi.addListener(_onPiUpdate);
    if (widget.pi.connected) _loadTracks();
  }

  void _onPiUpdate() {
    // Only auto-trigger initial load once (never loops when search/filter legitimately returns 0 tracks!)
    if (widget.pi.connected && !_tracksLoadedOnce && !_loadingTracks) {
      _loadTracks();
    }
  }

  @override
  void didUpdateWidget(covariant MusicScreen oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.initialQuery != null &&
        widget.initialQuery!.isNotEmpty &&
        (widget.initialQuery != oldWidget.initialQuery || widget.queryNonce != oldWidget.queryNonce)) {
      _searchCtrl.text = widget.initialQuery!;
      _page = 0;
      _tabs.animateTo(1);
      _loadTracks();
    }
  }

  @override
  void dispose() {
    widget.pi.removeListener(_onPiUpdate);
    _debounce?.cancel();
    _tabs.dispose();
    _searchCtrl.dispose();
    super.dispose();
  }

  Future<void> _loadTracks() async {
    if (!mounted) return;
    final seq = ++_searchSeq;
    setState(() => _loadingTracks = true);
    final res = await widget.pi.queryTracks(
      q: _searchCtrl.text.trim(),
      filter: _filter,
      category: _category,
      limit: _pageSize,
      offset: _page * _pageSize,
    );
    if (!mounted || seq != _searchSeq) return;
    setState(() {
      _loadingTracks = false;
      _tracksLoadedOnce = true;
      if (res['ok'] == true) {
        _total = (res['total'] as num?)?.toInt() ?? 0;
        _counts = Map<String, dynamic>.from((res['counts'] as Map?) ?? {});
        _categories = ((res['categories'] as List?) ?? [])
            .map((e) => Map<String, dynamic>.from(e as Map))
            .toList();
        _tracks = ((res['tracks'] as List?) ?? [])
            .map((e) => Map<String, dynamic>.from(e as Map))
            .toList();
      }
    });
  }

  void _snack(String msg) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(msg), duration: const Duration(milliseconds: 1700)),
    );
  }

  Future<void> _togglePin(String id, int localStatus) async {
    if (id.isEmpty) return;
    if (localStatus == 2) {
      final r = await widget.pi.unpinTrack(id);
      if (r['ok'] == true) {
        _snack('Unpinned (moved to rolling 500 cache)');
        _loadTracks();
      }
    } else {
      final r = await widget.pi.pinTrack(id);
      if (r['ok'] == true) {
        _snack('Pinning permanently on Pi SD...');
        Future.delayed(const Duration(milliseconds: 1500), () {
          if (mounted) _loadTracks();
        });
      } else {
        _snack((r['error'] ?? 'Could not pin track').toString());
      }
    }
  }

  void _showWishlistDialog() {
    final ctrl = TextEditingController();
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: MpColors.surface,
        title: const Text('Add to MSpot Wishlist'),
        content: TextField(
          controller: ctrl,
          autofocus: true,
          decoration: const InputDecoration(hintText: 'Song title or artist...'),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
          FilledButton(
            onPressed: () async {
              final q = ctrl.text.trim();
              Navigator.pop(ctx);
              if (q.isEmpty) return;
              final r = await widget.pi.addWishlist(q);
              _snack(r['ok'] == true ? 'Saved to MSpot Wishlist!' : (r['error'] ?? 'Gateway offline').toString());
            },
            child: const Text('Add'),
          ),
        ],
      ),
    ).whenComplete(ctrl.dispose);
  }

  void _showCacheSheet(Map<String, dynamic> cache) {
    final smart = (cache['smart_count'] as num?)?.toInt() ?? 0;
    final maxS = (cache['max_smart'] as num?)?.toInt() ?? 500;
    final pinned = (cache['pinned_count'] as num?)?.toInt() ?? 0;
    final mb = cache['total_mb'] ?? 0;
    final freeGb = cache['sd_free_gb'] ?? '--';
    showModalBottomSheet(
      context: context,
      backgroundColor: MpColors.surface,
      shape: const RoundedRectangleBorder(borderRadius: BorderRadius.vertical(top: Radius.circular(20))),
      builder: (ctx) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 18, 20, 24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Row(
                children: [
                  Icon(Icons.bolt_rounded, color: MpColors.emerald),
                  SizedBox(width: 8),
                  Text('Pi 500-Song Rolling Cache', style: TextStyle(fontSize: 17, fontWeight: FontWeight.w800)),
                ],
              ),
              const SizedBox(height: 8),
              const Text(
                'Auto-caches each song on play (never pre-fills). Oldest tracks roll out automatically past 500 while pinned songs stay permanently.',
                style: TextStyle(fontSize: 12.5, color: MpColors.muted, height: 1.45),
              ),
              const SizedBox(height: 14),
              LinearProgressIndicator(
                value: (smart / (maxS > 0 ? maxS : 500)).clamp(0.0, 1.0),
                minHeight: 7,
                borderRadius: BorderRadius.circular(99),
                backgroundColor: Colors.white.withValues(alpha: 0.08),
                color: MpColors.emerald,
              ),
              const SizedBox(height: 10),
              Text(
                '$smart / $maxS rolling • $pinned pinned • $mb MB used • $freeGb GB SD free',
                style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w700, color: MpColors.sky),
              ),
              const SizedBox(height: 16),
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton.icon(
                      style: OutlinedButton.styleFrom(
                        foregroundColor: MpColors.rose,
                        side: BorderSide(color: MpColors.rose.withValues(alpha: 0.45)),
                      ),
                      onPressed: () async {
                        Navigator.pop(ctx);
                        final r = await widget.pi.clearSmartCache();
                        if (r['ok'] == true) {
                          _snack('Cleared ${r['removed'] ?? 0} rolling cached tracks');
                          _loadTracks();
                        }
                      },
                      icon: const Icon(Icons.cleaning_services_rounded, size: 18),
                      label: const Text('Clear Rolling Cache'),
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final pi = widget.pi;
    final aud = pi.audio;
    final mus = pi.music;
    final cache = Map<String, dynamic>.from((mus['cache'] as Map?) ?? {});
    final activeLbl = (aud['active_label'] ?? 'BT3401').toString();
    final activeCat = (mus['active_category'] ?? '').toString();
    final catRem = (mus['category_remaining'] as num?)?.toInt() ?? 0;

    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 8, 0),
          child: Row(
            children: [
              const Text('Okum Music', style: TextStyle(fontSize: 19, fontWeight: FontWeight.w800)),
              const SizedBox(width: 8),
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                decoration: BoxDecoration(
                  color: MpColors.emerald.withValues(alpha: 0.16),
                  borderRadius: BorderRadius.circular(99),
                ),
                child: Text('via $activeLbl', style: const TextStyle(fontSize: 11, color: MpColors.emerald, fontWeight: FontWeight.w700)),
              ),
              const Spacer(),
              IconButton(
                tooltip: 'Pi 500-Song Cache',
                onPressed: () => _showCacheSheet(cache),
                icon: Badge(
                  isLabelVisible: (cache['offline_count'] ?? 0) > 0,
                  label: Text('${cache['offline_count'] ?? 0}', style: const TextStyle(fontSize: 9)),
                  child: const Icon(Icons.offline_bolt_rounded, size: 20, color: MpColors.emerald),
                ),
              ),
              IconButton(
                tooltip: 'Add Wishlist',
                onPressed: _showWishlistDialog,
                icon: const Icon(Icons.playlist_add_rounded, size: 21, color: MpColors.sky),
              ),
              IconButton(
                tooltip: 'Refresh Catalog',
                onPressed: () async {
                  _snack('Syncing mSpot library...');
                  await pi.postJson('/api/music/refresh');
                  _loadTracks();
                },
                icon: const Icon(Icons.refresh_rounded, size: 20),
              ),
            ],
          ),
        ),
        if (activeCat.isNotEmpty)
          Container(
            margin: const EdgeInsets.fromLTRB(16, 4, 16, 2),
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
            decoration: BoxDecoration(
              color: MpColors.purple.withValues(alpha: 0.18),
              borderRadius: BorderRadius.circular(99),
              border: Border.all(color: MpColors.purple.withValues(alpha: 0.45)),
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  'Category Lock: ${activeCat.toUpperCase()} • $catRem left',
                  style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: Colors.white),
                ),
                const SizedBox(width: 6),
                GestureDetector(
                  onTap: () => pi.clearCategoryScope(),
                  child: const Icon(Icons.close_rounded, size: 15, color: MpColors.muted),
                ),
              ],
            ),
          ),
        TabBar(
          controller: _tabs,
          indicatorColor: MpColors.purple,
          labelColor: Colors.white,
          unselectedLabelColor: MpColors.muted,
          dividerColor: MpColors.border,
          tabs: const [
            Tab(text: 'Now Playing'),
            Tab(text: 'Library'),
            Tab(text: 'Up Next & Recent'),
          ],
        ),
        Expanded(
          child: TabBarView(
            controller: _tabs,
            children: [
              _buildNowPlaying(pi),
              _buildLibrary(pi),
              _buildQueueAndRecent(pi),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildNowPlaying(PiService pi) {
    final mus = pi.music;
    final aud = pi.audio;
    final tr = mus['current_track'] as Map?;
    final stopped = mus['play_state'] == 'stopped';
    final tid = stopped ? '' : (tr?['id']?.toString() ?? '');
    final title = stopped ? 'Nothing Playing' : ((tr?['title'] ?? tr?['filename'] ?? 'Nothing Playing').toString());
    final artist = stopped ? 'Pick a song from Library' : ((tr?['artist'] ?? 'Pick a song from Library').toString());
    final sourceLbl = stopped
        ? 'OKUM • MPV IPC'
        : '${(tr?['source'] ?? tr?['category'] ?? 'OKUM').toString().toUpperCase()} • ${(tr?['ext'] ?? 'MP3').toString().toUpperCase()}';
    final isFav = !stopped && (tr?['is_favorite'] == 1 || tr?['is_favorite'] == true);
    final plays = !stopped ? ((tr?['play_count'] as num?)?.toInt() ?? 0) : 0;
    final locStatus = !stopped ? ((tr?['local_status'] as num?)?.toInt() ?? 0) : 0;
    final vol = _dragVol ?? ((aud['volume'] as num?)?.toDouble() ?? 80.0);
    final sinks = ((aud['sinks'] as List?) ?? []).map((e) => Map<String, dynamic>.from(e as Map)).toList();
    final shuffle = mus['shuffle'] == true;
    final smartFlow = mus['smart_flow'] == true;
    final loop = (mus['loop_mode'] ?? 'all').toString();

    Widget glassPill(Widget child, {VoidCallback? onTap, Color? borderColor, Color? bgColor}) {
      return InkWell(
        borderRadius: BorderRadius.circular(99),
        onTap: onTap,
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
          decoration: BoxDecoration(
            color: bgColor ?? Colors.black.withValues(alpha: 0.48),
            borderRadius: BorderRadius.circular(99),
            border: Border.all(color: borderColor ?? Colors.white.withValues(alpha: 0.16)),
          ),
          child: child,
        ),
      );
    }

    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 12, 16, 26),
      children: [
        // MSpot-Grade Full-Bleed Blurred-Backdrop Cinematic Hero Card (Swipe Left/Right to Skip!)
        GestureDetector(
          onHorizontalDragEnd: (details) {
            final vx = details.primaryVelocity ?? 0;
            if (vx < -280) {
              HapticFeedback.lightImpact();
              pi.musicCmd('next');
            } else if (vx > 280) {
              HapticFeedback.lightImpact();
              pi.musicCmd('prev');
            }
          },
          child: Container(
            height: 295,
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(24),
              color: const Color(0xFF0B0E18),
              border: Border.all(color: Colors.white.withValues(alpha: 0.1)),
              boxShadow: [
                BoxShadow(
                  color: Colors.black.withValues(alpha: 0.55),
                  blurRadius: 30,
                  offset: const Offset(0, 14),
                ),
              ],
            ),
            clipBehavior: Clip.antiAlias,
            child: Stack(
              fit: StackFit.expand,
              children: [
                if (tid.isNotEmpty)
                  ImageFiltered(
                    imageFilter: ImageFilter.blur(sigmaX: 11, sigmaY: 11),
                    child: Transform.scale(
                      scale: 1.15,
                      child: Image.network(
                        pi.artUrl(tid),
                        fit: BoxFit.cover,
                        gaplessPlayback: true,
                        errorBuilder: (_, _, _) => Container(color: const Color(0xFF0F172A)),
                      ),
                    ),
                  )
                else
                  Container(
                    decoration: const BoxDecoration(
                      gradient: LinearGradient(
                        begin: Alignment.topLeft,
                        end: Alignment.bottomRight,
                        colors: [Color(0xFF151C36), Color(0xFF090D16)],
                      ),
                    ),
                    child: const Center(child: WakinaLogo(size: 74, showFrame: false)),
                  ),
                // Editorial Dark Gradient Scrim
                Container(
                  decoration: BoxDecoration(
                    gradient: LinearGradient(
                      begin: Alignment.topCenter,
                      end: Alignment.bottomCenter,
                      stops: const [0.0, 0.42, 1.0],
                      colors: [
                        Colors.black.withValues(alpha: 0.45),
                        Colors.black.withValues(alpha: 0.25),
                        const Color(0xFF07090F).withValues(alpha: 0.94),
                      ],
                    ),
                  ),
                ),
                // Top Glass Toolbar + Bottom-Left Editorial Track Info
                Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Row(
                        children: [
                          glassPill(
                            Text(
                              sourceLbl,
                              style: const TextStyle(fontSize: 10, fontFamily: 'monospace', fontWeight: FontWeight.w700, color: Colors.white),
                            ),
                          ),
                          const Spacer(),
                          if (tid.isNotEmpty) ...[
                            glassPill(
                              Text(
                                locStatus == 2 ? '📌 Pinned' : '📌 Pin',
                                style: TextStyle(
                                  fontSize: 11,
                                  fontWeight: FontWeight.w700,
                                  color: locStatus == 2 ? const Color(0xFFD1FAE5) : Colors.white,
                                ),
                              ),
                              bgColor: locStatus == 2 ? MpColors.emerald.withValues(alpha: 0.3) : null,
                              borderColor: locStatus == 2 ? MpColors.emerald.withValues(alpha: 0.6) : null,
                              onTap: () {
                                HapticFeedback.lightImpact();
                                _togglePin(tid, locStatus);
                              },
                            ),
                            const SizedBox(width: 6),
                            glassPill(
                              const Text('+ Queue', style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: Colors.white)),
                              onTap: () async {
                                HapticFeedback.selectionClick();
                                final r = await pi.addUpNext(tid);
                                if (r['ok'] == true) _snack('Queued Up Next (#${r['up_next_count']})');
                              },
                            ),
                            const SizedBox(width: 6),
                            glassPill(
                              Icon(
                                isFav ? Icons.favorite_rounded : Icons.favorite_border_rounded,
                                size: 15,
                                color: isFav ? const Color(0xFFFFE4E6) : Colors.white,
                              ),
                              bgColor: isFav ? MpColors.rose.withValues(alpha: 0.32) : null,
                              borderColor: isFav ? MpColors.rose.withValues(alpha: 0.6) : null,
                              onTap: () {
                                HapticFeedback.lightImpact();
                                pi.toggleFavorite();
                              },
                            ),
                          ],
                        ],
                      ),
                      Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            title,
                            maxLines: 2,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(
                              fontSize: 23,
                              fontWeight: FontWeight.w900,
                              letterSpacing: -0.5,
                              height: 1.12,
                              color: Colors.white,
                              shadows: [Shadow(color: Colors.black87, blurRadius: 16)],
                            ),
                          ),
                          const SizedBox(height: 5),
                          Text(
                            artist,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: TextStyle(
                              fontSize: 14.5,
                              color: Colors.white.withValues(alpha: 0.85),
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                          const SizedBox(height: 10),
                          Wrap(
                            spacing: 7,
                            runSpacing: 6,
                            children: [
                              if (plays > 0)
                                glassPill(
                                  Text('🔥 $plays plays', style: const TextStyle(fontSize: 10.5, fontWeight: FontWeight.w700, color: Color(0xFFFDE68A))),
                                ),
                              if (locStatus > 0)
                                glassPill(
                                  Text(
                                    locStatus == 2 ? '📌 Pinned on Wakina' : '⚡ Wakina 500 Cache',
                                    style: const TextStyle(fontSize: 10.5, fontWeight: FontWeight.w700, color: Color(0xFF6EE7B7)),
                                  ),
                                  borderColor: MpColors.emerald.withValues(alpha: 0.5),
                                ),
                              if (tid.isNotEmpty)
                                glassPill(
                                  const Text('⇄ Swipe art to skip', style: TextStyle(fontSize: 10, color: Colors.white70)),
                                ),
                            ],
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 14),

        // Scoped 350ms Progress Scrubber (rebuilds ONLY this slider!)
        ValueListenableBuilder<double>(
          valueListenable: pi.progressTick,
          builder: (_, livePos, _) {
            final dur = pi.liveDurationSec;
            final pos = (_dragScrub ?? livePos).clamp(0.0, dur > 0 ? dur : 1.0);
            return Column(
              children: [
                SliderTheme(
                  data: SliderTheme.of(context).copyWith(
                    activeTrackColor: Colors.white,
                    inactiveTrackColor: Colors.white.withValues(alpha: 0.14),
                    thumbColor: Colors.white,
                    trackHeight: 3.5,
                    thumbShape: const RoundSliderThumbShape(enabledThumbRadius: 6.5),
                  ),
                  child: Slider(
                    value: pos,
                    min: 0,
                    max: dur > 0 ? dur : 1,
                    onChanged: (v) => setState(() => _dragScrub = v),
                    onChangeEnd: (v) async {
                      setState(() => _dragScrub = null);
                      await pi.seekMusic(v);
                    },
                  ),
                ),
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 10),
                  child: Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(fmtSec(pos), style: const TextStyle(fontFamily: 'monospace', fontSize: 11.5, color: MpColors.muted)),
                      if (pi.isBuffering)
                        const Text('Buffering...', style: TextStyle(fontSize: 11.5, color: MpColors.sky, fontWeight: FontWeight.w600)),
                      Text(fmtSec(dur), style: const TextStyle(fontFamily: 'monospace', fontSize: 11.5, color: MpColors.muted)),
                    ],
                  ),
                ),
              ],
            );
          },
        ),
        const SizedBox(height: 10),

        // Crisp Monochrome MSpot-Style Transport Controls with Solid White Play/Pause Circle
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceEvenly,
          children: [
            IconButton(
              tooltip: 'Cosmic Shuffle',
              onPressed: () { HapticFeedback.selectionClick(); pi.musicCmd('shuffle'); },
              icon: Icon(Icons.shuffle_rounded, color: shuffle ? MpColors.purple : MpColors.muted),
            ),
            IconButton(
              tooltip: 'Smart Flow',
              onPressed: () { HapticFeedback.selectionClick(); pi.musicCmd('smart_flow'); },
              icon: Icon(Icons.auto_awesome_rounded, color: smartFlow ? MpColors.pink : MpColors.muted),
            ),
            IconButton(
              onPressed: () { HapticFeedback.lightImpact(); pi.musicCmd('prev'); },
              iconSize: 30,
              icon: const Icon(Icons.skip_previous_rounded, color: Colors.white),
            ),
            InkWell(
              borderRadius: BorderRadius.circular(99),
              onTap: () { HapticFeedback.mediumImpact(); pi.musicCmd('toggle'); },
              child: Container(
                width: 58,
                height: 58,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: Colors.white,
                  boxShadow: [BoxShadow(color: Colors.white.withValues(alpha: 0.22), blurRadius: 18)],
                ),
                child: Icon(
                  pi.isPlaying ? Icons.pause_rounded : Icons.play_arrow_rounded,
                  size: 34,
                  color: const Color(0xFF090D16),
                ),
              ),
            ),
            IconButton(
              onPressed: () { HapticFeedback.lightImpact(); pi.musicCmd('next'); },
              iconSize: 30,
              icon: const Icon(Icons.skip_next_rounded, color: Colors.white),
            ),
            IconButton(
              tooltip: 'Loop: $loop',
              onPressed: () { HapticFeedback.selectionClick(); pi.musicCmd('loop'); },
              icon: Icon(
                loop == 'one' ? Icons.repeat_one_rounded : Icons.repeat_rounded,
                color: loop != 'off' ? MpColors.purple : MpColors.muted,
              ),
            ),
          ],
        ),
        const SizedBox(height: 14),

        // In-App Remote Volume Slider (strictly controls Wakina Pi speaker, never phone volume)
        Row(
          children: [
            const Icon(Icons.volume_up_rounded, size: 20, color: MpColors.muted),
            Expanded(
              child: Slider(
                value: vol.clamp(0, 100),
                min: 0,
                max: 100,
                activeColor: MpColors.sky,
                onChanged: (v) => setState(() => _dragVol = v),
                onChangeEnd: (v) async {
                  setState(() => _dragVol = null);
                  await pi.setVolume(v.round());
                },
              ),
            ),
            SizedBox(
              width: 38,
              child: Text('${vol.round()}%', style: const TextStyle(fontFamily: 'monospace', fontSize: 12)),
            ),
            IconButton(
              tooltip: 'Stop',
              onPressed: () { HapticFeedback.lightImpact(); pi.musicCmd('stop'); },
              icon: const Icon(Icons.stop_circle_outlined, color: MpColors.rose),
            ),
          ],
        ),

        if (sinks.isNotEmpty) ...[
          const SizedBox(height: 6),
          Wrap(
            alignment: WrapAlignment.center,
            spacing: 8,
            runSpacing: 8,
            children: sinks.map((s) {
              final isDef = s['default'] == true;
              return ChoiceChip(
                selected: isDef,
                selectedColor: MpColors.indigo.withValues(alpha: 0.32),
                label: Text((s['label'] ?? s['name'] ?? 'Sink').toString(), style: const TextStyle(fontSize: 12)),
                onSelected: (_) {
                  HapticFeedback.selectionClick();
                  pi.setSink((s['id'] as num).toInt());
                },
              );
            }).toList(),
          ),
        ],
      ],
    );
  }

  Widget _buildLibrary(PiService pi) {
    final curId = (pi.music['current_track'] as Map?)?['id']?.toString() ?? '';
    final totalPages = (_total / _pageSize).ceil().clamp(1, 9999);
    final visIds = _tracks.map((t) => t['id'].toString()).toList();
    final filterItems = <DropdownMenuItem<String>>[
      DropdownMenuItem(value: 'all', child: Text('All Music (${_counts['all'] ?? 0})', overflow: TextOverflow.ellipsis)),
      DropdownMenuItem(value: 'offline', child: Text('⚡ Offline (${_counts['offline'] ?? 0})', overflow: TextOverflow.ellipsis)),
      DropdownMenuItem(value: 'pinned', child: Text('📌 Pinned (${_counts['pinned'] ?? 0})', overflow: TextOverflow.ellipsis)),
      DropdownMenuItem(value: 'favorites', child: Text('♥ Favs (${_counts['favorites'] ?? 0})', overflow: TextOverflow.ellipsis)),
      DropdownMenuItem(value: 'most_played', child: Text('🔥 Top (${_counts['most_played'] ?? 0})', overflow: TextOverflow.ellipsis)),
      const DropdownMenuItem(value: 'recent', child: Text('🕒 Recent', overflow: TextOverflow.ellipsis)),
    ];
    final validCat = _categories.any((c) => (c['key'] ?? '').toString() == _category) ? _category : '';

    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(14, 8, 14, 6),
          child: TextField(
            controller: _searchCtrl,
            onChanged: (_) {
              _debounce?.cancel();
              _debounce = Timer(const Duration(milliseconds: 110), () {
                _page = 0;
                _loadTracks();
              });
            },
            decoration: InputDecoration(
              hintText: 'Instant search ${_counts['all'] ?? 5300}+ tracks, artists, genres...',
              prefixIcon: const Icon(Icons.search_rounded, size: 20),
              suffixIcon: _searchCtrl.text.isNotEmpty
                  ? IconButton(
                      onPressed: () {
                        _searchCtrl.clear();
                        _page = 0;
                        _loadTracks();
                      },
                      icon: const Icon(Icons.close_rounded, size: 18),
                    )
                  : null,
            ),
          ),
        ),
        // MSpot-Style Slim 2-Dropdown Row (Shows 8-10 Tracks Per Screen!)
        Padding(
          padding: const EdgeInsets.fromLTRB(14, 0, 14, 6),
          child: Row(
            children: [
              Expanded(
                child: Container(
                  height: 36,
                  padding: const EdgeInsets.symmetric(horizontal: 10),
                  decoration: BoxDecoration(
                    color: _filter != 'all' ? MpColors.purple.withValues(alpha: 0.16) : MpColors.surface,
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(color: _filter != 'all' ? MpColors.purple.withValues(alpha: 0.5) : MpColors.border),
                  ),
                  child: DropdownButtonHideUnderline(
                    child: DropdownButton<String>(
                      isExpanded: true,
                      dropdownColor: MpColors.surface,
                      style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: Colors.white),
                      value: _filter,
                      items: filterItems,
                      onChanged: (v) {
                        if (v == null) return;
                        setState(() {
                          _filter = v;
                          _page = 0;
                        });
                        _loadTracks();
                      },
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Container(
                  height: 36,
                  padding: const EdgeInsets.symmetric(horizontal: 10),
                  decoration: BoxDecoration(
                    color: validCat.isNotEmpty ? MpColors.sky.withValues(alpha: 0.16) : MpColors.surface,
                    borderRadius: BorderRadius.circular(10),
                    border: Border.all(color: validCat.isNotEmpty ? MpColors.sky.withValues(alpha: 0.5) : MpColors.border),
                  ),
                  child: DropdownButtonHideUnderline(
                    child: DropdownButton<String>(
                      isExpanded: true,
                      dropdownColor: MpColors.surface,
                      style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: Colors.white),
                      value: validCat,
                      items: [
                        const DropdownMenuItem(value: '', child: Text('All Genres', overflow: TextOverflow.ellipsis)),
                        ..._categories.map((c) => DropdownMenuItem(
                              value: (c['key'] ?? '').toString(),
                              child: Text('${c['label'] ?? c['key']} (${c['count'] ?? 0})', overflow: TextOverflow.ellipsis),
                            )),
                      ],
                      onChanged: (v) {
                        setState(() {
                          _category = v ?? '';
                          _page = 0;
                        });
                        _loadTracks();
                      },
                    ),
                  ),
                ),
              ),
            ],
          ),
        ),
        Expanded(
          child: _loadingTracks && _tracks.isEmpty
              ? ListView(
                  padding: const EdgeInsets.all(14),
                  children: const [
                    WakinaShimmer(height: 54),
                    SizedBox(height: 8),
                    WakinaShimmer(height: 54),
                    SizedBox(height: 8),
                    WakinaShimmer(height: 54),
                    SizedBox(height: 8),
                    WakinaShimmer(height: 54),
                  ],
                )
              : _tracks.isEmpty
                  ? Center(
                      child: Padding(
                        padding: const EdgeInsets.all(24),
                        child: Text(
                          _filter == 'offline'
                              ? 'No tracks cached on Wakina yet.\nPlay any song online and it auto-caches here (up to 500 rolling).'
                              : 'No matching tracks.',
                          textAlign: TextAlign.center,
                          style: const TextStyle(color: MpColors.muted),
                        ),
                      ),
                    )
                  : ListView.builder(
                      padding: const EdgeInsets.symmetric(horizontal: 10),
                      itemCount: _tracks.length,
                      itemBuilder: (ctx, i) {
                        final t = _tracks[i];
                        final id = t['id'].toString();
                        final active = id == curId;
                        final fav = t['is_favorite'] == 1 || t['is_favorite'] == true;
                        final loc = (t['local_status'] as num?)?.toInt() ?? 0;
                        final plays = (t['play_count'] as num?)?.toInt() ?? 0;
                        final badge = loc == 2 ? ' 📌' : (loc == 1 ? ' ⚡' : '');
                        return Dismissible(
                          key: ValueKey('ms_row_$id'),
                          direction: DismissDirection.startToEnd,
                          background: Container(
                            alignment: Alignment.centerLeft,
                            padding: const EdgeInsets.only(left: 18),
                            decoration: BoxDecoration(
                              color: MpColors.sky.withValues(alpha: 0.2),
                              borderRadius: BorderRadius.circular(12),
                            ),
                            child: const Row(
                              children: [
                                Icon(Icons.queue_music_rounded, color: MpColors.sky, size: 18),
                                SizedBox(width: 6),
                                Text('Add to Up Next', style: TextStyle(color: MpColors.sky, fontWeight: FontWeight.w700, fontSize: 12)),
                              ],
                            ),
                          ),
                          confirmDismiss: (_) async {
                            HapticFeedback.lightImpact();
                            final r = await pi.addUpNext(id);
                            if (r['ok'] == true) _snack('Queued Up Next (#${r['up_next_count']})');
                            return false;
                          },
                          child: ListTile(
                            dense: true,
                            visualDensity: const VisualDensity(vertical: -1),
                            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                            tileColor: active ? MpColors.purple.withValues(alpha: 0.18) : null,
                            leading: ClipRRect(
                              borderRadius: BorderRadius.circular(8),
                              child: Image.network(
                                pi.artUrl(id),
                                width: 40,
                                height: 40,
                                fit: BoxFit.cover,
                                errorBuilder: (_, _, _) => Container(
                                  width: 40,
                                  height: 40,
                                  color: MpColors.card,
                                  child: const Icon(Icons.music_note_rounded, size: 18),
                                ),
                              ),
                            ),
                            title: Text(
                              '${t['title'] ?? t['filename'] ?? 'Untitled'}$badge',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: TextStyle(fontWeight: active ? FontWeight.w800 : FontWeight.w600, fontSize: 13.5),
                            ),
                            subtitle: Text(
                              '${t['artist'] ?? 'Local Music'}${plays > 0 ? ' • ${plays}p' : ''} • ${fmtSec(t['duration_sec'] as num?)}',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(fontSize: 11.5, color: MpColors.muted),
                            ),
                            trailing: Row(
                              mainAxisSize: MainAxisSize.min,
                              children: [
                                IconButton(
                                  visualDensity: VisualDensity.compact,
                                  tooltip: loc == 2 ? 'Unpin' : 'Pin offline on Wakina',
                                  onPressed: () {
                                    HapticFeedback.lightImpact();
                                    _togglePin(id, loc);
                                  },
                                  icon: Icon(
                                    loc == 2 ? Icons.push_pin_rounded : Icons.download_for_offline_outlined,
                                    size: 18,
                                    color: loc == 2 ? MpColors.emerald : MpColors.muted,
                                  ),
                                ),
                                IconButton(
                                  visualDensity: VisualDensity.compact,
                                tooltip: 'Add to Up Next',
                                onPressed: () async {
                                  final r = await pi.addUpNext(id);
                                  if (r['ok'] == true) _snack('Queued #${r['up_next_count']}');
                                },
                                icon: const Icon(Icons.add_circle_outline_rounded, size: 19, color: MpColors.sky),
                              ),
                              IconButton(
                                visualDensity: VisualDensity.compact,
                                tooltip: 'Favorite',
                                onPressed: () async {
                                  await pi.toggleFavorite(id);
                                  _loadTracks();
                                },
                                icon: Icon(
                                  fav ? Icons.favorite_rounded : Icons.favorite_border_rounded,
                                  size: 18,
                                  color: fav ? MpColors.rose : MpColors.muted,
                                ),
                              ),
                            ],
                          ),
                          onTap: () async {
                            final r = await pi.playTrack(
                              id,
                              queueIds: visIds,
                              category: _category.isNotEmpty ? _category : '',
                            );
                            if (r['ok'] == true) {
                              _tabs.animateTo(0);
                              Future.delayed(const Duration(milliseconds: 1200), () {
                                if (mounted) _loadTracks();
                              });
                            } else {
                              _snack((r['error'] ?? 'Could not play track').toString());
                            }
                          },
                        ),
                      );
                      },
                    ),
        ),
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
          decoration: const BoxDecoration(border: Border(top: BorderSide(color: MpColors.border))),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              TextButton(
                onPressed: _page > 0 ? () { _page--; _loadTracks(); } : null,
                child: const Text('◀ Prev'),
              ),
              Text('Page ${_page + 1} / $totalPages ($_total)', style: const TextStyle(fontSize: 12, color: MpColors.muted)),
              TextButton(
                onPressed: (_page + 1) < totalPages ? () { _page++; _loadTracks(); } : null,
                child: const Text('Next ▶'),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildQueueAndRecent(PiService pi) {
    final mus = pi.music;
    final prio = ((mus['up_next_tracks'] as List?) ?? []).map((e) => Map<String, dynamic>.from(e as Map)).toList();
    final pool = ((mus['upcoming_pool'] as List?) ?? []).map((e) => Map<String, dynamic>.from(e as Map)).toList();
    final recent = ((mus['recent_tracks'] as List?) ?? []).map((e) => Map<String, dynamic>.from(e as Map)).toList();

    return ListView(
      padding: const EdgeInsets.fromLTRB(12, 12, 12, 30),
      children: [
        if (prio.isNotEmpty) ...[
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text('PRIORITY UP NEXT (${prio.length})', style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w800, color: MpColors.sky)),
              TextButton(onPressed: () => pi.clearUpNext(), child: const Text('Clear', style: TextStyle(color: MpColors.rose))),
            ],
          ),
          ...prio.map((t) => _miniTrackTile(pi, t)),
          const Divider(color: MpColors.border, height: 24),
        ],
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 6),
          child: Text(
            mus['smart_flow'] == true ? '✨ SMART FLOW POOL' : 'UPCOMING IN POOL',
            style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w800, color: MpColors.muted),
          ),
        ),
        if (pool.isEmpty)
          const Padding(padding: EdgeInsets.all(14), child: Text('Start playing a track to populate Up Next.', style: TextStyle(color: MpColors.dim)))
        else
          ...pool.map((t) => _miniTrackTile(pi, t, showQueueAdd: true)),
        const Divider(color: MpColors.border, height: 28),
        const Padding(
          padding: EdgeInsets.symmetric(horizontal: 6, vertical: 6),
          child: Text('RECENTLY PLAYED', style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w800, color: MpColors.muted)),
        ),
        if (recent.isEmpty)
          const Padding(padding: EdgeInsets.all(14), child: Text('No recent tracks yet.', style: TextStyle(color: MpColors.dim)))
        else
          ...recent.map((t) => _miniTrackTile(pi, t, showQueueAdd: true)),
      ],
    );
  }

  Widget _miniTrackTile(PiService pi, Map<String, dynamic> t, {bool showQueueAdd = false}) {
    final id = t['id'].toString();
    final loc = (t['local_status'] as num?)?.toInt() ?? 0;
    return ListTile(
      dense: true,
      leading: ClipRRect(
        borderRadius: BorderRadius.circular(8),
        child: Image.network(
          pi.artUrl(id),
          width: 40,
          height: 40,
          fit: BoxFit.cover,
          errorBuilder: (_, _, _) => Container(width: 40, height: 40, color: MpColors.card, child: const Icon(Icons.music_note_rounded, size: 18)),
        ),
      ),
      title: Text('${t['title'] ?? 'Track'}${loc > 0 ? ' ⚡' : ''}', maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.w600)),
      subtitle: Text((t['artist'] ?? 'Local Music').toString(), maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11.5, color: MpColors.muted)),
      trailing: showQueueAdd
          ? IconButton(
              icon: const Icon(Icons.add_rounded, size: 20, color: MpColors.sky),
              onPressed: () async {
                final r = await pi.addUpNext(id);
                if (r['ok'] == true) _snack('Added to Up Next');
              },
            )
          : null,
      onTap: () async {
        final r = await pi.playTrack(id);
        if (r['ok'] == true) {
          _tabs.animateTo(0);
        } else {
          _snack((r['error'] ?? 'Could not play track').toString());
        }
      },
    );
  }
}
