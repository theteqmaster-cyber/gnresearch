import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../core/app_icons.dart';
import '../core/theme.dart';
import '../models/atrey_agent.dart';
import 'glass_container.dart';
import 'icon_first_button.dart';

class AtreyCardWidget extends StatefulWidget {
  final AtreyCard card;
  final VoidCallback onPinToDoc;
  final Function([String? subQuestion]) onDigDeeper;
  final bool isDiggingDeeper;

  const AtreyCardWidget({
    super.key,
    required this.card,
    required this.onPinToDoc,
    required this.onDigDeeper,
    this.isDiggingDeeper = false,
  });

  @override
  State<AtreyCardWidget> createState() => _AtreyCardWidgetState();
}

class _AtreyCardWidgetState extends State<AtreyCardWidget> {
  @override
  Widget build(BuildContext context) {
    final card = widget.card;
    final hasDetailed = card.detailedContent.trim().isNotEmpty;

    return GlassContainer(
      margin: const EdgeInsets.only(bottom: 16.0),
      borderRadius: AppTheme.radiusCard,
      backgroundColor: Colors.white.withValues(alpha: 0.88),
      padding: const EdgeInsets.all(20.0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Top Row: Goal Pill & Tag + Pin / Copy / Toggle actions
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Row(
                children: [
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                    decoration: BoxDecoration(
                      color: AppTheme.accentSlate,
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Text(
                      'GOAL 0${card.goalNumber}',
                      style: const TextStyle(
                        color: Colors.white,
                        fontSize: 10,
                        fontWeight: FontWeight.w700,
                        letterSpacing: 0.8,
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                    decoration: BoxDecoration(
                      color: AppTheme.accentPillBg,
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Text(
                      card.tag,
                      style: const TextStyle(
                        color: AppTheme.textSecondary,
                        fontSize: 10,
                        fontWeight: FontWeight.w600,
                        letterSpacing: 0.5,
                      ),
                    ),
                  ),
                  if (hasDetailed) ...[
                    const SizedBox(width: 8),
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 3),
                      decoration: BoxDecoration(
                        color: AppTheme.accentStatusActive.withValues(alpha: 0.12),
                        borderRadius: BorderRadius.circular(5),
                      ),
                      child: const Text(
                        'DEEP DIVE READY',
                        style: TextStyle(
                          color: AppTheme.accentStatusActive,
                          fontSize: 9,
                          fontWeight: FontWeight.w700,
                          letterSpacing: 0.4,
                        ),
                      ),
                    ),
                  ],
                ],
              ),
              Row(
                children: [
                  IconFirstButton(
                    icon: card.isPinned ? AppIcons.bookmarkFilled : AppIcons.bookmark,
                    tooltip: card.isPinned ? 'Pinned to Document (Click to unpin)' : 'Pin Card to Document Canvas',
                    isActive: card.isPinned,
                    size: 32,
                    iconSize: 16,
                    onTap: widget.onPinToDoc,
                  ),
                  const SizedBox(width: 4),
                  IconFirstButton(
                    icon: AppIcons.copy,
                    tooltip: 'Copy Card Text',
                    size: 32,
                    iconSize: 16,
                    onTap: () {
                      final text = hasDetailed
                          ? '${card.headline}\n\n${card.summary}\n\nIn-Depth Analysis:\n${card.detailedContent}'
                          : '${card.headline}\n\n${card.summary}';
                      Clipboard.setData(ClipboardData(text: text));
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(
                          content: Text('Copied card to clipboard.'),
                          duration: Duration(seconds: 1),
                          behavior: SnackBarBehavior.floating,
                        ),
                      );
                    },
                  ),
                  if (hasDetailed) ...[
                    const SizedBox(width: 4),
                    IconFirstButton(
                      icon: card.isExpanded ? AppIcons.chevronUp : AppIcons.chevronDown,
                      tooltip: card.isExpanded ? 'Collapse Deep Dive' : 'Expand Deep Dive',
                      size: 32,
                      iconSize: 16,
                      onTap: () => setState(() => card.isExpanded = !card.isExpanded),
                    ),
                  ],
                ],
              ),
            ],
          ),

          const SizedBox(height: 14),

          // Headline
          Text(
            card.headline,
            style: const TextStyle(
              color: AppTheme.textPrimary,
              fontSize: 16,
              fontWeight: FontWeight.w700,
              letterSpacing: -0.2,
              height: 1.3,
            ),
          ),

          const SizedBox(height: 10),

          // Substantive Digest (150-220 words)
          Text(
            card.summary,
            style: const TextStyle(
              color: AppTheme.textPrimary,
              fontSize: 13.5,
              height: 1.6,
            ),
          ),

          const SizedBox(height: 16),

          // --- DEEP DIVE SECTION ---
          if (widget.isDiggingDeeper)
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
              decoration: BoxDecoration(
                color: AppTheme.ceramicBackground,
                borderRadius: BorderRadius.circular(10),
                border: Border.all(color: AppTheme.ceramicBorder),
              ),
              child: const Row(
                children: [
                  SizedBox(
                    width: 14,
                    height: 14,
                    child: CircularProgressIndicator(strokeWidth: 2, color: AppTheme.accentSlate),
                  ),
                  SizedBox(width: 12),
                  Text(
                    'Atrey is querying Groq LPU for in-depth analysis...',
                    style: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w500,
                      color: AppTheme.textSecondary,
                    ),
                  ),
                ],
              ),
            )
          else if (!hasDetailed) ...[
            // Dig Deeper Action & Suggested Sub-Angles
            Wrap(
              spacing: 8,
              runSpacing: 8,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                // Primary Dig Deeper Trigger Button
                ElevatedButton.icon(
                  onPressed: () => widget.onDigDeeper(),
                  style: ElevatedButton.styleFrom(
                    backgroundColor: Colors.white,
                    foregroundColor: AppTheme.accentSlate,
                    elevation: 0,
                    side: const BorderSide(color: AppTheme.glassBorderDark),
                    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
                  ),
                  icon: const Icon(AppIcons.digDeeper, size: 14),
                  label: const Text(
                    'Dig Deeper',
                    style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600),
                  ),
                ),

                // Specific suggested prompt chips
                ...card.deepDivePrompts.map((prompt) => InkWell(
                      onTap: () => widget.onDigDeeper(prompt),
                      borderRadius: BorderRadius.circular(8),
                      child: Container(
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
                        decoration: BoxDecoration(
                          color: AppTheme.ceramicBackground,
                          borderRadius: BorderRadius.circular(8),
                          border: Border.all(color: AppTheme.ceramicBorder),
                        ),
                        child: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            const Icon(AppIcons.arrowRight, size: 11, color: AppTheme.textMuted),
                            const SizedBox(width: 6),
                            ConstrainedBox(
                              constraints: const BoxConstraints(maxWidth: 320),
                              child: Text(
                                prompt,
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                                style: const TextStyle(
                                  fontSize: 11.5,
                                  color: AppTheme.textSecondary,
                                  fontWeight: FontWeight.w500,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                    )),
              ],
            ),
          ] else ...[
            // Deep Dive is Filled: Accordion Space-Saving Container
            Container(
              decoration: BoxDecoration(
                color: AppTheme.ceramicBackground.withValues(alpha: 0.9),
                borderRadius: BorderRadius.circular(10),
                border: Border.all(color: AppTheme.ceramicBorder),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  // Accordion Header Bar (Clickable to expand / collapse)
                  InkWell(
                    onTap: () => setState(() => card.isExpanded = !card.isExpanded),
                    borderRadius: BorderRadius.circular(10),
                    child: Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 11),
                      child: Row(
                        children: [
                          const Icon(AppIcons.digDeeper, size: 14, color: AppTheme.accentSlate),
                          const SizedBox(width: 8),
                          const Text(
                            'In-Depth Analysis & Evidence',
                            style: TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.w700,
                              color: AppTheme.textPrimary,
                            ),
                          ),
                          const Spacer(),
                          Text(
                            card.isExpanded ? 'Collapse ▲' : 'Expand ▼',
                            style: const TextStyle(
                              fontSize: 11,
                              fontWeight: FontWeight.w600,
                              color: AppTheme.accentSlate,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),

                  // In-depth details (collapsible)
                  if (card.isExpanded) ...[
                    const Divider(height: 1, color: AppTheme.ceramicBorder),
                    Padding(
                      padding: const EdgeInsets.all(14.0),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          _buildFormattedContent(card.detailedContent),
                          const SizedBox(height: 12),
                          Row(
                            mainAxisAlignment: MainAxisAlignment.end,
                            children: [
                              TextButton.icon(
                                onPressed: widget.onPinToDoc,
                                icon: Icon(
                                  card.isPinned ? AppIcons.bookmarkFilled : AppIcons.bookmark,
                                  size: 13,
                                  color: AppTheme.accentSlate,
                                ),
                                label: Text(
                                  card.isPinned ? 'Pinned in Document' : 'Pin to Document Canvas',
                                  style: const TextStyle(fontSize: 11.5, fontWeight: FontWeight.w600, color: AppTheme.accentSlate),
                                ),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildFormattedContent(String content) {
    final lines = content.split('\n').where((l) => l.trim().isNotEmpty).toList();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: lines.map((line) {
        final trimmed = line.trim();
        final isBullet = trimmed.startsWith('•') || trimmed.startsWith('-') || trimmed.startsWith('*');
        final displayText = isBullet ? trimmed.substring(1).trim() : trimmed;

        return Padding(
          padding: const EdgeInsets.only(bottom: 6.0),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              if (isBullet)
                Container(
                  margin: const EdgeInsets.only(top: 6, right: 8),
                  width: 5,
                  height: 5,
                  decoration: const BoxDecoration(
                    color: AppTheme.accentSlate,
                    shape: BoxShape.circle,
                  ),
                ),
              Expanded(
                child: Text(
                  displayText,
                  style: TextStyle(
                    fontSize: 13,
                    height: 1.55,
                    color: AppTheme.textPrimary,
                    fontWeight: isBullet ? FontWeight.w400 : FontWeight.w500,
                  ),
                ),
              ),
            ],
          ),
        );
      }).toList(),
    );
  }
}
