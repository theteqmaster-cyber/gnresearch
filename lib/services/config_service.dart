import 'dart:convert';
import 'dart:io';
import 'package:path/path.dart' as p;
import 'vault_service.dart';

class GroqModelOption {
  final String id;
  final String label;
  final String badge;

  const GroqModelOption({
    required this.id,
    required this.label,
    required this.badge,
  });
}

/// Secure configuration service — loads GROQ_API_KEY from environment or local .env files
/// (matching mRead's zero-hardcoded-secrets pattern).
class ConfigService {
  static final ConfigService instance = ConfigService._internal();
  ConfigService._internal();

  static const List<GroqModelOption> availableModels = [
    GroqModelOption(
      id: 'qwen/qwen3.8-27b',
      label: 'Qwen 3.8 27B • Fast Structured R&D',
      badge: '27B',
    ),
    GroqModelOption(
      id: 'openai/gpt-oss-120b',
      label: 'GPT-OSS 120B • Deep Architecture Planning',
      badge: '120B',
    ),
    GroqModelOption(
      id: 'openai/gpt-oss-20b',
      label: 'GPT-OSS 20B • Instant Turbo',
      badge: '20B',
    ),
  ];

  final List<String> _groqKeys = [];
  int _activeKeyIndex = 0;
  String _groqModel = 'qwen/qwen3.8-27b';
  String _keySource = 'none';

  String get activeGroqKey {
    if (_groqKeys.isEmpty) return '';
    return _groqKeys[_activeKeyIndex % _groqKeys.length];
  }

  bool get hasGroqKey => _groqKeys.isNotEmpty;
  String get keySource => _keySource;
  String get groqModel => _groqModel;

  void setGroqModel(String modelId) {
    _groqModel = modelId;
    saveConfig();
  }

  void rotateKey() {
    if (_groqKeys.length > 1) {
      _activeKeyIndex = (_activeKeyIndex + 1) % _groqKeys.length;
    }
  }

  List<String> getFallbackModelOrder(String primaryId) {
    final ids = <String>[];
    for (final m in availableModels) {
      if (m.id == primaryId) ids.add(m.id);
    }
    for (final m in availableModels) {
      if (m.id != primaryId) ids.add(m.id);
    }
    return ids;
  }

  File get configFile =>
      File(p.join(VaultService.instance.vaultDirectory.path, 'config.json'));

  Future<void> initialize() async {
    _groqKeys.clear();
    _keySource = 'none';

    // 1. Environment variable
    final envKey = (Platform.environment['GROQ_API_KEY'] ?? '').trim();
    if (envKey.isNotEmpty) {
      _addKey(envKey, 'ENV');
    }

    // 2. Local .env files (same secure lookup order as mRead db.php)
    final home = Platform.environment['HOME'] ?? '';
    final envCandidates = [
      p.join(home, '.env'),
      p.join(home, 'Desktop', 'gnresearch', '.env'),
      '/var/www/html/okum/.env',
      '/var/www/html/mread/.env',
    ];
    for (final envPath in envCandidates) {
      final f = File(envPath);
      if (await f.exists()) {
        try {
          final lines = await f.readAsLines();
          for (final rawLine in lines) {
            final line = rawLine.trim();
            if (line.isEmpty || line.startsWith('#') || !line.contains('=')) {
              continue;
            }
            final idx = line.indexOf('=');
            final k = line.substring(0, idx).trim();
            var v = line.substring(idx + 1).trim();
            if ((v.startsWith('"') && v.endsWith('"')) ||
                (v.startsWith("'") && v.endsWith("'"))) {
              v = v.substring(1, v.length - 1).trim();
            }
            if ((k == 'GROQ_API_KEY' || k == 'GROQ_API_KEY_2') && v.isNotEmpty) {
              _addKey(v, p.basename(p.dirname(envPath)) == 'mphatic' ? '~/.env' : envPath);
            }
          }
        } catch (_) {}
      }
    }

    // 3. Vault config.json (user-entered model preference & optional fallback keys)
    final file = configFile;
    if (await file.exists()) {
      try {
        final content = await file.readAsString();
        final data = jsonDecode(content);
        if (data is Map) {
          if (data['groq_model'] != null &&
              data['groq_model'].toString().trim().isNotEmpty) {
            _groqModel = data['groq_model'].toString().trim();
          }
          if (data['groq_keys'] is List) {
            for (final k in (data['groq_keys'] as List)) {
              final s = k.toString().trim();
              if (s.isNotEmpty) _addKey(s, 'vault/config.json');
            }
          }
        }
      } catch (_) {}
    } else {
      await saveConfig();
    }
  }

  void _addKey(String key, String source) {
    if (!_groqKeys.contains(key)) {
      _groqKeys.add(key);
      if (_keySource == 'none') _keySource = source;
    }
  }

  Future<void> setCustomApiKey(String key) async {
    final trimmed = key.trim();
    if (trimmed.isEmpty) return;
    _groqKeys.remove(trimmed);
    _groqKeys.insert(0, trimmed);
    _activeKeyIndex = 0;
    _keySource = 'vault/config.json';
    await saveConfig(includeKeys: true);
  }

  Future<void> saveConfig({bool includeKeys = false}) async {
    try {
      await VaultService.instance.initializeVault();
      final data = <String, dynamic>{
        'groq_model': _groqModel,
        'app_edition': 'v2.0 Live Workspace Mirror + QLinker + mRead RAG',
        'updated_at': DateTime.now().toIso8601String(),
      };
      if (includeKeys && _groqKeys.isNotEmpty) {
        data['groq_keys'] = _groqKeys;
      }
      await configFile
          .writeAsString(const JsonEncoder.withIndent('  ').convert(data));
    } catch (_) {}
  }
}
