import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../services/pi_service.dart';
import '../theme.dart';
import '../widgets/wakina_logo.dart';
import 'camera_screen.dart';
import 'pi_library_screen.dart';
import 'system_screen.dart';
import 'voice_screen.dart';

class HomeScreen extends StatefulWidget {
  final PiService pi;
  final void Function(int tabIndex, {String? initialQuery}) onSwitchTab;

  const HomeScreen({super.key, required this.pi, required this.onSwitchTab});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  final _cmdCtrl = TextEditingController();
  String _mode = 'write';

  @override
  void dispose() {
    _cmdCtrl.dispose();
    super.dispose();
  }

  String _greeting() {
    final h = DateTime.now().hour;
    if (h < 12) return 'Good Morning';
    if (h < 18) return 'Good Afternoon';
    return 'Good Evening';
  }

  void _launchCommand() {
    final q = _cmdCtrl.text.trim();
    _cmdCtrl.clear();
    HapticFeedback.lightImpact();
    if (_mode == 'write') {
      widget.onSwitchTab(1, initialQuery: q);
    } else if (_mode == 'music') {
      widget.onSwitchTab(2, initialQuery: q);
    } else if (_mode == 'qlinker') {
      widget.onSwitchTab(3, initialQuery: q);
    } else if (_mode == 'mread') {
      widget.onSwitchTab(98, initialQuery: q);
    } else if (_mode == 'voice') {
      widget.onSwitchTab(99, initialQuery: q);
    }
  }

