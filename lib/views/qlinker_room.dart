import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import '../core/app_icons.dart';
import '../core/theme.dart';
import '../models/workspace_project.dart';
import '../services/qlinker_service.dart';
import '../services/workspace_mirror_service.dart';
import '../widgets/glass_container.dart';
import '../widgets/icon_first_button.dart';

/// 0ms Offline Quick-Search & Quick-Action Bot (Inherited from Zwanane LinkerBot).
/// Operates strictly via Ulwazi-style local catalog pointers — never copies or owns files.
class QLinkerRoom extends StatefulWidget {
  final Function(WorkspaceProject) onInspectProject;
  final Function(WorkspaceProject) onAskAiAboutProject;

  const QLinkerRoom({
    super.key,
    required this.onInspectProject,
    required this.onAskAiAboutProject,
  });

  @override
  State<QLinkerRoom> createState() => _QLinkerRoomState();
}

class _QLinkerRoomState extends State<QLinkerRoom> {
  final QLinkerService _bot = QLinkerService();
  final TextEditingController _inputCtrl = TextEditingController();
  final ScrollController _scrollCtrl = ScrollController();
  final FocusNode _focusNode = FocusNode();
  final List<QLinkerMessage> _messages = [];

  @override
  void initState() {
    super.initState();
    _messages.add(_bot.createGreeting());
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) _focusNode.requestFocus();
    });
  }

  @override
  void dispose() {
    _inputCtrl.dispose();
    _scrollCtrl.dispose();
    _focusNode.dispose();
    super.dispose();
  }

  Future<void> _send(String commandOrText, {String? label}) async {
    final trimmed = commandOrText.trim();
    if (trimmed.isEmpty) return;
    _inputCtrl.clear();

    final (userMsg, botMsg) = await _bot.handleInput(trimmed, displayLabel: label);
    if (!mounted) return;
    setState(() {
      _messages.add(userMsg);
      _messages.add(botMsg);
    });
    _scrollToBottom();
  }

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollCtrl.hasClients) {
        _scrollCtrl.animateTo(
          _scrollCtrl.position.maxScrollExtent,
          duration: const Duration(milliseconds: 180),
          curve: Curves.easeOut,
        );
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(28, 16, 28, 16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Header
          Row(
            children: [
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: const [
                  Row(
                    children: [
                      Icon(AppIcons.qlinker, size: 19, color: AppTheme.accentSlate),
                      SizedBox(width: 8),
                      Text(
                        'QLinker',
                        style: TextStyle(
                          fontSize: 21,
                          fontWeight: FontWeight.w700,
                          letterSpacing: -0.4,
                          color: AppTheme.textPrimary,
                        ),
                      ),
                    ],
                  ),
                  SizedBox(height: 2),
                  Text(
                    '0 ms offline command & quick-action bot backed by Ulwazi-style local mirror catalog',
                    style: TextStyle(fontSize: 11.5, color: AppTheme.textMuted),
                  ),
                ],
              ),
              const Spacer(),
              OutlinedButton.icon(
                onPressed: () => _send('cmd:rescan', label: 'Rescan Workspace'),
                style: OutlinedButton.styleFrom(
                  foregroundColor: AppTheme.textPrimary,
                  side: const BorderSide(color: AppTheme.ceramicBorder),
                  backgroundColor: Colors.white.withValues(alpha: 0.8),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                  padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 8),
                ),
                icon: const Icon(AppIcons.refresh, size: 14),
                label: const Text('Rescan', style: TextStyle(fontSize: 11.5)),
              ),
              const SizedBox(width: 8),
              IconFirstButton(
                icon: AppIcons.rotateCcw,
                tooltip: 'Reset QLinker Session',
                size: 34,
                iconSize: 16,
                onTap: () {
                  _bot.reset();
                  setState(() {
                    _messages
                      ..clear()
                      ..add(_bot.createGreeting());
                  });
                },
              ),
            ],
          ),

          const SizedBox(height: 12),

          // Message Stream
          Expanded(
            child: GlassContainer(
              padding: const EdgeInsets.all(16),
              borderRadius: AppTheme.radiusCard,
              backgroundColor: Colors.white.withValues(alpha: 0.82),
              child: ListView.builder(
                controller: _scrollCtrl,
                itemCount: _messages.length,
                itemBuilder: (context, idx) => _buildMessageBubble(_messages[idx]),
              ),
            ),
          ),

          const SizedBox(height: 12),

          // Command Input Bar
          GlassContainer(
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
            borderRadius: 12,
            backgroundColor: Colors.white.withValues(alpha: 0.96),
            child: Row(
              children: [
                const Icon(AppIcons.search, size: 16, color: AppTheme.accentSlate),
                const SizedBox(width: 10),
                Expanded(
                  child: TextField(
                    controller: _inputCtrl,
                    focusNode: _focusNode,
                    onSubmitted: (v) => _send(v),
                    style: const TextStyle(fontSize: 13.5, color: AppTheme.textPrimary),
                    decoration: const InputDecoration(
                      hintText: 'Type any project, tech stack, keyword, or "menu" (instant offline search)...',
                      hintStyle: TextStyle(fontSize: 12.5, color: AppTheme.textMuted),
                      border: InputBorder.none,
                      isDense: true,
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                ElevatedButton(
                  onPressed: () => _send(_inputCtrl.text),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: AppTheme.accentSlate,
                    foregroundColor: Colors.white,
                    elevation: 0,
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                  ),
                  child: const Text('Run', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildMessageBubble(QLinkerMessage msg) {
    final isUser = msg.role == 'user';
    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: Column(
        crossAxisAlignment: isUser ? CrossAxisAlignment.end : CrossAxisAlignment.start,
        children: [
          Container(
            constraints: const BoxConstraints(maxWidth: 740),
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
            decoration: BoxDecoration(
              color: isUser ? AppTheme.accentSlate : AppTheme.ceramicBackground,
              borderRadius: BorderRadius.circular(11),
              border: isUser ? null : Border.all(color: AppTheme.ceramicBorder),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  msg.text,
                  style: TextStyle(
                    fontSize: 13,
                    color: isUser ? Colors.white : AppTheme.textPrimary,
                    height: 1.45,
                  ),
                ),
                const SizedBox(height: 3),
                Text(
                  DateFormat('HH:mm:ss').format(msg.timestamp),
                  style: TextStyle(
                    fontSize: 9.5,
                    color: isUser ? Colors.white60 : AppTheme.textMuted,
                  ),
                ),
              ],
            ),
          ),

          // Returned Project Action Cards
          if (msg.cards.isNotEmpty) ...[
            const SizedBox(height: 8),
            ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 760),
              child: Column(
                children: msg.cards.map(_buildResultCard).toList(),
              ),
            ),
          ],

          // Quick Action Chips
          if (msg.chips.isNotEmpty) ...[
            const SizedBox(height: 8),
            Wrap(
              spacing: 6,
              runSpacing: 6,
              children: msg.chips.map((chip) {
                return InkWell(
                  onTap: () => _send(chip.command, label: chip.label),
                  borderRadius: BorderRadius.circular(8),
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 6),
                    decoration: BoxDecoration(
                      color: Colors.white,
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(color: AppTheme.ceramicBorder),
                    ),
                    child: Text(
                      chip.label,
                      style: const TextStyle(
                        fontSize: 11.5,
                        fontWeight: FontWeight.w600,
                        color: AppTheme.accentSlate,
                      ),
                    ),
                  ),
                );
              }).toList(),
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildResultCard(QLinkerCard card) {
    final pr = card.project;
    return Padding(
      padding: const EdgeInsets.only(bottom: 7),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 10),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(10),
          border: Border.all(color: AppTheme.ceramicBorder),
        ),
        child: Row(
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Flexible(
                        child: Text(
                          pr.displayName,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            fontSize: 13,
                            fontWeight: FontWeight.w700,
                            color: AppTheme.textPrimary,
                          ),
                        ),
                      ),
                      const SizedBox(width: 8),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                        decoration: BoxDecoration(
                          color: AppTheme.accentPillBg,
                          borderRadius: BorderRadius.circular(4),
                        ),
                        child: Text(
                          card.highlightBadge,
                          style: const TextStyle(
                            fontSize: 9.5,
                            fontWeight: FontWeight.w700,
                            color: AppTheme.textSecondary,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 2),
                  Text(
                    '${pr.folderName}/  •  ${pr.category} › ${pr.subcategory}',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontSize: 10.5, color: AppTheme.textMuted),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    pr.summary,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontSize: 11.5, color: AppTheme.textSecondary),
                  ),
                ],
              ),
            ),
            const SizedBox(width: 10),
            Wrap(
              spacing: 5,
              children: [
                _cardAction('Inspect', AppIcons.mirror, () => widget.onInspectProject(pr)),
                _cardAction('Folder', AppIcons.folderOpen,
                    () => WorkspaceMirrorService.instance.openFolder(pr.dirPath)),
                _cardAction('Term', AppIcons.terminal,
                    () => WorkspaceMirrorService.instance.openInTerminal(pr.dirPath)),
                if (pr.launchCmd.isNotEmpty)
                  _cardAction('Launch', AppIcons.play,
                      () => WorkspaceMirrorService.instance.runLaunchCommand(pr),
                      accent: true),
                _cardAction('Ask AI', AppIcons.chat, () => widget.onAskAiAboutProject(pr),
                    primary: true),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _cardAction(
    String label,
    IconData icon,
    VoidCallback onTap, {
    bool primary = false,
    bool accent = false,
  }) {
    final bg = primary
        ? AppTheme.accentSlate
        : (accent ? AppTheme.accentStatusActive : AppTheme.ceramicBackground);
    final fg = (primary || accent) ? Colors.white : AppTheme.textPrimary;
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(7),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 6),
        decoration: BoxDecoration(
          color: bg,
          borderRadius: BorderRadius.circular(7),
          border: (primary || accent) ? null : Border.all(color: AppTheme.ceramicBorder),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, size: 12, color: fg),
            const SizedBox(width: 4),
            Text(
              label,
              style: TextStyle(fontSize: 10.5, fontWeight: FontWeight.w600, color: fg),
            ),
          ],
        ),
      ),
    );
  }
}

