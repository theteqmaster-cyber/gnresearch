import 'dart:async';
import 'package:flutter/material.dart';
import '../services/pi_service.dart';
import '../theme.dart';

class MusicScreen extends StatefulWidget {
  final PiService pi;
  final String? initialQuery;

  const MusicScreen({super.key, required this.pi, this.initialQuery});

  @override
  State<MusicScreen> createState() => _MusicScreenState();
}

class _MusicScreenState extends State<MusicScreen> with SingleTickerProviderStateMixin {
  late TabController _tabs;
  final _searchCtrl = TextEditingController();
  Timer? _debounce;
  String _filter = 'all';
  int _page = 0;
  static const int _pageSize = 50;
  int _total = 0;
  Map<String, dynamic> _counts = {};
  List<Map<String, dynamic>> _tracks = [];
  bool _loadingTracks = false;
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
    if (widget.pi.connected && _tracks.isEmpty && !_loadingTracks) {
      _loadTracks();
    }
  }

  @override
  void didUpdateWidget(covariant MusicScreen oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.initialQuery != null &&
        widget.initialQuery!.isNotEmpty &&
        widget.initialQuery != oldWidget.initialQuery) {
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
    setState(() => _loadingTracks = true);
    final res = await widget.pi.queryTracks(
      q: _searchCtrl.text.trim(),
      filter: _filter,
      limit: _pageSize,
      offset: _page * _pageSize,
    );
    if (!mounted) return;
    setState(() {
      _loadingTracks = false;
      if (res['ok'] == true) {
        _total = (res['total'] as num?)?.toInt() ?? 0;
        _counts = Map<String, dynamic>.from((res['counts'] as Map?) ?? {});
        _tracks = ((res['tracks'] as List?) ?? [])
            .map((e) => Map<String, dynamic>.from(e as Map))
            .toList();
      }
    });
  }

  void _snack(String msg) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(msg), duration: const Duration(milliseconds: 1600)),
    );
  }

  @override
  Widget build(BuildContext context) {
    final pi = widget.pi;
    final aud = pi.audio;
    final activeLbl = (aud['active_label'] ?? 'BT3401').toString();

    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 0),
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
    final tid = tr?['id']?.toString() ?? '';
    final title = (tr?['title'] ?? tr?['filename'] ?? 'Nothing Playing').toString();
    final artist = (tr?['artist'] ?? 'Pick a song from Library').toString();
    final isFav = tr?['is_favorite'] == 1 || tr?['is_favorite'] == true;
    final plays = (tr?['play_count'] as num?)?.toInt() ?? 0;
    final dur = pi.liveDurationSec;
    final pos = (_dragScrub ?? pi.liveElapsedSec).clamp(0.0, dur > 0 ? dur : 1.0);
    final vol = _dragVol ?? ((aud['volume'] as num?)?.toDouble() ?? 80.0);
    final sinks = ((aud['sinks'] as List?) ?? []).map((e) => Map<String, dynamic>.from(e as Map)).toList();
    final shuffle = mus['shuffle'] == true;
    final loop = (mus['loop_mode'] ?? 'all').toString();

    return ListView(
      padding: const EdgeInsets.fromLTRB(22, 20, 22, 30),
      children: [
        // Big MSpot-Style Cover Art Hero
        Center(
          child: Container(
            width: 240,
            height: 240,
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(24),
              boxShadow: [
                BoxShadow(
                  color: MpColors.purple.withValues(alpha: 0.28),
                  blurRadius: 34,
                  offset: const Offset(0, 14),
                ),
              ],
              border: Border.all(color: Colors.white.withValues(alpha: 0.14)),
              color: MpColors.card,
            ),
            clipBehavior: Clip.antiAlias,
            child: tid.isNotEmpty
                ? Image.network(
                    pi.artUrl(tid),
                    fit: BoxFit.cover,
                    errorBuilder: (_, _, _) => const Center(child: Icon(Icons.music_note_rounded, size: 72, color: MpColors.sky)),
                  )
                : const Center(child: Icon(Icons.music_note_rounded, size: 72, color: MpColors.sky)),
          ),
        ),
        const SizedBox(height: 22),
        Text(
          title,
          textAlign: TextAlign.center,
          maxLines: 2,
          overflow: TextOverflow.ellipsis,
          style: const TextStyle(fontSize: 21, fontWeight: FontWeight.w800, letterSpacing: -0.4),
        ),
        const SizedBox(height: 5),
        Text(
          artist,
          textAlign: TextAlign.center,
          style: const TextStyle(fontSize: 15, color: MpColors.sky, fontWeight: FontWeight.w600),
        ),
        const SizedBox(height: 12),
        Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            if (plays > 0)
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                margin: const EdgeInsets.only(right: 8),
                decoration: BoxDecoration(
                  color: MpColors.amber.withValues(alpha: 0.15),
                  borderRadius: BorderRadius.circular(99),
                ),
                child: Text('🔥 $plays plays', style: const TextStyle(fontSize: 11.5, color: MpColors.amber, fontWeight: FontWeight.w700)),
              ),
            OutlinedButton.icon(
              style: OutlinedButton.styleFrom(
                foregroundColor: isFav ? MpColors.rose : MpColors.text,
                side: BorderSide(color: isFav ? MpColors.rose : MpColors.border),
                visualDensity: VisualDensity.compact,
              ),
              onPressed: tid.isEmpty ? null : () => pi.toggleFavorite(),
              icon: Icon(isFav ? Icons.favorite_rounded : Icons.favorite_border_rounded, size: 17),
              label: Text(isFav ? 'Favorited' : 'Favorite'),
            ),
            const SizedBox(width: 8),
            OutlinedButton.icon(
              style: OutlinedButton.styleFrom(
                foregroundColor: MpColors.text,
                side: const BorderSide(color: MpColors.border),
                visualDensity: VisualDensity.compact,
              ),
              onPressed: tid.isEmpty
                  ? null
                  : () async {
                      final r = await pi.addUpNext(tid);
                      if (r['ok'] == true) _snack('Queued Up Next (#${r['up_next_count']})');
                    },
              icon: const Icon(Icons.queue_music_rounded, size: 17),
              label: const Text('+ Queue'),
            ),
          ],
        ),
        const SizedBox(height: 20),

        // Real-time mpv Progress Scrubber
        SliderTheme(
          data: SliderTheme.of(context).copyWith(
            activeTrackColor: MpColors.purple,
            inactiveTrackColor: Colors.white.withValues(alpha: 0.12),
            thumbColor: Colors.white,
            trackHeight: 4,
            thumbShape: const RoundSliderThumbShape(enabledThumbRadius: 7),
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
              Text(fmtSec(pos), style: const TextStyle(fontFamily: 'monospace', fontSize: 12, color: MpColors.muted)),
              if (pi.isBuffering)
                const Text('Buffering...', style: TextStyle(fontSize: 11.5, color: MpColors.sky, fontWeight: FontWeight.w600)),
              Text(fmtSec(dur), style: const TextStyle(fontFamily: 'monospace', fontSize: 12, color: MpColors.muted)),
            ],
          ),
        ),
        const SizedBox(height: 14),

        // Centered Playback Controls
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceEvenly,
          children: [
            IconButton(
              onPressed: () => pi.musicCmd('shuffle'),
              icon: Icon(Icons.shuffle_rounded, color: shuffle ? MpColors.purple : MpColors.muted),
            ),
            IconButton(
              onPressed: () => pi.musicCmd('prev'),
              iconSize: 32,
              icon: const Icon(Icons.skip_previous_rounded),
            ),
            InkWell(
              borderRadius: BorderRadius.circular(99),
              onTap: () => pi.musicCmd('toggle'),
              child: Container(
                width: 64,
                height: 64,
                decoration: const BoxDecoration(
                  shape: BoxShape.circle,
                  gradient: LinearGradient(colors: [MpColors.pink, MpColors.purple, MpColors.indigo]),
                ),
                child: Icon(
                  pi.isPlaying ? Icons.pause_rounded : Icons.play_arrow_rounded,
                  size: 36,
                  color: Colors.white,
                ),
              ),
            ),
            IconButton(
              onPressed: () => pi.musicCmd('next'),
              iconSize: 32,
              icon: const Icon(Icons.skip_next_rounded),
            ),
            IconButton(
              onPressed: () => pi.musicCmd('loop'),
              icon: Icon(
                loop == 'one' ? Icons.repeat_one_rounded : Icons.repeat_rounded,
                color: loop != 'off' ? MpColors.purple : MpColors.muted,
              ),
            ),
          ],
        ),
        const SizedBox(height: 18),

        // Volume Control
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
              onPressed: () => pi.musicCmd('stop'),
              icon: const Icon(Icons.stop_circle_outlined, color: MpColors.rose),
            ),
          ],
        ),

        // Speaker Sink Switcher (BT3401 vs 3.5mm)
        if (sinks.isNotEmpty) ...[
          const SizedBox(height: 8),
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
                onSelected: (_) => pi.setSink((s['id'] as num).toInt()),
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

    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(14, 12, 14, 8),
          child: TextField(
            controller: _searchCtrl,
            onChanged: (_) {
              _debounce?.cancel();
              _debounce = Timer(const Duration(milliseconds: 220), () {
                _page = 0;
                _loadTracks();
              });
            },
            decoration: InputDecoration(
              hintText: 'Search ${_counts['all'] ?? 4800}+ tracks, artists...',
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
        SizedBox(
          height: 38,
          child: ListView(
            scrollDirection: Axis.horizontal,
            padding: const EdgeInsets.symmetric(horizontal: 14),
            children: [
              _fltChip('all', 'All ${_counts['all'] ?? ''}'),
              _fltChip('favorites', '♥ Favs ${_counts['favorites'] ?? ''}'),
              _fltChip('most_played', '🔥 Top ${_counts['most_played'] ?? ''}'),
              _fltChip('recent', '🕒 Recent'),
            ],
          ),
        ),
        const SizedBox(height: 6),
        Expanded(
          child: _loadingTracks
              ? const Center(child: CircularProgressIndicator())
              : _tracks.isEmpty
                  ? const Center(child: Text('No matching tracks.', style: TextStyle(color: MpColors.muted)))
                  : ListView.builder(
                      padding: const EdgeInsets.symmetric(horizontal: 10),
                      itemCount: _tracks.length,
                      itemBuilder: (ctx, i) {
                        final t = _tracks[i];
                        final id = t['id'].toString();
                        final active = id == curId;
                        final fav = t['is_favorite'] == 1 || t['is_favorite'] == true;
                        final plays = (t['play_count'] as num?)?.toInt() ?? 0;
                        return ListTile(
                          dense: true,
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                          tileColor: active ? MpColors.purple.withValues(alpha: 0.18) : null,
                          leading: ClipRRect(
                            borderRadius: BorderRadius.circular(8),
                            child: Image.network(
                              pi.artUrl(id),
                              width: 44,
                              height: 44,
                              fit: BoxFit.cover,
                              errorBuilder: (_, _, _) => Container(
                                width: 44,
                                height: 44,
                                color: MpColors.card,
                                child: const Icon(Icons.music_note_rounded, size: 20),
                              ),
                            ),
                          ),
                          title: Text(
                            (t['title'] ?? t['filename'] ?? 'Untitled').toString(),
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: TextStyle(fontWeight: active ? FontWeight.w800 : FontWeight.w600, fontSize: 13.5),
                          ),
                          subtitle: Text(
                            '${t['artist'] ?? 'Local Music'}${plays > 0 ? ' • $plays plays' : ''} • ${fmtSec(t['duration_sec'] as num?)}',
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(fontSize: 11.5, color: MpColors.muted),
                          ),
                          trailing: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              IconButton(
                                visualDensity: VisualDensity.compact,
                                tooltip: 'Add to Up Next',
                                onPressed: () async {
                                  final r = await pi.addUpNext(id);
                                  if (r['ok'] == true) _snack('Queued #${r['up_next_count']}');
                                },
                                icon: const Icon(Icons.add_circle_outline_rounded, size: 20, color: MpColors.sky),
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
                                  size: 19,
                                  color: fav ? MpColors.rose : MpColors.muted,
                                ),
                              ),
                            ],
                          ),
                          onTap: () async {
                            await pi.playTrack(id, queueIds: visIds);
                            _tabs.animateTo(0);
                          },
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

  Widget _fltChip(String key, String label) {
    final active = _filter == key;
    return Padding(
      padding: const EdgeInsets.only(right: 8),
      child: ChoiceChip(
        selected: active,
        selectedColor: MpColors.indigo.withValues(alpha: 0.34),
        label: Text(label.trim(), style: const TextStyle(fontSize: 12)),
        onSelected: (_) {
          _filter = key;
          _page = 0;
          _loadTracks();
        },
      ),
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
        const Padding(
          padding: EdgeInsets.symmetric(horizontal: 6, vertical: 6),
          child: Text('UPCOMING IN POOL', style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w800, color: MpColors.muted)),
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
      title: Text((t['title'] ?? 'Track').toString(), maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.w600)),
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
        await pi.playTrack(id);
        _tabs.animateTo(0);
      },
    );
  }
}

