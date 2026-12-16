import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:open_filex/open_filex.dart';
import 'package:path_provider/path_provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

class PiService extends ChangeNotifier {
  static const _prefHostKey = 'masterpi_last_host';
  static const _prefTimioCacheKey = 'masterpi_timio_cache_v1';
  static const int udpPort = 45458;

  String _host = '';
  bool _connected = false;
  bool _discovering = false;
  String _discoveryStatus = 'Searching local Wi-Fi for Master Pi...';
  Map<String, dynamic>? _status;
  Map<String, dynamic>? _timioCache;
  int _consecutiveFailures = 0;

  // Smooth real-time playback interpolation anchored to mpv decoder
  double _anchorPos = 0;
  double _anchorDur = 0;
  DateTime _anchorWall = DateTime.now();
  bool _isPlaying = false;
  bool _isBuffering = false;
  DateTime _seekLockUntil = DateTime.fromMillisecondsSinceEpoch(0);

  Timer? _pollTimer;
  Timer? _tickTimer;
  final http.Client _http = http.Client();

  String get host => _host;
  String get baseUrl => _host.isEmpty ? '' : (_host.startsWith('http') ? _host : 'http://$_host');
  bool get connected => _connected;
  bool get discovering => _discovering;
  String get discoveryStatus => _discoveryStatus;
  Map<String, dynamic>? get status => _status;

  Map<String, dynamic> get sys => Map<String, dynamic>.from((_status?['system'] as Map?) ?? {});
  Map<String, dynamic> get bt => Map<String, dynamic>.from((_status?['bt'] as Map?) ?? {});
  Map<String, dynamic> get audio => Map<String, dynamic>.from((_status?['audio'] as Map?) ?? {});
  Map<String, dynamic> get gateway => Map<String, dynamic>.from((_status?['gateway'] as Map?) ?? {});
  Map<String, dynamic> get music => Map<String, dynamic>.from((_status?['music'] as Map?) ?? {});
  Map<String, dynamic> get piLib => Map<String, dynamic>.from((_status?['pi_library'] as Map?) ?? {});
  Map<String, dynamic> get camera => Map<String, dynamic>.from((_status?['camera'] as Map?) ?? {});
  Map<String, dynamic> get timio => Map<String, dynamic>.from(
        (_status?['timio'] as Map?) ?? _timioCache ?? {},
      );

  double get liveElapsedSec {
    double cur = _anchorPos;
    if (_isPlaying && !_isBuffering && _anchorDur > 0) {
      final delta = DateTime.now().difference(_anchorWall).inMilliseconds / 1000.0;
      cur = (cur + delta).clamp(0.0, _anchorDur);
    }
    return cur;
  }

  double get liveDurationSec => _anchorDur;
  bool get isPlaying => _isPlaying;
  bool get isBuffering => _isBuffering;

  Future<void> init() async {
    final prefs = await SharedPreferences.getInstance();
    _host = prefs.getString(_prefHostKey) ?? '';
    final rawTimio = prefs.getString(_prefTimioCacheKey);
    if (rawTimio != null && rawTimio.isNotEmpty) {
      try {
        final decoded = jsonDecode(rawTimio);
        if (decoded is Map<String, dynamic>) _timioCache = decoded;
      } catch (_) {}
    }
    await discoverPi(forceScan: _host.isEmpty);
    _pollTimer?.cancel();
    _pollTimer = Timer.periodic(const Duration(milliseconds: 1800), (_) => _heartbeat());
    _tickTimer?.cancel();
    _tickTimer = Timer.periodic(const Duration(milliseconds: 350), (_) {
      if (_isPlaying && !_isBuffering) notifyListeners();
    });
  }

  @override
  void dispose() {
    _pollTimer?.cancel();
    _tickTimer?.cancel();
    _http.close();
    super.dispose();
  }

