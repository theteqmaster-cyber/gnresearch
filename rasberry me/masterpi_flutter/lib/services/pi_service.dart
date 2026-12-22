import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;
import 'package:open_filex/open_filex.dart';
import 'package:path_provider/path_provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

class PiService extends ChangeNotifier {
  static const _prefHostKey = 'masterpi_last_host';
  static const _prefTimioCacheKey = 'masterpi_timio_cache_v1';
  static const _prefWriteCacheKey = 'wakina_write_cache_v1';
  static const _prefWriteOutboxKey = 'wakina_write_outbox_v1';
  static const _nativeChannel = MethodChannel('wakina/native');
  static const int udpPort = 45458;

  String _host = '';
  bool _connected = false;
  bool _discovering = false;
  String _discoveryStatus = 'Searching local Wi-Fi for Wakina...';
  Map<String, dynamic>? _status;
  Map<String, dynamic>? _timioCache;
  List<Map<String, dynamic>> _writeCache = [];
  List<Map<String, dynamic>> _writeOutbox = [];
  bool _flushingOutbox = false;
  String _lastSavedTimioJson = '';
  int _consecutiveFailures = 0;

  // Smooth real-time playback interpolation anchored to mpv decoder
  // Uses a dedicated ValueNotifier so 350ms ticks NEVER rebuild all 4 tabs!
  double _anchorPos = 0;
  double _anchorDur = 0;
  DateTime _anchorWall = DateTime.now();
  bool _isPlaying = false;
  bool _isBuffering = false;
  DateTime _seekLockUntil = DateTime.fromMillisecondsSinceEpoch(0);
  final ValueNotifier<double> progressTick = ValueNotifier<double>(0.0);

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
  Map<String, dynamic> get voice => Map<String, dynamic>.from((_status?['voice'] as Map?) ?? {});
  Map<String, dynamic> get writeStats => Map<String, dynamic>.from((_status?['write'] as Map?) ?? {});
  Map<String, dynamic> get piLib => Map<String, dynamic>.from((_status?['pi_library'] as Map?) ?? {});
  Map<String, dynamic> get camera => Map<String, dynamic>.from((_status?['camera'] as Map?) ?? {});
  Map<String, dynamic> get timio => Map<String, dynamic>.from(
        (_status?['timio'] as Map?) ?? _timioCache ?? {},
      );
  List<Map<String, dynamic>> get cachedWriteNotes => List<Map<String, dynamic>>.from(_writeCache);
  int get pendingOfflineDrafts => _writeOutbox.length;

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
      _lastSavedTimioJson = rawTimio;
      try {
        final decoded = jsonDecode(rawTimio);
        if (decoded is Map<String, dynamic>) _timioCache = decoded;
      } catch (_) {}
    }
    final rawWrite = prefs.getString(_prefWriteCacheKey);
    if (rawWrite != null && rawWrite.isNotEmpty) {
      try {
        final dec = jsonDecode(rawWrite);
        if (dec is List) {
          _writeCache = dec.map((e) => Map<String, dynamic>.from(e as Map)).toList();
        }
      } catch (_) {}
    }
    final rawOutbox = prefs.getString(_prefWriteOutboxKey);
    if (rawOutbox != null && rawOutbox.isNotEmpty) {
      try {
        final dec = jsonDecode(rawOutbox);
        if (dec is List) {
          _writeOutbox = dec.map((e) => Map<String, dynamic>.from(e as Map)).toList();
        }
      } catch (_) {}
    }
    notifyListeners();
    await discoverPi(forceScan: _host.isEmpty);
    _pollTimer?.cancel();
    _pollTimer = Timer.periodic(const Duration(milliseconds: 1800), (_) => _heartbeat());
    _tickTimer?.cancel();
    _tickTimer = Timer.periodic(const Duration(milliseconds: 350), (_) {
      if (_isPlaying && !_isBuffering) {
        progressTick.value = liveElapsedSec;
      }
    });
  }

  @override
  void dispose() {
    _pollTimer?.cancel();
    _tickTimer?.cancel();
    progressTick.dispose();
    _http.close();
    super.dispose();
  }

  Future<void> _saveHost(String ip) async {
    _host = ip.replaceFirst(RegExp(r'^https?://'), '').replaceAll('/', '').trim();
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_prefHostKey, _host);
  }

  Future<Map<String, dynamic>?> _probeStatus(String candidate, {Duration timeout = const Duration(milliseconds: 900)}) async {
    final clean = candidate.replaceFirst(RegExp(r'^https?://'), '').replaceAll('/', '').trim();
    if (clean.isEmpty) return null;
    try {
      final res = await _http.get(Uri.parse('http://$clean/api/status')).timeout(timeout);
      if (res.statusCode == 200) {
        final decoded = jsonDecode(res.body);
        if (decoded is Map<String, dynamic> && decoded['ok'] == true && decoded.containsKey('bt')) {
          return decoded;
        }
      }
    } catch (_) {}
    return null;
  }

  Future<bool> _probeHost(String candidate, {Duration timeout = const Duration(milliseconds: 900)}) async {
    final clean = candidate.replaceFirst(RegExp(r'^https?://'), '').replaceAll('/', '').trim();
    final decoded = await _probeStatus(clean, timeout: timeout);
    if (decoded != null) {
      await _saveHost(clean);
      _applyStatus(decoded);
      return true;
    }
    return false;
  }

  Future<bool> discoverPi({bool forceScan = false}) async {
    if (_discovering) return _connected;
    _discovering = true;
    _discoveryStatus = 'Probing saved Master Pi address...';
    notifyListeners();

    try {
      if (!forceScan && _host.isNotEmpty) {
        if (await _probeHost(_host, timeout: const Duration(milliseconds: 900))) {
          _discoveryStatus = 'Connected to $_host';
          return true;
        }
      }

      _discoveryStatus = 'Scanning Wi-Fi via UDP radar (:45458)...';
      notifyListeners();
      final udpHost = await _udpDiscover();
      if (udpHost != null && await _probeHost(udpHost, timeout: const Duration(milliseconds: 1400))) {
        _discoveryStatus = 'Found Master Pi at $_host';
        return true;
      }

      for (final quick in <String>{if (_host.isNotEmpty) _host, '192.168.10.58', 'master.local'}) {
        if (await _probeHost(quick, timeout: const Duration(milliseconds: 850))) {
          _discoveryStatus = 'Connected to $_host';
          return true;
        }
      }

      final prefixes = await _localIpv4Prefixes();
      for (final prefix in prefixes) {
        _discoveryStatus = 'Sweeping Wi-Fi subnet $prefix.x...';
        notifyListeners();
        final found = await _sweepSubnet(prefix);
        if (found != null) {
          await _saveHost(found.key);
          _applyStatus(found.value);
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

  Future<MapEntry<String, Map<String, dynamic>>?> _sweepSubnet(String prefix) async {
    const batchSize = 36;
    for (int start = 1; start <= 254; start += batchSize) {
      final end = (start + batchSize - 1).clamp(1, 254);
      MapEntry<String, Map<String, dynamic>>? hit;
      await Future.wait([
        for (int i = start; i <= end; i++)
          () async {
            if (hit != null) return;
            final ip = '$prefix.$i';
            final st = await _probeStatus(ip, timeout: const Duration(milliseconds: 420));
            if (st != null && hit == null) {
              hit = MapEntry(ip, st);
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
      final encoded = jsonEncode(map);
      if (encoded != _lastSavedTimioJson) {
        _lastSavedTimioJson = encoded;
        SharedPreferences.getInstance().then((prefs) {
          prefs.setString(_prefTimioCacheKey, encoded);
        });
      }
    }

    final m = (d['music'] as Map?) ?? {};
    _isPlaying = m['play_state'] == 'playing';
    _isBuffering = m['buffering'] == true;
    if (DateTime.now().isAfter(_seekLockUntil)) {
      _anchorPos = ((m['elapsed_sec'] as num?) ?? 0).toDouble();
      _anchorDur = ((m['duration_sec'] as num?) ?? 0).toDouble();
      _anchorWall = DateTime.now();
      progressTick.value = _anchorPos;
    }
    notifyListeners();
    if (_writeOutbox.isNotEmpty && !_flushingOutbox) {
      flushWriteOutbox();
    }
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
    if (_discovering || _host.isEmpty) return;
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

  Future<Map<String, dynamic>> postJson(
    String path, [
    Map<String, dynamic>? body,
    Duration timeout = const Duration(seconds: 15),
  ]) async {
    if (baseUrl.isEmpty) return {'ok': false, 'error': 'Master Pi not connected'};
    try {
      final res = await _http
          .post(
            Uri.parse('$baseUrl$path'),
            headers: {
              'Content-Type': 'application/json',
              'X-MasterPi-Action': '1',
            },
            body: jsonEncode(body ?? {}),
          )
          .timeout(timeout);
      final dec = jsonDecode(res.body);
      return dec is Map<String, dynamic> ? dec : {'ok': false, 'error': 'Invalid response'};
    } catch (e) {
      return {'ok': false, 'offline': true, 'error': 'Request failed ($e)'};
    }
  }

  // ---- Music API (Instant Search + 500-Song Rolling Cache + Categories + Smart Flow + Wishlist) ----
  String artUrl(String trackId) => '$baseUrl/api/music/art?id=${Uri.encodeQueryComponent(trackId)}';

  Future<Map<String, dynamic>> queryTracks({
    String q = '',
    String filter = 'all',
    String category = '',
    int limit = 50,
    int offset = 0,
  }) {
    final qs = Uri(queryParameters: {
      'q': q,
      'filter': filter,
      'category': category,
      'limit': '$limit',
      'offset': '$offset',
    }).query;
    return getJson('/api/music/tracks?$qs');
  }

  Future<Map<String, dynamic>> playTrack(String id, {List<String>? queueIds, String? category}) async {
    final res = await postJson('/api/music/play', {
      'id': id,
      'queue_ids': ?queueIds,
      'category': ?category,
    });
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
    progressTick.value = seconds;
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

  Future<Map<String, dynamic>> clearCategoryScope() async {
    final r = await postJson('/api/music/category_clear', {});
    await refreshStatus();
    return r;
  }

  Future<Map<String, dynamic>> toggleFavorite([String? id]) async {
    final r = await postJson('/api/music/favorite', {'id': ?id});
    await refreshStatus();
    return r;
  }

  Future<Map<String, dynamic>> pinTrack(String id) async {
    final r = await postJson('/api/music/cache/pin', {'id': id});
    await refreshStatus();
    return r;
  }

  Future<Map<String, dynamic>> unpinTrack(String id) async {
    final r = await postJson('/api/music/cache/unpin', {'id': id});
    await refreshStatus();
    return r;
  }

  Future<Map<String, dynamic>> clearSmartCache() async {
    final r = await postJson('/api/music/cache/clear_smart', {});
    await refreshStatus();
    return r;
  }

  Future<Map<String, dynamic>> addWishlist(String title) => postJson('/api/music/wishlist', {
        'title': title,
        'query': title,
        'source_device': 'Master Pi Android',
      });

  Future<void> setVolume(int vol) async {
    await postJson('/api/audio/volume', {'volume': vol});
    await refreshStatus();
  }

  Future<void> setSink(int sinkId) async {
    await postJson('/api/audio/sink', {'sink_id': sinkId});
    await refreshStatus();
  }

  // ---- Groq Voice Assistant (Phone Mic -> Pi Groq + Live Web Search -> BT3401 / 3.5mm) ----
  Future<Map<String, dynamic>> voiceHistory() => getJson('/api/voice/history');

  Future<Map<String, dynamic>> voiceAskText(String text, {bool speak = true, String? voiceName}) async {
    final r = await postJson(
      '/api/voice/ask',
      {'text': text, 'speak': speak, 'voice': ?voiceName},
      const Duration(seconds: 45),
    );
    await refreshStatus();
    return r;
  }

  Future<Map<String, dynamic>> voiceAskAudioFile(
    String filePath, {
    bool speak = true,
    String? voiceName,
  }) async {
    if (baseUrl.isEmpty) return {'ok': false, 'error': 'Master Pi not connected'};
    try {
      final f = File(filePath);
      if (!await f.exists()) return {'ok': false, 'error': 'Audio file missing'};
      final bytes = await f.readAsBytes();
      try { await f.delete(); } catch (_) {}
      final qs = Uri(queryParameters: {
        'filename': 'mic.m4a',
        'speak': speak ? '1' : '0',
        if (voiceName != null && voiceName.isNotEmpty) 'voice': voiceName,
      }).query;
      final res = await _http
          .post(
            Uri.parse('$baseUrl/api/voice/ask?$qs'),
            headers: {
              'Content-Type': 'audio/mp4',
              'X-MasterPi-Action': '1',
            },
            body: bytes,
          )
          .timeout(const Duration(seconds: 50));
      final dec = jsonDecode(res.body);
      await refreshStatus();
      return dec is Map<String, dynamic> ? dec : {'ok': false, 'error': 'Invalid voice response'};
    } catch (e) {
      return {'ok': false, 'error': 'Voice upload failed ($e)'};
    }
  }

  Future<void> voiceStop() async {
    await postJson('/api/voice/stop');
    await refreshStatus();
  }

  Future<void> voiceClear() async {
    await postJson('/api/voice/clear');
    await refreshStatus();
  }

  Future<Map<String, dynamic>> voiceConfig({String? groqApiKey, String? voiceName}) async {
    final r = await postJson('/api/voice/config', {
      if (groqApiKey != null && groqApiKey.isNotEmpty) 'groq_api_key': groqApiKey,
      if (voiceName != null && voiceName.isNotEmpty) 'voice': voiceName,
    });
    await refreshStatus();
    return r;
  }

  // ---- QLinker / Morning Press / Pi Library / File Downloads ----
  Future<Map<String, dynamic>> qlinkerQuery(String input) => postJson('/api/ilearn/qlinker', {'input': input});
  Future<Map<String, dynamic>> morningPress() => getJson('/api/ilearn/morning_press');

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

  // ---- Cannai's mRead (Visual Cards + 5Q Quiz + Pinned Sessions + Cross-Device History) ----
  Future<Map<String, dynamic>> mreadCourses() => getJson('/api/mread/courses');
  Future<Map<String, dynamic>> mreadSessions() => getJson('/api/mread/sessions');
  Future<Map<String, dynamic>> mreadSession(String id) =>
      getJson('/api/mread/session?id=${Uri.encodeQueryComponent(id)}');
  Future<Map<String, dynamic>> mreadDeleteSession(String id) =>
      postJson('/api/mread/delete_session', {'id': id});
  Future<Map<String, dynamic>> mreadUpdateSession(String id, {int? pinned, String? title}) =>
      postJson('/api/mread/update_session', {
        'id': id,
        'pinned': ?pinned,
        'title': ?title,
      });
  Future<Map<String, dynamic>> mreadAsk({
    required String prompt,
    required String courseFilter,
    String sessionId = '',
    List<Map<String, String>> history = const [],
    String picsMode = 'auto',
  }) =>
      postJson(
        '/api/mread/ask',
        {
          'prompt': prompt,
          'course_filter': courseFilter,
          'session_id': sessionId,
          'history': history,
          'pics_mode': picsMode,
        },
        const Duration(seconds: 60),
      );

  Future<Map<String, dynamic>> mreadQuiz({
    required String courseFilter,
    String sessionId = '',
    String topic = '',
  }) =>
      postJson(
        '/api/mread/quiz',
        {
          'course_filter': courseFilter,
          'session_id': sessionId,
          'topic': topic,
        },
        const Duration(seconds: 60),
      );

  Future<Map<String, dynamic>> mreadSubmitQuiz(int attemptId, List<int> answers) =>
      postJson('/api/mread/submit_quiz', {'attempt_id': attemptId, 'answers': answers});

  String mreadPicUrl(Map img) {
    final raw = (img['url'] ?? img['local_url'] ?? '').toString();
    final m = RegExp(r'[?&]f=([^&]+)').firstMatch(raw);
    if (m != null) return '$baseUrl/api/mread/pic?f=${m.group(1)}';
    if (img['file'] != null) return '$baseUrl/api/mread/pic?f=${Uri.encodeQueryComponent(img['file'].toString())}';
    return raw.startsWith('http') ? raw : '$baseUrl$raw';
  }

  // ---- Camera (Multi-Viewer Safe + IMX500 Snapshot Gallery) ----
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

  Future<void> stopCamera({bool force = false}) async {
    try {
      await postJson('/api/camera/stop', {'force': force});
    } catch (_) {}
  }

  Future<Map<String, dynamic>> listCameraSnapshots() => getJson('/api/camera/snapshots');
  Future<Map<String, dynamic>> saveCameraSnapshot() => postJson('/api/camera/snapshot_save', {}, const Duration(seconds: 10));
  Future<Map<String, dynamic>> deleteCameraSnapshot(String name) => postJson('/api/camera/snapshot_delete', {'name': name});
  String snapshotUrl(String name) => '$baseUrl/api/camera/snapshot_file?name=${Uri.encodeQueryComponent(name)}';

  Future<String?> downloadToCache(String relativeUrl, String fileName) async {
    if (baseUrl.isEmpty) return null;
    try {
      final res = await _http.get(Uri.parse('$baseUrl$relativeUrl')).timeout(const Duration(seconds: 25));
      if (res.statusCode != 200) return null;
      final dir = await getTemporaryDirectory();
      final safe = fileName.replaceAll(RegExp(r'[^a-zA-Z0-9._-]'), '_');
      final f = File('${dir.path}/$safe');
      await f.writeAsBytes(res.bodyBytes, flush: true);
      return f.path;
    } catch (_) {
      return null;
    }
  }

  // ---- Native Android Share Sheet & File Picker (Zero Extra Plugins) ----
  Future<bool> shareLocalFile(String path, {String mime = '*/*', String title = 'Share from Wakina'}) async {
    try {
      final ok = await _nativeChannel.invokeMethod<bool>('shareFile', {
        'path': path,
        'mime': mime,
        'title': title,
      });
      return ok == true;
    } catch (_) {
      return false;
    }
  }

  Future<Map<String, dynamic>?> pickLocalFile() async {
    try {
      final res = await _nativeChannel.invokeMethod<dynamic>('pickFile');
      if (res is Map) return Map<String, dynamic>.from(res);
    } catch (_) {}
    return null;
  }

  Future<Map<String, dynamic>> uploadPickedFileToPiLibrary(Map<String, dynamic> picked, {String course = 'Phone Upload'}) async {
    final path = (picked['path'] ?? '').toString();
    final name = (picked['name'] ?? 'upload.bin').toString();
    final ext = (picked['ext'] ?? 'bin').toString();
    if (path.isEmpty) return {'ok': false, 'error': 'Missing file path'};
    try {
      final f = File(path);
      final bytes = await f.readAsBytes();
      final b64 = base64Encode(bytes);
      final title = name.contains('.') ? name.substring(0, name.lastIndexOf('.')) : name;
      final res = await postJson(
        '/api/pi_library/import',
        {
          'title': title,
          'file_name': name,
          'extension': ext,
          'course': course,
          'source': 'wakina_mobile',
          'category': ['jpg', 'jpeg', 'png', 'webp'].contains(ext) ? 'Images' : (ext == 'pdf' ? 'PDFs' : 'Notes'),
          'content_b64': b64,
        },
        const Duration(seconds: 45),
      );
      try { await f.delete(); } catch (_) {}
      await refreshStatus();
      return res;
    } catch (e) {
      return {'ok': false, 'error': 'Upload error: $e'};
    }
  }

  // ---- Wakina Write (Pi-First Notes + Offline Phone Draft Outbox + iLearn Sync) ----
  Future<void> _persistWriteLocal() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_prefWriteCacheKey, jsonEncode(_writeCache));
    await prefs.setString(_prefWriteOutboxKey, jsonEncode(_writeOutbox));
  }

  Future<Map<String, dynamic>> listWriteNotes({String q = '', String folder = 'all', bool pinnedOnly = false}) async {
    if (_connected && baseUrl.isNotEmpty) {
      final qs = Uri(queryParameters: {
        if (q.isNotEmpty) 'q': q,
        if (folder.isNotEmpty && folder != 'all') 'folder': folder,
        if (pinnedOnly) 'pinned': '1',
        'full': '1',
      }).query;
      final res = await getJson('/api/write/notes?$qs');
      if (res['ok'] == true && res['notes'] is List) {
        final remote = (res['notes'] as List).map((e) => Map<String, dynamic>.from(e as Map)).toList();
        if (q.isEmpty && (folder.isEmpty || folder == 'all') && !pinnedOnly) {
          _writeCache = remote;
          _persistWriteLocal();
        }
        // Merge any un-flushed offline drafts on top
        final merged = <Map<String, dynamic>>[
          ..._writeOutbox.map((d) => {...d, 'offline_draft': true, 'synced': false}),
          ...remote.where((r) => !_writeOutbox.any((o) => o['id'] == r['id'])),
        ];
        return {'ok': true, 'notes': merged, 'stats': res['stats'] ?? {}, 'offline': false};
      }
    }
    // Offline fallback: serve local phone cache + pending drafts!
    final ql = q.toLowerCase();
    final combined = <Map<String, dynamic>>[
      ..._writeOutbox.map((d) => {...d, 'offline_draft': true, 'synced': false}),
      ..._writeCache.where((r) => !_writeOutbox.any((o) => o['id'] == r['id'])),
    ].where((n) {
      if (pinnedOnly && n['pinned'] != true) return false;
      if (folder.isNotEmpty && folder != 'all' && (n['folder'] ?? 'Inbox').toString().toLowerCase() != folder.toLowerCase()) {
        return false;
      }
      if (ql.isNotEmpty) {
        final hay = '${n['title'] ?? ''} ${n['content'] ?? ''} ${n['folder'] ?? ''}'.toLowerCase();
        if (!hay.contains(ql)) return false;
      }
      return true;
    }).toList();
    return {'ok': true, 'notes': combined, 'stats': writeStats, 'offline': true};
  }

  Future<Map<String, dynamic>> getWriteNote(String id) async {
    final draft = _writeOutbox.where((d) => d['id'] == id).firstOrNull;
    if (draft != null) return {'ok': true, 'note': {...draft, 'offline_draft': true}};
    if (_connected && baseUrl.isNotEmpty) {
      final res = await getJson('/api/write/note?id=${Uri.encodeQueryComponent(id)}');
      if (res['ok'] == true) return res;
    }
    final cached = _writeCache.where((n) => n['id'] == id).firstOrNull;
    if (cached != null) return {'ok': true, 'note': cached, 'offline': true};
    return {'ok': false, 'error': 'Note unavailable offline'};
  }

  Future<Map<String, dynamic>> saveWriteNote(Map<String, dynamic> payload) async {
    final cleanPayload = Map<String, dynamic>.from(payload);
    cleanPayload['source_device'] ??= 'Wakina Android';

    if (_connected && baseUrl.isNotEmpty) {
      final res = await postJson('/api/write/save', cleanPayload, const Duration(seconds: 8));
      if (res['ok'] == true && res['note'] is Map) {
        final saved = Map<String, dynamic>.from(res['note'] as Map);
        _writeOutbox.removeWhere((d) => d['id'] == saved['id'] || d['id'] == cleanPayload['id']);
        _writeCache.removeWhere((n) => n['id'] == saved['id']);
        _writeCache.insert(0, saved);
        await _persistWriteLocal();
        refreshStatus();
        return res;
      }
    }

    // Offline draft save on phone — will auto-flush to Wakina Pi on Wi-Fi reconnect!
    final nowIso = DateTime.now().toIso8601String();
    final id = (cleanPayload['id']?.toString().isNotEmpty == true)
        ? cleanPayload['id'].toString()
        : 'mob-${DateTime.now().millisecondsSinceEpoch}';
    final content = (cleanPayload['content'] ?? '').toString();
    final draft = <String, dynamic>{
      'id': id,
      'title': (cleanPayload['title']?.toString().trim().isNotEmpty == true) ? cleanPayload['title'].toString().trim() : 'Untitled Note',
      'folder': (cleanPayload['folder']?.toString().trim().isNotEmpty == true) ? cleanPayload['folder'].toString().trim() : 'Inbox',
      'color': (cleanPayload['color'] ?? 'cyan').toString(),
      'content': content,
      'preview': content.replaceAll(RegExp(r'\s+'), ' ').trim().substring(0, content.replaceAll(RegExp(r'\s+'), ' ').trim().length.clamp(0, 160)),
      'tags': cleanPayload['tags'] ?? [],
      'pinned': cleanPayload['pinned'] == true,
      'version': ((cleanPayload['base_version'] as num?)?.toInt() ?? 0) + 1,
      'updated_at': nowIso,
      'synced': false,
      'offline_draft': true,
      'source_device': 'Wakina Android (Offline)',
    };
    _writeOutbox.removeWhere((d) => d['id'] == id);
    _writeOutbox.insert(0, draft);
    await _persistWriteLocal();
    notifyListeners();
    return {'ok': true, 'note': draft, 'offline_draft': true, 'save_ms': 2};
  }

  Future<Map<String, dynamic>> pinWriteNote(String id) async {
    final res = await postJson('/api/write/pin', {'id': id});
    if (res['ok'] == true) refreshStatus();
    return res;
  }

  Future<Map<String, dynamic>> deleteWriteNote(String id) async {
    _writeOutbox.removeWhere((d) => d['id'] == id);
    _writeCache.removeWhere((n) => n['id'] == id);
    await _persistWriteLocal();
    if (_connected && baseUrl.isNotEmpty) {
      final res = await postJson('/api/write/delete', {'id': id});
      refreshStatus();
      return res;
    }
    notifyListeners();
    return {'ok': true, 'deleted_id': id};
  }

  Future<Map<String, dynamic>> syncWriteNow({bool forceAll = true}) async {
    await flushWriteOutbox();
    final res = await postJson('/api/write/sync', {'force_all': forceAll}, const Duration(seconds: 12));
    await refreshStatus();
    return res;
  }

  Future<void> flushWriteOutbox() async {
    if (_flushingOutbox || !_connected || baseUrl.isEmpty || _writeOutbox.isEmpty) return;
    _flushingOutbox = true;
    try {
      final queue = List<Map<String, dynamic>>.from(_writeOutbox);
      for (final draft in queue) {
        final res = await postJson('/api/write/save', draft, const Duration(seconds: 8));
        if (res['ok'] == true && res['note'] is Map) {
          final saved = Map<String, dynamic>.from(res['note'] as Map);
          _writeOutbox.removeWhere((d) => d['id'] == draft['id']);
          _writeCache.removeWhere((n) => n['id'] == saved['id']);
          _writeCache.insert(0, saved);
        }
      }
      await _persistWriteLocal();
      notifyListeners();
    } finally {
      _flushingOutbox = false;
    }
  }
}
