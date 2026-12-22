import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../services/pi_service.dart';
import '../theme.dart';

class VoiceScreen extends StatefulWidget {
  final PiService pi;
  final String? initialQuery;

  const VoiceScreen({super.key, required this.pi, this.initialQuery});

  @override
  State<VoiceScreen> createState() => _VoiceScreenState();
}

class _VoiceScreenState extends State<VoiceScreen> {
  static const _micChannel = MethodChannel('masterpi/mic');
  static const _voices = ['troy', 'diana', 'hannah', 'autumn', 'austin', 'daniel'];

  final _inputCtrl = TextEditingController();
  final _scrollCtrl = ScrollController();

  List<Map<String, dynamic>> _history = [];
  bool _recording = false;
  bool _busy = false;
  bool _speakReply = true;
  String _selectedVoice = 'troy';
  double _amplitude = 0.0;
  Timer? _ampTimer;

  @override
  void initState() {
    super.initState();
    final v = widget.pi.voice['voice']?.toString();
    if (v != null && _voices.contains(v)) _selectedVoice = v;
    _loadHistory();
  }

  @override
  void dispose() {
    _ampTimer?.cancel();
    if (_recording) {
      _micChannel.invokeMethod('cancelRecording').catchError((_) => null);
    }
    _inputCtrl.dispose();
    _scrollCtrl.dispose();
    super.dispose();
  }

