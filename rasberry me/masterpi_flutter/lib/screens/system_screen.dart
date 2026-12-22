import 'package:flutter/material.dart';
import '../services/pi_service.dart';
import '../theme.dart';

class SystemScreen extends StatefulWidget {
  final PiService pi;
  const SystemScreen({super.key, required this.pi});

  @override
  State<SystemScreen> createState() => _SystemScreenState();
}

class _SystemScreenState extends State<SystemScreen> {
  final _gwIpCtrl = TextEditingController();
  final _gwPassCtrl = TextEditingController();
  final _piIpCtrl = TextEditingController();
  final _groqKeyCtrl = TextEditingController();
  bool _pairing = false;
  bool _savingVoice = false;

  @override
  void initState() {
    super.initState();
    _piIpCtrl.text = widget.pi.host;
    _gwIpCtrl.text = (widget.pi.gateway['gateway_ip'] ?? '').toString();
  }

  @override
  void dispose() {
    _gwIpCtrl.dispose();
    _gwPassCtrl.dispose();
    _piIpCtrl.dispose();
    _groqKeyCtrl.dispose();
    super.dispose();
  }

  void _snack(String msg) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));
  }

  Future<void> _power(String action) async {
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: MpColors.surface,
        title: Text(action == 'reboot' ? 'Safe Reboot Pi 4?' : 'Safe Shutdown Pi 4?'),
        content: Text(
          action == 'reboot'
              ? 'Wakina will reboot cleanly and rejoin Wi-Fi automatically.'
              : 'Wait 10 seconds after shutdown before unplugging USB-C power.',
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: const Text('Cancel')),
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: MpColors.rose),
            onPressed: () => Navigator.pop(ctx, true),
            child: Text(action == 'reboot' ? 'Reboot' : 'Shutdown'),
          ),
        ],
      ),
    );
    if (ok != true) return;
    await widget.pi.postJson('/api/system/power', {'action': action});
    _snack(action == 'reboot' ? 'Rebooting Pi 4...' : 'Shutting down Pi 4...');
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: widget.pi,
      builder: (ctx, _) {
        final pi = widget.pi;
        final sys = pi.sys;
        final bt = pi.bt;
        final gw = pi.gateway;
        final pil = pi.piLib;
        final paired = Map<String, dynamic>.from((gw['paired'] as Map?) ?? {});

        if (_gwIpCtrl.text.isEmpty && (gw['gateway_ip'] ?? '').toString().isNotEmpty) {
          _gwIpCtrl.text = gw['gateway_ip'].toString();
        }

        return Scaffold(
          appBar: AppBar(title: const Text('Pi & System Control')),
          body: ListView(
            padding: const EdgeInsets.fromLTRB(16, 10, 16, 36),
            children: [
              // Pi Connection & Discovery Card
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Icon(Icons.radar_rounded, color: pi.connected ? MpColors.emerald : MpColors.amber),
                          const SizedBox(width: 8),
                          Expanded(
                            child: Text(
                              pi.connected ? 'Wakina Connected (${sys['lan_ip'] ?? pi.host})' : 'Wakina Discovery',
                              style: const TextStyle(fontSize: 15.5, fontWeight: FontWeight.w800),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 6),
                      Text(
                        pi.connected
                            ? 'Wi-Fi: ${sys['wifi_ssid'] ?? 'LAN'} • ${sys['uptime'] ?? ''}'
                            : pi.discoveryStatus,
                        style: const TextStyle(fontSize: 12.5, color: MpColors.muted),
                      ),
                      const SizedBox(height: 12),
                      Row(
                        children: [
                          Expanded(
                            child: TextField(
                              controller: _piIpCtrl,
                              decoration: const InputDecoration(hintText: 'Pi IP (e.g. 192.168.10.58)'),
                            ),
                          ),
                          const SizedBox(width: 8),
                          FilledButton(
                            onPressed: () async {
                              final ok = await pi.connectManual(_piIpCtrl.text);
                              _snack(ok ? 'Connected to ${pi.host}' : 'Could not reach Pi');
                            },
                            child: const Text('Connect'),
                          ),
                        ],
                      ),
                      const SizedBox(height: 10),
                      SizedBox(
                        width: double.infinity,
                        child: OutlinedButton.icon(
                          onPressed: pi.discovering ? null : () => pi.discoverPi(forceScan: true),
                          icon: pi.discovering
                              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                              : const Icon(Icons.wifi_find_rounded),
                          label: Text(pi.discovering ? 'Scanning Wi-Fi...' : 'Auto-Discover Pi (UDP + Subnet)'),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 14),

              // Live Telemetry Tiles
              GridView.count(
                crossAxisCount: 2,
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                crossAxisSpacing: 10,
                mainAxisSpacing: 10,
                childAspectRatio: 2.1,
                children: [
                  _statTile('CPU Temp', '${sys['temp_c'] ?? '--'}°C', MpColors.amber),
                  _statTile('RAM Usage', '${sys['ram_used_pct'] ?? '--'}%', MpColors.sky),
                  _statTile('SD Card Free', '${sys['disk_free_gb'] ?? '--'} GB', MpColors.emerald),
                  _statTile('BT3401', bt['connected'] == true ? '${bt['battery'] ?? 'ON'}%' : 'Disconnected', MpColors.purple),
                  _statTile('Gateway', gw['online'] == true ? 'Online' : 'Offline', gw['online'] == true ? MpColors.emerald : MpColors.amber),
                  _statTile('Pi Library', '${pil['count'] ?? 0} (${pil['total_mb'] ?? 0} MB)', MpColors.indigo),
                ],
              ),
              const SizedBox(height: 14),

              // Gateway 3-Bridge Pairing
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text('Gateway 3-Bridge Link', style: TextStyle(fontSize: 15.5, fontWeight: FontWeight.w800)),
                      const SizedBox(height: 8),
                      Wrap(
                        spacing: 8,
                        runSpacing: 6,
                        children: [
                          _bridgePill('mSpot', paired['mspot'] == true),
                          _bridgePill('iLearn', paired['ilearn'] == true),
                          _bridgePill("Cannai's mRead", paired['mread'] == true),
                        ],
                      ),
                      const SizedBox(height: 12),
                      TextField(controller: _gwIpCtrl, decoration: const InputDecoration(hintText: 'Gateway IP (e.g. 192.168.10.200)')),
                      const SizedBox(height: 8),
                      TextField(
                        controller: _gwPassCtrl,
                        obscureText: true,
                        decoration: const InputDecoration(hintText: 'Gateway password'),
                      ),
                      const SizedBox(height: 10),
                      Row(
                        children: [
                          Expanded(
                            child: FilledButton(
                              onPressed: _pairing
                                  ? null
                                  : () async {
                                      if (_gwPassCtrl.text.trim().isEmpty) return _snack('Enter Gateway password');
                                      setState(() => _pairing = true);
                                      final res = await pi.postJson('/api/gateway/pair', {
                                        'password': _gwPassCtrl.text.trim(),
                                        'gateway_ip': _gwIpCtrl.text.trim(),
                                      });
                                      if (!mounted) return;
                                      setState(() => _pairing = false);
                                      if (res['ok'] == true) {
                                        _gwPassCtrl.clear();
                                        await pi.refreshStatus();
                                        _snack('All 3 Gateway bridges linked!');
                                      } else {
                                        _snack((res['error'] ?? 'Pairing failed').toString());
                                      }
                                    },
                              child: Text(_pairing ? 'Linking...' : 'Link All 3 Bridges'),
                            ),
                          ),
                          const SizedBox(width: 8),
                          OutlinedButton(
                            onPressed: () async {
                              _snack('Pinging Gateway...');
                              await pi.postJson('/api/gateway/refresh');
                              await pi.refreshStatus();
                            },
                            child: const Text('Ping'),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 14),

              // Groq Voice Assistant Setup Card
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          const Expanded(
                            child: Text('🎙 Groq Voice Assistant', style: TextStyle(fontSize: 15.5, fontWeight: FontWeight.w800)),
                          ),
                          _bridgePill(
                            pi.voice['configured'] == true ? 'Active (${pi.voice['voice'] ?? 'troy'})' : 'Needs Key',
                            pi.voice['configured'] == true,
                          ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      const Text(
                        'Stored on Pi (0600) so Voice AI works online even when PC is powered off.',
                        style: TextStyle(fontSize: 12, color: MpColors.muted),
                      ),
                      const SizedBox(height: 10),
                      Row(
                        children: [
                          Expanded(
                            child: TextField(
                              controller: _groqKeyCtrl,
                              obscureText: true,
                              decoration: const InputDecoration(hintText: 'Update Groq API key (gsk_...)'),
                            ),
                          ),
                          const SizedBox(width: 8),
                          FilledButton(
                            onPressed: _savingVoice
                                ? null
                                : () async {
                                    final k = _groqKeyCtrl.text.trim();
                                    if (k.isEmpty) return _snack('Enter a Groq API key');
                                    setState(() => _savingVoice = true);
                                    final r = await pi.voiceConfig(groqApiKey: k);
                                    if (!mounted) return;
                                    setState(() => _savingVoice = false);
                                    if (r['ok'] == true) {
                                      _groqKeyCtrl.clear();
                                      _snack('Groq Voice key saved on Pi!');
                                    } else {
                                      _snack((r['error'] ?? 'Save failed').toString());
                                    }
                                  },
                            child: Text(_savingVoice ? '...' : 'Save'),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 14),

              // BT3401 & Power Controls
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text('BT3401 & Hardware Actions', style: TextStyle(fontSize: 15.5, fontWeight: FontWeight.w800)),
                      const SizedBox(height: 12),
                      Wrap(
                        spacing: 8,
                        runSpacing: 8,
                        children: [
                          FilledButton.tonalIcon(
                            onPressed: () async {
                              _snack('Reconnecting BT3401...');
                              await pi.postJson('/api/bt/reconnect');
                              await pi.refreshStatus();
                            },
                            icon: const Icon(Icons.bluetooth_connected_rounded, size: 18),
                            label: const Text('Reconnect BT3401'),
                          ),
                          FilledButton.tonalIcon(
                            onPressed: () async {
                              _snack('Syncing BT3401 clock...');
                              await pi.postJson('/api/bt/sync_clock');
                              await pi.refreshStatus();
                            },
                            icon: const Icon(Icons.access_time_rounded, size: 18),
                            label: const Text('Sync Clock'),
                          ),
                          OutlinedButton.icon(
                            onPressed: () async {
                              await pi.postJson('/api/system/chime');
                              _snack('Boot chime played');
                            },
                            icon: const Icon(Icons.notifications_active_outlined, size: 18),
                            label: const Text('Test Chime'),
                          ),
                        ],
                      ),
                      const Divider(color: MpColors.border, height: 26),
                      Row(
                        children: [
                          Expanded(
                            child: OutlinedButton.icon(
                              style: OutlinedButton.styleFrom(foregroundColor: MpColors.amber, side: BorderSide(color: MpColors.amber.withValues(alpha: 0.45))),
                              onPressed: () => _power('reboot'),
                              icon: const Icon(Icons.restart_alt_rounded),
                              label: const Text('Safe Reboot'),
                            ),
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            child: OutlinedButton.icon(
                              style: OutlinedButton.styleFrom(foregroundColor: MpColors.rose, side: BorderSide(color: MpColors.rose.withValues(alpha: 0.45))),
                              onPressed: () => _power('shutdown'),
                              icon: const Icon(Icons.power_settings_new_rounded),
                              label: const Text('Shutdown'),
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),
        );
      },
    );
  }

  Widget _statTile(String label, String val, Color col) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      decoration: BoxDecoration(
        color: MpColors.card,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: MpColors.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Text(label, style: const TextStyle(fontSize: 11, color: MpColors.muted)),
          const SizedBox(height: 3),
          Text(val, maxLines: 1, overflow: TextOverflow.ellipsis, style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800, color: col)),
        ],
      ),
    );
  }

  Widget _bridgePill(String name, bool ok) {
    final col = ok ? MpColors.emerald : MpColors.dim;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color: col.withValues(alpha: 0.16),
        borderRadius: BorderRadius.circular(99),
        border: Border.all(color: col.withValues(alpha: 0.4)),
      ),
      child: Text('${ok ? '✓' : '○'} $name', style: TextStyle(fontSize: 11.5, fontWeight: FontWeight.w700, color: col)),
    );
  }
}