  Future<void> _saveHost(String ip) async {
    _host = ip.replaceFirst(RegExp(r'^https?://'), '').replaceAll('/', '').trim();
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_prefHostKey, _host);
  }

  Future<bool> _probeHost(String candidate, {Duration timeout = const Duration(milliseconds: 900)}) async {
    final clean = candidate.replaceFirst(RegExp(r'^https?://'), '').replaceAll('/', '').trim();
    if (clean.isEmpty) return false;
    try {
      final res = await _http.get(Uri.parse('http://$clean/api/status')).timeout(timeout);
      if (res.statusCode == 200) {
        final decoded = jsonDecode(res.body);
        if (decoded is Map<String, dynamic> && decoded['ok'] == true && decoded.containsKey('bt')) {
          await _saveHost(clean);
          _applyStatus(decoded);
          return true;
        }
      }
    } catch (_) {}
    return false;
  }

  /// 3-Tier Ultra-Resilient Master Pi Discovery:
  ///   1) Fast cached IP probe
  ///   2) Active UDP :45458 broadcast radar across all local Wi-Fi subnets + 255.255.255.255
  ///   3) Parallel /24 LAN subnet HTTP sweep fallback (works even if router blocks UDP broadcast!)
  Future<bool> discoverPi({bool forceScan = false}) async {
    if (_discovering) return _connected;
    _discovering = true;
    _discoveryStatus = 'Probing saved Master Pi address...';
    notifyListeners();

    try {
      // Tier 1: Fast probe last known IP (or common default)
      if (!forceScan && _host.isNotEmpty) {
        if (await _probeHost(_host, timeout: const Duration(milliseconds: 900))) {
          _discoveryStatus = 'Connected to $_host';
          return true;
        }
      }

      // Tier 2: UDP :45458 Broadcast Radar
      _discoveryStatus = 'Scanning Wi-Fi via UDP radar (:45458)...';
      notifyListeners();
      final udpHost = await _udpDiscover();
      if (udpHost != null && await _probeHost(udpHost, timeout: const Duration(milliseconds: 1400))) {
        _discoveryStatus = 'Found Master Pi at $_host';
        return true;
      }

      // Quick fallback probe of last known IP & master.local before full subnet sweep
      for (final quick in <String>{if (_host.isNotEmpty) _host, '192.168.10.58', 'master.local'}) {
        if (await _probeHost(quick, timeout: const Duration(milliseconds: 850))) {
          _discoveryStatus = 'Connected to $_host';
          return true;
        }
      }

      // Tier 3: Parallel /24 Subnet Sweep across phone's active Wi-Fi prefix
      final prefixes = await _localIpv4Prefixes();
      for (final prefix in prefixes) {
        _discoveryStatus = 'Sweeping Wi-Fi subnet $prefix.x...';
        notifyListeners();
        final found = await _sweepSubnet(prefix);
        if (found != null) {
          _discoveryStatus = 'Discovered Master Pi at $_host';
          return true;
        }
      }

      _connected = false;
      _discoveryStatus = 'Master Pi not found on this Wi-Fi. Tap Re-Scan or enter IP manually.';
      return false;
    } finally {
      _discovering = false;
      notifyListeners();
    }
  }

  Future<String?> _udpDiscover() async {
    RawDatagramSocket? sock;
    try {
      sock = await RawDatagramSocket.bind(InternetAddress.anyIPv4, 0);
      sock.broadcastEnabled = true;

      final targets = <String>{'255.255.255.255'};
      for (final p in await _localIpv4Prefixes()) {
        targets.add('$p.255');
      }

      final completer = Completer<String?>();
      final sub = sock.listen((event) {
        if (event == RawSocketEvent.read) {
          final dg = sock?.receive();
          if (dg == null) return;
          try {
            final msg = utf8.decode(dg.data, allowMalformed: true);
            final decoded = jsonDecode(msg);
            if (decoded is Map && decoded['ok'] == true && decoded['lan_ip'] != null) {
              if (!completer.isCompleted) {
                completer.complete(decoded['lan_ip'].toString());
              }
            }
          } catch (_) {}
        }
      });

      final payload = utf8.encode('MASTERPI_DISCOVER_V1');
      for (int pulse = 0; pulse < 2; pulse++) {
        for (final t in targets) {
          try {
            sock.send(payload, InternetAddress(t), udpPort);
          } catch (_) {}
        }
        await Future.delayed(const Duration(milliseconds: 450));
        if (completer.isCompleted) break;
      }

      final result = await completer.future.timeout(
        const Duration(milliseconds: 900),
        onTimeout: () => null,
      );
      await sub.cancel();
      return result;
    } catch (_) {
      return null;
    } finally {
      sock?.close();
    }
  }

  Future<List<String>> _localIpv4Prefixes() async {
    final out = <String>[];
    try {
      final ifaces = await NetworkInterface.list(type: InternetAddressType.IPv4, includeLoopback: false);
      for (final iface in ifaces) {
        final n = iface.name.toLowerCase();
        if (n.contains('rmnet') || n.contains('tun') || n.contains('ccmni') || n.contains('dummy')) continue;
        for (final addr in iface.addresses) {
          final parts = addr.address.split('.');
          if (parts.length == 4 && (parts[0] == '192' || parts[0] == '10' || parts[0] == '172')) {
            final pref = '${parts[0]}.${parts[1]}.${parts[2]}';
            if (!out.contains(pref)) out.add(pref);
          }
        }
      }
    } catch (_) {}
    return out;
  }

  Future<String?> _sweepSubnet(String prefix) async {
    const batchSize = 36;
    for (int start = 1; start <= 254; start += batchSize) {
      final end = (start + batchSize - 1).clamp(1, 254);
      String? hit;
      await Future.wait([
        for (int i = start; i <= end; i++)
          () async {
            if (hit != null) return;
            final ip = '$prefix.$i';
            if (await _probeHost(ip, timeout: const Duration(milliseconds: 420))) {
              hit = ip;
            }
          }(),
      ]);
      if (hit != null) return hit;
    }
    return null;
  }

  Future<bool> connectManual(String ip) async {
    final clean = ip.replaceFirst(RegExp(r'^https?://'), '').replaceAll('/', '').trim();
    if (clean.isEmpty) return false;
    _discoveryStatus = 'Connecting to $clean...';
    notifyListeners();
    final ok = await _probeHost(clean, timeout: const Duration(seconds: 3));
    _discoveryStatus = ok ? 'Connected to $_host' : 'Could not reach Master Pi at $clean';
    notifyListeners();
    return ok;
  }

  void _applyStatus(Map<String, dynamic> d) {
    _status = d;
    _connected = true;
    _consecutiveFailures = 0;

    final rawTimio = d['timio'];
    if (rawTimio is Map) {
      final map = Map<String, dynamic>.from(rawTimio);
      _timioCache = map;
      SharedPreferences.getInstance().then((prefs) {
        prefs.setString(_prefTimioCacheKey, jsonEncode(map));
      });
    }

    final m = (d['music'] as Map?) ?? {};
    _isPlaying = m['play_state'] == 'playing';
    _isBuffering = m['buffering'] == true;
    if (DateTime.now().isAfter(_seekLockUntil)) {
      _anchorPos = ((m['elapsed_sec'] as num?) ?? 0).toDouble();
      _anchorDur = ((m['duration_sec'] as num?) ?? 0).toDouble();
      _anchorWall = DateTime.now();
    }
    notifyListeners();
  }

  Future<void> refreshStatus() async {
    if (_host.isEmpty) return;
    try {
      final res = await _http.get(Uri.parse('$baseUrl/api/status')).timeout(const Duration(seconds: 3));
      if (res.statusCode == 200) {
        final d = jsonDecode(res.body);
        if (d is Map<String, dynamic> && d['ok'] == true) {
          _applyStatus(d);
          return;
        }
      }
    } catch (_) {}
    _consecutiveFailures++;
    if (_consecutiveFailures >= 3 && _connected) {
      _connected = false;
      _discoveryStatus = 'Connection lost — auto-reconnecting...';
      notifyListeners();
    }
    if (_consecutiveFailures >= 5 && !_discovering) {
      _consecutiveFailures = 0;
      discoverPi(forceScan: true);
    }
  }

  Future<void> _heartbeat() async {
    if (_discovering) return;
    if (_host.isEmpty) return;
    await refreshStatus();
  }

  // ---- Generic JSON Helpers ----
  Future<Map<String, dynamic>> getJson(String path, {Duration timeout = const Duration(seconds: 10)}) async {
    if (baseUrl.isEmpty) return {'ok': false, 'error': 'Master Pi not connected'};
    try {
      final res = await _http.get(Uri.parse('$baseUrl$path')).timeout(timeout);
      final dec = jsonDecode(res.body);
      return dec is Map<String, dynamic> ? dec : {'ok': false, 'error': 'Invalid server response'};
    } catch (e) {
      return {'ok': false, 'offline': true, 'error': 'Master Pi unreachable ($e)'};
    }
  }

  Future<Map<String, dynamic>> postJson(String path, [Map<String, dynamic>? body, Duration timeout = const Duration(seconds: 15)]) async {
    if (baseUrl.isEmpty) return {'ok': false, 'error': 'Master Pi not connected'};
    try {
      final res = await _http
          .post(
            Uri.parse('$baseUrl$path'),
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode(body ?? {}),
          )
          .timeout(timeout);
      final dec = jsonDecode(res.body);
      return dec is Map<String, dynamic> ? dec : {'ok': false, 'error': 'Invalid response'};
    } catch (e) {
      return {'ok': false, 'offline': true, 'error': 'Request failed ($e)'};
    }
  }

  // ---- Music API ----
  String artUrl(String trackId) => '$baseUrl/api/music/art?id=${Uri.encodeQueryComponent(trackId)}';

  Future<Map<String, dynamic>> queryTracks({String q = '', String filter = 'all', int limit = 50, int offset = 0}) {
    final qs = Uri(queryParameters: {
      'q': q,
      'filter': filter,
      'limit': '$limit',
      'offset': '$offset',
    }).query;
    return getJson('/api/music/tracks?$qs');
  }

  Future<Map<String, dynamic>> playTrack(String id, {List<String>? queueIds}) async {
    final res = await postJson('/api/music/play', {'id': id, 'queue_ids': ?queueIds});
    await refreshStatus();
    return res;
  }

  Future<Map<String, dynamic>> musicCmd(String cmd) async {
    final res = await postJson('/api/music/control', {'cmd': cmd});
    await refreshStatus();
    return res;
  }

  Future<void> seekMusic(double seconds) async {
    _anchorPos = seconds;
    _anchorWall = DateTime.now();
    _seekLockUntil = DateTime.now().add(const Duration(milliseconds: 1100));
    notifyListeners();
    await postJson('/api/music/seek', {'seconds': seconds});
    Future.delayed(const Duration(milliseconds: 350), refreshStatus);
  }

  Future<Map<String, dynamic>> addUpNext(String id) async {
    final r = await postJson('/api/music/up_next', {'id': id});
    await refreshStatus();
    return r;
  }

  Future<Map<String, dynamic>> clearUpNext() async {
    final r = await postJson('/api/music/up_next', {'clear': true});
    await refreshStatus();
    return r;
  }

  Future<Map<String, dynamic>> toggleFavorite([String? id]) async {
    final r = await postJson('/api/music/favorite', {'id': ?id});
    await refreshStatus();
    return r;
  }

  Future<void> setVolume(int vol) async {
    await postJson('/api/audio/volume', {'volume': vol});
    await refreshStatus();
  }

  Future<void> setSink(int sinkId) async {
    await postJson('/api/audio/sink', {'sink_id': sinkId});
    await refreshStatus();
  }

  // ---- QLinker / Pi Library / File Downloads ----
  Future<Map<String, dynamic>> qlinkerQuery(String input) => postJson('/api/ilearn/qlinker', {'input': input});

  Future<Map<String, dynamic>> importToPiLibrary(Map<String, dynamic> doc) async {
    final r = await postJson('/api/pi_library/import_from_gateway', doc, const Duration(seconds: 35));
    await refreshStatus();
    return r;
  }

  Future<String?> downloadAndOpen(String relativeUrl, String fileName) async {
    if (baseUrl.isEmpty) return 'Master Pi not connected';
    try {
      final res = await _http.get(Uri.parse('$baseUrl$relativeUrl')).timeout(const Duration(seconds: 45));
      if (res.statusCode != 200) return 'Download failed (HTTP ${res.statusCode})';
      final dir = await getExternalStorageDirectory() ?? await getApplicationDocumentsDirectory();
      final dlDir = Directory('${dir.path}/MasterPiDownloads');
      if (!await dlDir.exists()) await dlDir.create(recursive: true);
      final safeName = fileName.replaceAll(RegExp(r'[^a-zA-Z0-9._ -]'), '_');
      final f = File('${dlDir.path}/${safeName.isEmpty ? 'document.bin' : safeName}');
      await f.writeAsBytes(res.bodyBytes, flush: true);
      final openRes = await OpenFilex.open(f.path);
      if (openRes.type != ResultType.done) {
        return 'Saved to ${f.path} (${openRes.message})';
      }
      return null;
    } catch (e) {
      return 'Download error: $e';
    }
  }

  // ---- Cannai's mRead (Named Courses + Cross-Device Persistent History) ----
  Future<Map<String, dynamic>> mreadCourses() => getJson('/api/mread/courses');
  Future<Map<String, dynamic>> mreadSessions() => getJson('/api/mread/sessions');
  Future<Map<String, dynamic>> mreadSession(String id) =>
      getJson('/api/mread/session?id=${Uri.encodeQueryComponent(id)}');
  Future<Map<String, dynamic>> mreadDeleteSession(String id) =>
      postJson('/api/mread/delete_session', {'id': id});
  Future<Map<String, dynamic>> mreadAsk({
    required String prompt,
    required String courseFilter,
    String sessionId = '',
    List<Map<String, String>> history = const [],
  }) =>
      postJson(
        '/api/mread/ask',
        {
          'prompt': prompt,
          'course_filter': courseFilter,
          'session_id': sessionId,
          'history': history,
        },
        const Duration(seconds: 60),
      );

  // ---- Camera ----
  Future<Uint8List?> fetchCameraFrame() async {
    if (baseUrl.isEmpty) return null;
    try {
      final res = await _http
          .get(Uri.parse('$baseUrl/api/camera/frame?t=${DateTime.now().millisecondsSinceEpoch}'))
          .timeout(const Duration(seconds: 5));
      if (res.statusCode == 200 && res.bodyBytes.length > 500) {
        return res.bodyBytes;
      }
    } catch (_) {}
    return null;
  }

  Future<void> stopCamera() async {
    try {
      await postJson('/api/camera/stop');
    } catch (_) {}
  }
}