  void _showManualIpDialog() {
    final ctrl = TextEditingController(text: widget.pi.host.isEmpty ? '192.168.10.58' : widget.pi.host);
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: MpColors.surface,
        title: const Text('Connect Wakina IP'),
        content: TextField(
          controller: ctrl,
          keyboardType: TextInputType.url,
          decoration: const InputDecoration(hintText: 'e.g. 192.168.10.58'),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('Cancel')),
          FilledButton(
            onPressed: () async {
              final ip = ctrl.text;
              Navigator.pop(ctx);
              final ok = await widget.pi.connectManual(ip);
              if (mounted) {
                ScaffoldMessenger.of(context).showSnackBar(
                  SnackBar(content: Text(ok ? 'Connected to Wakina (${widget.pi.host})' : 'Could not reach Wakina at $ip')),
                );
              }
            },
            child: const Text('Connect'),
          ),
        ],
      ),
    ).whenComplete(ctrl.dispose);
  }

  @override
  Widget build(BuildContext context) {
    final pi = widget.pi;
    final sys = pi.sys;
    final bt = pi.bt;
    final gw = pi.gateway;
    final counts = Map<String, dynamic>.from((gw['counts'] as Map?) ?? {});
    final pil = pi.piLib;
    final cam = pi.camera;
    final mus = pi.music;
    final wr = pi.writeStats;

    return RefreshIndicator(
      onRefresh: () => pi.discoverPi(forceScan: !pi.connected),
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 12, 18, 36),
        children: [
          // Live Connection Strip
          GestureDetector(
            onTap: () => pi.discoverPi(forceScan: true),
            onLongPress: _showManualIpDialog,
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 11),
              decoration: BoxDecoration(
                color: pi.connected
                    ? MpColors.emerald.withValues(alpha: 0.11)
                    : MpColors.amber.withValues(alpha: 0.12),
                borderRadius: BorderRadius.circular(14),
                border: Border.all(
                  color: (pi.connected ? MpColors.emerald : MpColors.amber).withValues(alpha: 0.35),
                ),
              ),
              child: Row(
                children: [
                  Container(
                    width: 9,
                    height: 9,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      color: pi.connected ? MpColors.emerald : MpColors.amber,
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      pi.connected
                          ? 'Wakina ${sys['lan_ip'] ?? pi.host} • BT3401 ${bt['connected'] == true ? '${bt['battery'] ?? ''}%' : 'OFF'} • ${sys['temp_c'] ?? '--'}°C'
                          : pi.discoveryStatus,
                      style: const TextStyle(fontSize: 12.5, fontWeight: FontWeight.w600),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                  if (pi.discovering)
                    const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                  else
                    InkWell(
                      onTap: _showManualIpDialog,
                      child: const Padding(
                        padding: EdgeInsets.symmetric(horizontal: 4),
                        child: Icon(Icons.tune_rounded, size: 18, color: MpColors.sky),
                      ),
                    ),
                ],
              ),
            ),
          ),

          const SizedBox(height: 18),
          Row(
            crossAxisAlignment: CrossAxisAlignment.center,
            children: [
              const WakinaLogo(size: 46),
              const SizedBox(width: 13),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '${_greeting()}, Mphathisi.',
                      style: const TextStyle(
                        fontSize: 22,
                        fontWeight: FontWeight.w800,
                        height: 1.15,
                        letterSpacing: -0.5,
                      ),
                    ),
                    const SizedBox(height: 3),
                    const Text(
                      'Wakina Edge Hub — low-latency notes, audio remote & AI.',
                      style: TextStyle(color: MpColors.muted, fontSize: 12.5),
                    ),
                  ],
                ),
              ),
            ],
          ),

          const SizedBox(height: 16),
          // Standard Timio 48h Ambient Mirror Strip (Read-Only from Zwanane via Wakina)
          _buildTimioMirrorCard(pi.timio),

          const SizedBox(height: 16),
          // Wakina Quick Command Box
          Container(
            padding: const EdgeInsets.fromLTRB(14, 10, 10, 10),
            decoration: BoxDecoration(
              color: MpColors.surface,
              borderRadius: BorderRadius.circular(18),
              border: Border.all(color: MpColors.border),
            ),
            child: Column(
              children: [
                Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: _cmdCtrl,
                        onSubmitted: (_) => _launchCommand(),
                        decoration: InputDecoration(
                          filled: false,
                          border: InputBorder.none,
                          enabledBorder: InputBorder.none,
                          focusedBorder: InputBorder.none,
                          contentPadding: const EdgeInsets.symmetric(horizontal: 4, vertical: 6),
                          hintText: _mode == 'write'
                              ? 'Jot a new Wakina Write note title...'
                              : (_mode == 'qlinker'
                                  ? 'Search iLearn notes, Wakina Write, gnresearch...'
                                  : (_mode == 'mread'
                                      ? "Ask Cannai's mRead a study question..."
                                      : (_mode == 'voice'
                                          ? 'Ask Wakina Voice (live web + speaker)...'
                                          : 'Search a song or artist to play on BT3401...'))),
                        ),
                      ),
                    ),
                    IconButton.filled(
                      style: IconButton.styleFrom(backgroundColor: MpColors.indigo),
                      onPressed: _launchCommand,
                      icon: const Icon(Icons.arrow_upward_rounded, color: Colors.white),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                SingleChildScrollView(
                  scrollDirection: Axis.horizontal,
                  child: Row(
                    children: [
                      _modeChip('write', '✍ Write'),
                      const SizedBox(width: 6),
                      _modeChip('music', 'Music'),
                      const SizedBox(width: 6),
                      _modeChip('qlinker', 'QLinker'),
                      const SizedBox(width: 6),
                      _modeChip('mread', 'mRead'),
                      const SizedBox(width: 6),
                      _modeChip('voice', '🎙 Voice'),
                    ],
                  ),
                ),
              ],
            ),
          ),

          const SizedBox(height: 16),
          // Featured Wakina Voice Hero Action Card (1-Tap Phone Mic -> Wakina Speaker!)
          InkWell(
            borderRadius: BorderRadius.circular(18),
            onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => VoiceScreen(pi: pi))),
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
              decoration: BoxDecoration(
                gradient: LinearGradient(
                  colors: [
                    MpColors.rose.withValues(alpha: 0.22),
                    MpColors.purple.withValues(alpha: 0.16),
                  ],
                ),
                borderRadius: BorderRadius.circular(18),
                border: Border.all(color: MpColors.rose.withValues(alpha: 0.4)),
              ),
              child: Row(
                children: [
                  Container(
                    width: 44,
                    height: 44,
                    decoration: BoxDecoration(
                      color: MpColors.rose.withValues(alpha: 0.22),
                      shape: BoxShape.circle,
                    ),
                    child: const Icon(Icons.mic_rounded, color: MpColors.rose, size: 24),
                  ),
                  const SizedBox(width: 14),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Text('Wakina Voice', style: TextStyle(fontSize: 15.5, fontWeight: FontWeight.w800)),
                        const SizedBox(height: 2),
                        Text(
                          'Hold or tap mic → live web search → speaks on ${pi.audio['active_label'] ?? 'BT3401'}',
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontSize: 11.5, color: MpColors.muted),
                        ),
                      ],
                    ),
                  ),
                  const Icon(Icons.arrow_forward_ios_rounded, size: 15, color: MpColors.rose),
                ],
              ),
            ),
          ),

          const SizedBox(height: 16),
          // Dedicated Wakina Feature Cards Grid
          GridView.count(
            crossAxisCount: 2,
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            crossAxisSpacing: 12,
            mainAxisSpacing: 12,
            childAspectRatio: 1.08,
            children: [
              _hubCard(
                icon: Icons.edit_note_rounded,
                color: MpColors.sky,
                title: 'Wakina Write',
                badge: '${wr['count'] ?? pi.cachedWriteNotes.length} Notes',
                sub: 'Pi-first Markdown → syncs to iLearn',
                onTap: () => widget.onSwitchTab(1),
              ),
              _hubCard(
                icon: Icons.music_note_rounded,
                color: MpColors.pink,
                title: 'Okum Music',
                badge: mus['play_state'] == 'playing'
                    ? (mus['from_cache'] == true ? '⚡ Playing' : '▶ Playing')
                    : '${((mus['cache'] as Map?)?['offline_count'] ?? 0)}/500 Pi',
                sub: 'MSpot-grade remote, 500 cache',
                onTap: () => widget.onSwitchTab(2),
              ),
              _hubCard(
                icon: Icons.forum_rounded,
                color: MpColors.emerald,
                title: 'iLearn QLinker',
                badge: counts['ilearn'] != null ? '${counts['ilearn']} Docs' : 'Read-Only',
                sub: 'Wakina Write, Zwanane, Okum & more',
                onTap: () => widget.onSwitchTab(3),
              ),
              _hubCard(
                icon: Icons.psychology_rounded,
                color: MpColors.purple,
                title: "Cannai's mRead",
                badge: counts['mread_docs'] != null ? '${counts['mread_docs']} Notes' : 'Synced AI',
                sub: 'Visual cards, 5Q Quiz & synced AI',
                onTap: () => widget.onSwitchTab(98),
              ),
              _hubCard(
                icon: Icons.library_books_rounded,
                color: MpColors.emerald,
                title: 'Wakina Library',
                badge: '${pil['count'] ?? 0} Offline',
                sub: 'SD vault (${pil['total_mb'] ?? 0} MB) + Upload',
                onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => PiLibraryScreen(pi: pi))),
              ),
              _hubCard(
                icon: Icons.videocam_rounded,
                color: MpColors.amber,
                title: 'IMX500 Camera',
                badge: cam['active'] == true ? '● Live' : 'Gallery',
                sub: 'Live preview, Snap gallery & Share',
                onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => CameraScreen(pi: pi))),
              ),
              _hubCard(
                icon: Icons.qr_code_2_rounded,
                color: MpColors.indigo,
                title: 'Wakina & QR',
                badge: '${sys['temp_c'] ?? '--'}°C',
                sub: 'BT3401, Gateway, Power',
                onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => SystemScreen(pi: pi))),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Color _parseHexColor(String? hex, Color fallback) {
    if (hex == null || hex.isEmpty) return fallback;
    final clean = hex.replaceFirst('#', '');
    if (clean.length == 6) {
      final v = int.tryParse('FF$clean', radix: 16);
      if (v != null) return Color(v);
    }
    return fallback;
  }

  String _fmtHm(int ms) {
    final d = DateTime.fromMillisecondsSinceEpoch(ms);
    return '${d.hour.toString().padLeft(2, '0')}:${d.minute.toString().padLeft(2, '0')}';
  }

  String _fmtMins(int mins) {
    final m = mins.clamp(1, 2880);
    if (m < 60) return '${m}m';
    final h = m ~/ 60;
    final r = m % 60;
    return r == 0 ? '${h}h' : '${h}h ${r}m';
  }

  Map<String, dynamic> _evaluateTimioLocally(Map<String, dynamic> raw) {
    final nowMs = DateTime.now().millisecondsSinceEpoch;
    final capMs = nowMs + 48 * 3600 * 1000;
    final list = (raw['blocks'] as List?) ?? const [];
    Map<String, dynamic>? active;
    Map<String, dynamic>? next;
    int upcomingCount = 0;
    final parsed = <Map<String, dynamic>>[];

    for (final item in list) {
      if (item is! Map) continue;
      final b = Map<String, dynamic>.from(item);
      final st = (b['start_time'] as num?)?.toInt() ?? 0;
      final en = (b['end_time'] as num?)?.toInt() ?? 0;
      final status = (b['status'] ?? 'scheduled').toString();
      final isSched = status == 'scheduled';
      final isActive = isSched && nowMs >= st && nowMs < en;
      final isUpcoming = isSched && st > nowMs && st <= capMs;
      if (isActive || isUpcoming) upcomingCount++;
      final total = (en - st) > 0 ? (en - st) : 1;
      b['is_active'] = isActive;
      b['is_upcoming'] = isUpcoming;
      b['progress'] = ((nowMs - st) / total).clamp(0.0, 1.0);
      b['remaining_min'] = ((en - nowMs) / 60000).ceil().clamp(0, 2880);
      parsed.add(b);
      if (isActive && active == null) {
        active = b;
      } else if (isUpcoming && next == null) {
        next = b;
      }
    }

    return {
      'active': active,
      'next': next,
      'upcoming_count': upcomingCount,
      'blocks': parsed,
    };
  }

  void _showTimio48hSheet(Map<String, dynamic> evaluated) {
    final blocks = (evaluated['blocks'] as List).cast<Map<String, dynamic>>();
    showModalBottomSheet(
      context: context,
      backgroundColor: MpColors.surface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(22)),
      ),
      builder: (ctx) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(18, 14, 18, 22),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Row(
                children: [
                  Icon(Icons.hourglass_bottom_rounded, color: MpColors.amber, size: 20),
                  SizedBox(width: 8),
                  Expanded(
                    child: Text(
                      'Timio 48h Timeline Mirror',
                      style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800),
                    ),
                  ),
                  Text(
                    'Edit in Zwanane',
                    style: TextStyle(fontSize: 11, color: MpColors.muted),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              if (blocks.isEmpty)
                const Padding(
                  padding: EdgeInsets.symmetric(vertical: 20),
                  child: Text(
                    'No blocks lined up in Zwanane\'s 48h Timio timeline yet.',
                    style: TextStyle(color: MpColors.muted, fontSize: 13),
                  ),
                )
              else
                ConstrainedBox(
                  constraints: const BoxConstraints(maxHeight: 340),
                  child: ListView.separated(
                    shrinkWrap: true,
                    itemCount: blocks.length,
                    separatorBuilder: (_, _) => const SizedBox(height: 8),
                    itemBuilder: (_, i) {
                      final b = blocks[i];
                      final accent = _parseHexColor(b['color']?.toString(), MpColors.amber);
                      final isActive = b['is_active'] == true;
                      return Container(
                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                        decoration: BoxDecoration(
                          color: isActive ? accent.withValues(alpha: 0.14) : MpColors.bg,
                          borderRadius: BorderRadius.circular(12),
                          border: Border.all(
                            color: isActive ? accent.withValues(alpha: 0.5) : MpColors.border,
                          ),
                        ),
                        child: Row(
                          children: [
                            Container(
                              width: 4,
                              height: 32,
                              decoration: BoxDecoration(
                                color: accent,
                                borderRadius: BorderRadius.circular(3),
                              ),
                            ),
                            const SizedBox(width: 10),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(
                                    '${_fmtHm((b['start_time'] as num).toInt())} – ${_fmtHm((b['end_time'] as num).toInt())} • ${b['category_label'] ?? 'Block'}',
                                    style: TextStyle(
                                      fontSize: 11,
                                      fontWeight: FontWeight.w700,
                                      color: isActive ? accent : MpColors.muted,
                                    ),
                                  ),
                                  Text(
                                    (b['title'] ?? '').toString(),
                                    style: const TextStyle(
                                      fontSize: 13.5,
                                      fontWeight: FontWeight.w700,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                            if (isActive)
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                decoration: BoxDecoration(
                                  color: accent.withValues(alpha: 0.2),
                                  borderRadius: BorderRadius.circular(6),
                                ),
                                child: Text(
                                  'LIVE',
                                  style: TextStyle(fontSize: 9.5, fontWeight: FontWeight.w800, color: accent),
                                ),
                              ),
                          ],
                        ),
                      );
                    },
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildTimioMirrorCard(Map<String, dynamic> rawTimio) {
    final ev = _evaluateTimioLocally(rawTimio);
    final active = ev['active'] as Map<String, dynamic>?;
    final next = ev['next'] as Map<String, dynamic>?;
    final upcomingCount = ev['upcoming_count'] as int;

    final Color accent;
    final double progress;
    final String badge;
    final String title;
    final String subtitle;

    if (active != null) {
      accent = _parseHexColor(active['color']?.toString(), MpColors.amber);
      progress = (active['progress'] as num).toDouble();
      badge = 'RIGHT NOW • ${(active['category_label'] ?? 'FOCUS').toString().toUpperCase()}';
      title = (active['title'] ?? '').toString();
      final rem = _fmtMins((active['remaining_min'] as num).toInt());
      final range = '${_fmtHm((active['start_time'] as num).toInt())}–${_fmtHm((active['end_time'] as num).toInt())}';
      subtitle = next != null
          ? '$range • $rem left • Next ${_fmtHm((next['start_time'] as num).toInt())}: ${next['title']}'
          : '$range • $rem left • Edit in Zwanane';
    } else if (next != null) {
      accent = _parseHexColor(next['color']?.toString(), MpColors.amber);
      progress = 0.08;
      final untilMin = (((next['start_time'] as num).toInt() - DateTime.now().millisecondsSinceEpoch) / 60000).ceil();
      badge = 'UP NEXT IN ${_fmtMins(untilMin).toUpperCase()}';
      title = (next['title'] ?? '').toString();
      subtitle = '${_fmtHm((next['start_time'] as num).toInt())}–${_fmtHm((next['end_time'] as num).toInt())} • $upcomingCount block(s) lined up';
    } else {
      accent = const Color(0xFFF43F5E);
      progress = 0.0;
      badge = 'TIMIO • UNCLAIMED TIME';
      title = 'Open Zwanane to set your 48h timeline';
      subtitle = 'Mirrored read-only across Master Pi Hub';
    }

    return InkWell(
      onTap: () => _showTimio48hSheet(ev),
      borderRadius: BorderRadius.circular(16),
      child: Container(
        decoration: BoxDecoration(
          color: MpColors.surface,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: accent.withValues(alpha: 0.42)),
        ),
        clipBehavior: Clip.antiAlias,
        child: Column(
          children: [
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 11),
              child: Row(
                children: [
                  Container(
                    width: 36,
                    height: 36,
                    decoration: BoxDecoration(
                      color: accent.withValues(alpha: 0.14),
                      borderRadius: BorderRadius.circular(10),
                      border: Border.all(color: accent.withValues(alpha: 0.35)),
                    ),
                    child: Icon(Icons.hourglass_bottom_rounded, color: accent, size: 20),
                  ),
                  const SizedBox(width: 11),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          badge,
                          style: TextStyle(
                            fontSize: 9.5,
                            fontWeight: FontWeight.w800,
                            letterSpacing: 0.7,
                            color: accent,
                          ),
                        ),
                        const SizedBox(height: 2),
                        Text(
                          title,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.w800),
                        ),
                        const SizedBox(height: 1),
                        Text(
                          subtitle,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontSize: 11, color: MpColors.muted),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(width: 6),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 4),
                    decoration: BoxDecoration(
                      color: MpColors.amber.withValues(alpha: 0.14),
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Text(
                      '48h ($upcomingCount)',
                      style: const TextStyle(fontSize: 10.5, fontWeight: FontWeight.w800, color: MpColors.amber),
                    ),
                  ),
                ],
              ),
            ),
            LinearProgressIndicator(
              value: progress,
              minHeight: 3,
              backgroundColor: MpColors.bg,
              color: accent,
            ),
          ],
        ),
      ),
    );
  }

  Widget _modeChip(String key, String label) {
    final active = _mode == key;
    return GestureDetector(
      onTap: () => setState(() => _mode = key),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
        decoration: BoxDecoration(
          color: active ? MpColors.indigo.withValues(alpha: 0.28) : Colors.white.withValues(alpha: 0.05),
          borderRadius: BorderRadius.circular(8),
          border: Border.all(color: active ? MpColors.indigo : MpColors.border),
        ),
        child: Text(
          label,
          style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600, color: active ? Colors.white : MpColors.muted),
        ),
      ),
    );
  }

  Widget _hubCard({
    required IconData icon,
    required Color color,
    required String title,
    required String badge,
    required String sub,
    required VoidCallback onTap,
  }) {
    return InkWell(
      borderRadius: BorderRadius.circular(18),
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.all(15),
        decoration: BoxDecoration(
          color: MpColors.card,
          borderRadius: BorderRadius.circular(18),
          border: Border.all(color: MpColors.border),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Container(
                  width: 38,
                  height: 38,
                  decoration: BoxDecoration(
                    color: color.withValues(alpha: 0.16),
                    borderRadius: BorderRadius.circular(11),
                  ),
                  child: Icon(icon, color: color, size: 21),
                ),
                Flexible(
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
                    decoration: BoxDecoration(
                      color: color.withValues(alpha: 0.15),
                      borderRadius: BorderRadius.circular(99),
                    ),
                    child: Text(
                      badge,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(fontSize: 10.5, fontWeight: FontWeight.w700, color: color),
                    ),
                  ),
                ),
              ],
            ),
            const Spacer(),
            Text(title, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w800)),
            const SizedBox(height: 3),
            Text(sub, maxLines: 2, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11.5, color: MpColors.muted)),
          ],
        ),
      ),
    );
  }
}