  void _snack(String msg) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(msg), duration: const Duration(milliseconds: 2200)),
    );
  }

  void _scrollBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollCtrl.hasClients) {
        _scrollCtrl.animateTo(
          _scrollCtrl.position.maxScrollExtent,
          duration: const Duration(milliseconds: 220),
          curve: Curves.easeOut,
        );
      }
    });
  }

  Future<void> _loadHistory() async {
    final res = await widget.pi.voiceHistory();
    if (!mounted) return;
    if (res['ok'] == true) {
      final v = (res['voice'] as Map?)?['voice']?.toString();
      setState(() {
        if (v != null && _voices.contains(v)) _selectedVoice = v;
        _history = ((res['history'] as List?) ?? [])
            .map((e) => Map<String, dynamic>.from(e as Map))
            .toList();
      });
      _scrollBottom();
    }
    if (widget.initialQuery != null && widget.initialQuery!.trim().isNotEmpty) {
      _askText(widget.initialQuery!.trim());
    }
  }

  Future<void> _startMic() async {
    if (_busy || _recording) return;
    try {
      final hasPerm = await _micChannel.invokeMethod<bool>('hasPermission') ?? false;
      final granted = hasPerm || (await _micChannel.invokeMethod<bool>('requestPermission') ?? false);
      if (!granted) {
        _snack('Microphone permission is required to talk to Wakina');
        return;
      }
      await _micChannel.invokeMethod('startRecording');
      if (!mounted) return;
      HapticFeedback.mediumImpact();
      setState(() {
        _recording = true;
        _amplitude = 0.1;
      });
      _ampTimer?.cancel();
      _ampTimer = Timer.periodic(const Duration(milliseconds: 75), (_) async {
        if (!_recording || !mounted) return;
        try {
          final a = await _micChannel.invokeMethod<double>('getAmplitude') ?? 0.0;
          if (mounted && _recording) setState(() => _amplitude = a.clamp(0.0, 1.0));
        } catch (_) {}
      });
    } catch (e) {
      _snack('Could not start mic: $e');
    }
  }

  Future<void> _stopMicAndSend() async {
    if (!_recording) return;
    _ampTimer?.cancel();
    HapticFeedback.lightImpact();
    setState(() {
      _recording = false;
      _amplitude = 0.0;
      _busy = true;
    });
    try {
      final path = await _micChannel.invokeMethod<String>('stopRecording');
      if (path == null || path.isEmpty) {
        if (mounted) setState(() => _busy = false);
        _snack('No audio recorded');
        return;
      }
      final res = await widget.pi.voiceAskAudioFile(
        path,
        speak: _speakReply,
        voiceName: _selectedVoice,
      );
      if (!mounted) return;
      setState(() {
        _busy = false;
        if (res['ok'] == true && res['history'] is List) {
          _history = (res['history'] as List)
              .map((e) => Map<String, dynamic>.from(e as Map))
              .toList();
        }
      });
      if (res['ok'] == true) {
        _scrollBottom();
        _snack(res['speaking'] == true
            ? 'Speaking on ${widget.pi.audio['active_label'] ?? 'Wakina Speaker'}'
            : 'Heard: "${res['transcript'] ?? ''}"');
      } else {
        _snack((res['error'] ?? 'Voice request failed').toString());
      }
    } catch (e) {
      if (mounted) setState(() => _busy = false);
      _snack('Mic error: $e');
    }
  }

  Future<void> _toggleMic() async {
    if (_busy) return;
    if (_recording) {
      await _stopMicAndSend();
    } else {
      await _startMic();
    }
  }

  Future<void> _saveToWakinaWrite(int idx, Map<String, dynamic> msg) async {
    HapticFeedback.lightImpact();
    final prompt = (idx > 0 && _history[idx - 1]['role'] == 'user')
        ? (_history[idx - 1]['content'] ?? 'Voice Note').toString()
        : 'Wakina Voice Note';
    final title = prompt.trim().length > 64 ? '${prompt.trim().substring(0, 64)}...' : prompt.trim();
    final r = await widget.pi.saveWriteNote({
      'title': title.isEmpty ? 'Wakina Voice Note' : title,
      'content': '> **Prompt:** $prompt\n\n${msg['content'] ?? ''}',
      'folder': 'Inbox',
      'color': 'rose',
      'tags': ['voice'],
      'source_device': 'Wakina Voice Android',
    });
    _snack(r['ok'] == true ? '✍ Saved to Wakina Write (syncing to iLearn)' : (r['error'] ?? 'Save failed').toString());
  }

  Future<void> _askText(String raw) async {
    final text = raw.trim();
    if (text.isEmpty || _busy) return;
    setState(() => _busy = true);
    final res = await widget.pi.voiceAskText(
      text,
      speak: _speakReply,
      voiceName: _selectedVoice,
    );
    if (!mounted) return;
    setState(() {
      _busy = false;
      if (res['ok'] == true && res['history'] is List) {
        _history = (res['history'] as List)
            .map((e) => Map<String, dynamic>.from(e as Map))
            .toList();
      }
    });
    if (res['ok'] == true) {
      _scrollBottom();
    } else {
      _snack((res['error'] ?? 'Voice assistant unavailable').toString());
    }
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: widget.pi,
      builder: (ctx, _) {
        final aud = widget.pi.audio;
        final vo = widget.pi.voice;
        final speaking = vo['speaking'] == true;
        final activeLabel = (aud['active_label'] ?? 'BT3401').toString();
        final sinks = ((aud['sinks'] as List?) ?? [])
            .map((e) => Map<String, dynamic>.from(e as Map))
            .toList();

        return Scaffold(
          appBar: AppBar(
            title: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('🎙 Wakina Voice'),
                Text(
                  'Output: $activeLabel • Groq + Live Web',
                  style: const TextStyle(fontSize: 11.5, color: MpColors.emerald, fontWeight: FontWeight.w600),
                ),
              ],
            ),
            actions: [
              if (speaking)
                IconButton(
                  tooltip: 'Stop Speaking',
                  onPressed: () => widget.pi.voiceStop(),
                  icon: const Icon(Icons.stop_circle_rounded, color: MpColors.rose),
                ),
              PopupMenuButton<String>(
                tooltip: 'Voice Tone',
                icon: const Icon(Icons.record_voice_over_rounded, color: MpColors.sky),
                onSelected: (v) async {
                  setState(() => _selectedVoice = v);
                  await widget.pi.voiceConfig(voiceName: v);
                  _snack('Voice set to $v');
                },
                itemBuilder: (_) => _voices
                    .map((v) => PopupMenuItem(
                          value: v,
                          child: Row(
                            children: [
                              if (v == _selectedVoice)
                                const Icon(Icons.check_rounded, size: 16, color: MpColors.emerald)
                              else
                                const SizedBox(width: 16),
                              const SizedBox(width: 8),
                              Text(v[0].toUpperCase() + v.substring(1)),
                            ],
                          ),
                        ))
                    .toList(),
              ),
              IconButton(
                tooltip: 'Clear Chat',
                onPressed: () async {
                  await widget.pi.voiceClear();
                  if (mounted) setState(() => _history.clear());
                },
                icon: const Icon(Icons.delete_sweep_outlined, color: MpColors.muted),
              ),
            ],
          ),
          body: Column(
            children: [
              // Quick Pi Speaker Switcher (BT3401 vs 3.5mm Wired Jack)
              if (sinks.isNotEmpty)
                SizedBox(
                  height: 44,
                  child: ListView(
                    scrollDirection: Axis.horizontal,
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 4),
                    children: sinks.map((s) {
                      final isDef = s['default'] == true;
                      return Padding(
                        padding: const EdgeInsets.only(right: 8),
                        child: ChoiceChip(
                          selected: isDef,
                          selectedColor: MpColors.emerald.withValues(alpha: 0.25),
                          label: Text(
                            '${isDef ? '🔊 ' : ''}${s['label'] ?? 'Sink'}',
                            style: const TextStyle(fontSize: 11.5),
                          ),
                          onSelected: (_) => widget.pi.setSink((s['id'] as num).toInt()),
                        ),
                      );
                    }).toList(),
                  ),
                ),
              const Divider(height: 1, color: MpColors.border),
              Expanded(
                child: _history.isEmpty
                    ? Center(
                        child: Padding(
                          padding: const EdgeInsets.all(28),
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Container(
                                width: 72,
                                height: 72,
                                decoration: BoxDecoration(
                                  shape: BoxShape.circle,
                                  color: MpColors.rose.withValues(alpha: 0.16),
                                  border: Border.all(color: MpColors.rose.withValues(alpha: 0.4)),
                                ),
                                child: const Icon(Icons.mic_rounded, size: 36, color: MpColors.rose),
                              ),
                              const SizedBox(height: 16),
                              const Text('Talk to Wakina', style: TextStyle(fontSize: 20, fontWeight: FontWeight.w800)),
                              const SizedBox(height: 8),
                              Text(
                                'Tap or hold the mic below to ask anything. Wakina searches the live internet when needed and responds aloud over $activeLabel — and you can save any answer to Wakina Write.',
                                textAlign: TextAlign.center,
                                style: const TextStyle(color: MpColors.muted, height: 1.5),
                              ),
                            ],
                          ),
                        ),
                      )
                    : ListView.builder(
                        controller: _scrollCtrl,
                        padding: const EdgeInsets.fromLTRB(16, 14, 16, 18),
                        itemCount: _history.length + (_busy ? 1 : 0),
                        itemBuilder: (_, i) {
                          if (i >= _history.length) {
                            return const Padding(
                              padding: EdgeInsets.symmetric(vertical: 12),
                              child: Row(
                                children: [
                                  SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)),
                                  SizedBox(width: 10),
                                  Text('Transcribing & thinking...', style: TextStyle(color: MpColors.muted)),
                                ],
                              ),
                            );
                          }
                          final m = _history[i];
                          final isUser = m['role'] == 'user';
                          if (isUser) {
                            return Align(
                              alignment: Alignment.centerRight,
                              child: Container(
                                margin: const EdgeInsets.only(bottom: 14, left: 48),
                                padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                                decoration: BoxDecoration(
                                  color: MpColors.indigo.withValues(alpha: 0.34),
                                  borderRadius: const BorderRadius.only(
                                    topLeft: Radius.circular(16),
                                    topRight: Radius.circular(16),
                                    bottomLeft: Radius.circular(16),
                                    bottomRight: Radius.circular(4),
                                  ),
                                  border: Border.all(color: MpColors.indigo.withValues(alpha: 0.45)),
                                ),
                                child: Text((m['content'] ?? '').toString(), style: const TextStyle(fontSize: 14.5)),
                              ),
                            );
                          }
                          final sources = ((m['sources'] as List?) ?? [])
                              .whereType<Map>()
                              .toList();
                          final searched = m['searched'] == true;
                          return Padding(
                            padding: const EdgeInsets.only(bottom: 18),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  children: [
                                    const Text(
                                      'WAKINA VOICE',
                                      style: TextStyle(fontSize: 10.5, fontWeight: FontWeight.w800, color: MpColors.rose, letterSpacing: 0.6),
                                    ),
                                    if (searched) ...[
                                      const SizedBox(width: 8),
                                      Container(
                                        padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 2),
                                        decoration: BoxDecoration(
                                          color: MpColors.sky.withValues(alpha: 0.16),
                                          borderRadius: BorderRadius.circular(99),
                                        ),
                                        child: const Text('🌐 Live Web', style: TextStyle(fontSize: 10, color: MpColors.sky, fontWeight: FontWeight.w700)),
                                      ),
                                    ],
                                  ],
                                ),
                                const SizedBox(height: 5),
                                Text(
                                  (m['content'] ?? '').toString(),
                                  style: const TextStyle(fontSize: 14.5, height: 1.55, color: Color(0xFFE2E8F0)),
                                ),
                                if (sources.isNotEmpty) ...[
                                  const SizedBox(height: 8),
                                  Wrap(
                                    spacing: 6,
                                    runSpacing: 6,
                                    children: sources.take(4).map((s) {
                                      return Container(
                                        padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 4),
                                        decoration: BoxDecoration(
                                          color: MpColors.sky.withValues(alpha: 0.12),
                                          borderRadius: BorderRadius.circular(99),
                                          border: Border.all(color: MpColors.sky.withValues(alpha: 0.3)),
                                        ),
                                        child: Text(
                                          '🌐 ${s['source'] ?? s['title'] ?? 'Web'}',
                                          style: const TextStyle(fontSize: 11, color: MpColors.sky, fontWeight: FontWeight.w600),
                                        ),
                                      );
                                    }).toList(),
                                  ),
                                ],
                                const SizedBox(height: 8),
                                OutlinedButton.icon(
                                  style: OutlinedButton.styleFrom(
                                    visualDensity: VisualDensity.compact,
                                    foregroundColor: MpColors.sky,
                                    side: BorderSide(color: MpColors.sky.withValues(alpha: 0.35)),
                                  ),
                                  onPressed: () => _saveToWakinaWrite(i, m),
                                  icon: const Icon(Icons.edit_note_rounded, size: 16),
                                  label: const Text('Save to Wakina Write', style: TextStyle(fontSize: 11.5)),
                                ),
                              ],
                            ),
                          );
                        },
                      ),
              ),

              // Bottom Live-Waveform Mic Orb (Tap or Hold-to-Talk) + Quick Text Bar
              Container(
                padding: const EdgeInsets.fromLTRB(14, 12, 14, 16),
                decoration: const BoxDecoration(
                  color: Color(0xFF070B13),
                  border: Border(top: BorderSide(color: MpColors.border)),
                ),
                child: SafeArea(
                  top: false,
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Row(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          GestureDetector(
                            onTap: _toggleMic,
                            onLongPressStart: (_) => _startMic(),
                            onLongPressEnd: (_) => _stopMicAndSend(),
                            child: SizedBox(
                              width: 88,
                              height: 88,
                              child: Stack(
                                alignment: Alignment.center,
                                children: [
                                  if (_recording)
                                    AnimatedContainer(
                                      duration: const Duration(milliseconds: 70),
                                      width: 72 + (_amplitude * 22),
                                      height: 72 + (_amplitude * 22),
                                      decoration: BoxDecoration(
                                        shape: BoxShape.circle,
                                        color: MpColors.rose.withValues(alpha: 0.24 + _amplitude * 0.28),
                                      ),
                                    ),
                                  AnimatedContainer(
                                    duration: const Duration(milliseconds: 120),
                                    width: _recording ? (68 + _amplitude * 8) : 68,
                                    height: _recording ? (68 + _amplitude * 8) : 68,
                                    decoration: BoxDecoration(
                                      shape: BoxShape.circle,
                                      gradient: LinearGradient(
                                        colors: _recording
                                            ? const [MpColors.rose, Color(0xFFBE123C)]
                                            : (_busy
                                                ? const [MpColors.sky, MpColors.indigo]
                                                : const [MpColors.pink, MpColors.purple, MpColors.indigo]),
                                      ),
                                      boxShadow: [
                                        BoxShadow(
                                          color: (_recording ? MpColors.rose : MpColors.purple).withValues(alpha: 0.45),
                                          blurRadius: _recording ? (20 + _amplitude * 20) : 18,
                                        ),
                                      ],
                                    ),
                                    child: Icon(
                                      _recording
                                          ? Icons.stop_rounded
                                          : (_busy ? Icons.hourglass_top_rounded : Icons.mic_rounded),
                                      size: 32,
                                      color: Colors.white,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  _recording
                                      ? 'Listening... release or tap to send'
                                      : (_busy
                                          ? 'Thinking & searching web...'
                                          : (speaking ? 'Speaking on $activeLabel...' : 'Tap or Hold mic to talk')),
                                  style: const TextStyle(fontSize: 13.5, fontWeight: FontWeight.w800),
                                ),
                                const SizedBox(height: 3),
                                Row(
                                  children: [
                                    Text(
                                      'Voice: ${_selectedVoice[0].toUpperCase()}${_selectedVoice.substring(1)}',
                                      style: const TextStyle(fontSize: 11.5, color: MpColors.muted),
                                    ),
                                    const SizedBox(width: 8),
                                    InkWell(
                                      onTap: () => setState(() => _speakReply = !_speakReply),
                                      child: Container(
                                        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                                        decoration: BoxDecoration(
                                          color: (_speakReply ? MpColors.emerald : MpColors.dim).withValues(alpha: 0.16),
                                          borderRadius: BorderRadius.circular(99),
                                        ),
                                        child: Text(
                                          _speakReply ? '🔊 Speak ON' : '🔇 Text Only',
                                          style: TextStyle(
                                            fontSize: 10.5,
                                            fontWeight: FontWeight.w700,
                                            color: _speakReply ? MpColors.emerald : MpColors.muted,
                                          ),
                                        ),
                                      ),
                                    ),
                                  ],
                                ),
                              ],
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 12),
                      Row(
                        children: [
                          Expanded(
                            child: TextField(
                              controller: _inputCtrl,
                              onSubmitted: (v) {
                                _inputCtrl.clear();
                                _askText(v);
                              },
                              decoration: const InputDecoration(hintText: 'Or type a message for Pi to speak...'),
                            ),
                          ),
                          const SizedBox(width: 8),
                          IconButton.filled(
                            style: IconButton.styleFrom(backgroundColor: MpColors.indigo),
                            onPressed: _busy
                                ? null
                                : () {
                                    final v = _inputCtrl.text;
                                    _inputCtrl.clear();
                                    _askText(v);
                                  },
                            icon: const Icon(Icons.send_rounded, color: Colors.white),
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
}
