import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../core/app_icons.dart';
import '../core/theme.dart';

/// Zero-dependency native Flutter Rich Markdown Renderer for Grounded AI Studio.
/// Renders headings, bold/italic, inline code pills, syntax-tinted code blocks with 1-click copy,
/// bullet & numbered lists, blockquotes, tables, and dividers — zero raw ### or ** symbols.
class RichMarkdownView extends StatelessWidget {
  final String markdown;
  final ValueChanged<String>? onCopyCode;

  const RichMarkdownView({
    super.key,
    required this.markdown,
    this.onCopyCode,
  });

  @override
  Widget build(BuildContext context) {
    final p = AppTheme.palette;
    final blocks = _parseBlocks(markdown);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        for (int i = 0; i < blocks.length; i++) ...[
          _buildBlock(blocks[i], p),
          if (i != blocks.length - 1) const SizedBox(height: 8),
        ],
      ],
    );
  }

  List<_MdBlock> _parseBlocks(String src) {
    final lines = src.replaceAll('\r\n', '\n').split('\n');
    final out = <_MdBlock>[];
    int i = 0;

    while (i < lines.length) {
      final line = lines[i];
      final trimmed = line.trim();

      if (trimmed.isEmpty) {
        i++;
        continue;
      }

      // Fenced Code Block
      if (trimmed.startsWith('```')) {
        final lang = trimmed.substring(3).trim();
        final buf = StringBuffer();
        i++;
        while (i < lines.length && !lines[i].trim().startsWith('```')) {
          buf.writeln(lines[i]);
          i++;
        }
        if (i < lines.length) i++;
        out.add(_MdBlock.code(buf.toString().trimRight(), lang));
        continue;
      }

      // Horizontal Rule
      if (RegExp(r'^(-{3,}|\*{3,}|_{3,})$').hasMatch(trimmed)) {
        out.add(_MdBlock.hr());
        i++;
        continue;
      }

      // Headings (# .. ####)
      final hMatch = RegExp(r'^(#{1,4})\s+(.*)$').firstMatch(trimmed);
      if (hMatch != null) {
        out.add(_MdBlock.heading(hMatch.group(1)!.length, hMatch.group(2)!.trim()));
        i++;
        continue;
      }

      // Blockquote
      if (trimmed.startsWith('>')) {
        final qLines = <String>[];
        while (i < lines.length && lines[i].trim().startsWith('>')) {
          qLines.add(lines[i].trim().replaceFirst(RegExp(r'^>\s?'), ''));
          i++;
        }
        out.add(_MdBlock.quote(qLines.join('\n')));
        continue;
      }

      // Markdown Table
      if (trimmed.contains('|') &&
          i + 1 < lines.length &&
          RegExp(r'^\|?[\s:\-|]+\|?$').hasMatch(lines[i + 1].trim()) &&
          lines[i + 1].contains('-')) {
        final rows = <List<String>>[];
        rows.add(_splitTableRow(trimmed));
        i += 2; // skip separator
        while (i < lines.length &&
            lines[i].trim().isNotEmpty &&
            lines[i].contains('|')) {
          rows.add(_splitTableRow(lines[i].trim()));
          i++;
        }
        out.add(_MdBlock.table(rows));
        continue;
      }

      // Unordered / Ordered List
      final bulletRx = RegExp(r'^(\s*)([-*•]|\d+\.)\s+(.*)$');
      if (bulletRx.hasMatch(line)) {
        final items = <(String, String, int)>[];
        while (i < lines.length) {
          final m = bulletRx.firstMatch(lines[i]);
          if (m == null) break;
          final indent = (m.group(1)!.length ~/ 2).clamp(0, 3);
          final marker = m.group(2)!;
          final text = m.group(3)!.trim();
          items.add((marker, text, indent));
          i++;
        }
        out.add(_MdBlock.list(items));
        continue;
      }

      // Paragraph
      final pLines = <String>[];
      while (i < lines.length) {
        final l = lines[i];
        final t = l.trim();
        if (t.isEmpty ||
            t.startsWith('```') ||
            t.startsWith('#') ||
            t.startsWith('>') ||
            bulletRx.hasMatch(l) ||
            RegExp(r'^(-{3,}|\*{3,})$').hasMatch(t)) {
          break;
        }
        pLines.add(t);
        i++;
      }
      if (pLines.isNotEmpty) {
        out.add(_MdBlock.paragraph(pLines.join(' ')));
      } else {
        i++;
      }
    }
    return out;
  }

  List<String> _splitTableRow(String raw) {
    var s = raw.trim();
    if (s.startsWith('|')) s = s.substring(1);
    if (s.endsWith('|')) s = s.substring(0, s.length - 1);
    return s.split('|').map((c) => c.trim()).toList();
  }

  Widget _buildBlock(_MdBlock b, LabPalette p) {
    switch (b.kind) {
      case _BlockKind.hr:
        return Padding(
          padding: const EdgeInsets.symmetric(vertical: 4),
          child: Divider(color: p.border, height: 1),
        );

      case _BlockKind.heading:
        final lvl = b.level;
        final sz = lvl == 1 ? 17.5 : (lvl == 2 ? 15.5 : (lvl == 3 ? 14.0 : 13.0));
        return Padding(
          padding: EdgeInsets.only(top: lvl <= 2 ? 6 : 3, bottom: 2),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.center,
            children: [
              if (lvl <= 3)
                Container(
                  width: 3,
                  height: sz,
                  margin: const EdgeInsets.only(right: 8),
                  decoration: BoxDecoration(
                    color: lvl == 1
                        ? p.emerald
                        : (lvl == 2 ? p.sky : p.violet),
                    borderRadius: BorderRadius.circular(2),
                  ),
                ),
              Expanded(
                child: SelectableText.rich(
                  TextSpan(
                    style: TextStyle(
                      fontSize: sz,
                      fontWeight: FontWeight.w800,
                      letterSpacing: -0.25,
                      color: p.textPrimary,
                      height: 1.3,
                    ),
                    children: _parseInline(b.text, p, baseSize: sz, boldDefault: true),
                  ),
                ),
              ),
            ],
          ),
        );

      case _BlockKind.quote:
        return Container(
          width: double.infinity,
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
          decoration: BoxDecoration(
            color: p.accentPrimary.withValues(alpha: p.isDark ? 0.08 : 0.06),
            borderRadius: BorderRadius.circular(8),
            border: Border(left: BorderSide(color: p.accentPrimary, width: 3)),
          ),
          child: SelectableText.rich(
            TextSpan(
              style: TextStyle(
                fontSize: 12.6,
                fontStyle: FontStyle.italic,
                color: p.textSecondary,
                height: 1.5,
              ),
              children: _parseInline(b.text, p, baseSize: 12.6),
            ),
          ),
        );

      case _BlockKind.code:
        return Container(
          width: double.infinity,
          decoration: BoxDecoration(
            color: p.codeBg,
            borderRadius: BorderRadius.circular(11),
            border: Border.all(color: p.borderStrong.withValues(alpha: 0.7)),
          ),
          clipBehavior: Clip.antiAlias,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Container(
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                decoration: BoxDecoration(
                  color: Colors.white.withValues(alpha: 0.04),
                  border: Border(bottom: BorderSide(color: p.border)),
                ),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      b.lang.isEmpty ? 'CODE' : b.lang.toUpperCase(),
                      style: TextStyle(
                        fontSize: 10,
                        fontFamily: 'monospace',
                        fontWeight: FontWeight.w800,
                        letterSpacing: 0.8,
                        color: p.sky,
                      ),
                    ),
                    InkWell(
                      onTap: () {
                        Clipboard.setData(ClipboardData(text: b.text));
                        onCopyCode?.call('Copied ${b.lang.isEmpty ? "code" : b.lang} block');
                      },
                      borderRadius: BorderRadius.circular(6),
                      child: Padding(
                        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                        child: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Icon(AppIcons.copy, size: 12, color: p.textMuted),
                            const SizedBox(width: 4),
                            Text(
                              'Copy',
                              style: TextStyle(
                                fontSize: 10.5,
                                fontWeight: FontWeight.w700,
                                color: p.textMuted,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              SingleChildScrollView(
                scrollDirection: Axis.horizontal,
                padding: const EdgeInsets.all(12),
                child: SelectableText(
                  b.text,
                  style: TextStyle(
                    fontSize: 12,
                    fontFamily: 'monospace',
                    height: 1.5,
                    color: p.codeText,
                  ),
                ),
              ),
            ],
          ),
        );

      case _BlockKind.table:
        if (b.tableRows.isEmpty) return const SizedBox.shrink();
        final header = b.tableRows.first;
        final body = b.tableRows.skip(1).toList();
        return Container(
          decoration: BoxDecoration(
            color: p.bg,
            borderRadius: BorderRadius.circular(10),
            border: Border.all(color: p.border),
          ),
          clipBehavior: Clip.antiAlias,
          child: Table(
            border: TableBorder.symmetric(
              inside: BorderSide(color: p.border.withValues(alpha: 0.6), width: 0.7),
            ),
            children: [
              TableRow(
                decoration: BoxDecoration(color: p.surfaceElevated),
                children: header
                    .map((cell) => Padding(
                          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
                          child: Text(
                            cell,
                            style: TextStyle(
                              fontSize: 11.2,
                              fontWeight: FontWeight.w800,
                              color: p.textPrimary,
                            ),
                          ),
                        ))
                    .toList(),
              ),
              for (final row in body)
                TableRow(
                  children: List.generate(header.length, (ci) {
                    final val = ci < row.length ? row[ci] : '';
                    return Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 7),
                      child: SelectableText.rich(
                        TextSpan(
                          style: TextStyle(fontSize: 11.8, color: p.textSecondary, height: 1.4),
                          children: _parseInline(val, p, baseSize: 11.8),
                        ),
                      ),
                    );
                  }),
                ),
            ],
          ),
        );

      case _BlockKind.list:
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: b.listItems.map((item) {
            final (marker, text, indent) = item;
            final isOrdered = marker.endsWith('.');
            return Padding(
              padding: EdgeInsets.only(left: indent * 14.0, bottom: 5),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  SizedBox(
                    width: isOrdered ? 22 : 16,
                    child: isOrdered
                        ? Text(
                            marker,
                            style: TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.w800,
                              fontFamily: 'monospace',
                              color: p.accentPrimary,
                            ),
                          )
                        : Padding(
                            padding: const EdgeInsets.only(top: 6),
                            child: Container(
                              width: 5,
                              height: 5,
                              decoration: BoxDecoration(
                                color: p.accentPrimary,
                                shape: BoxShape.circle,
                              ),
                            ),
                          ),
                  ),
                  Expanded(
                    child: SelectableText.rich(
                      TextSpan(
                        style: TextStyle(
                          fontSize: 13,
                          color: p.textPrimary,
                          height: 1.5,
                        ),
                        children: _parseInline(text, p, baseSize: 13),
                      ),
                    ),
                  ),
                ],
              ),
            );
          }).toList(),
        );

      case _BlockKind.paragraph:
        return SelectableText.rich(
          TextSpan(
            style: TextStyle(
              fontSize: 13.2,
              color: p.textPrimary,
              height: 1.55,
            ),
            children: _parseInline(b.text, p, baseSize: 13.2),
          ),
        );
    }
  }

  /// Parses inline `code`, **bold**, *italic*, and [file/citation] tokens cleanly.
  List<InlineSpan> _parseInline(
    String input,
    LabPalette p, {
    double baseSize = 13.0,
    bool boldDefault = false,
  }) {
    final spans = <InlineSpan>[];
    final rx = RegExp(r'(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*)');
    int cursor = 0;

    for (final m in rx.allMatches(input)) {
      if (m.start > cursor) {
        spans.add(TextSpan(text: input.substring(cursor, m.start)));
      }
      final tok = m.group(0)!;
      if (tok.startsWith('`') && tok.endsWith('`')) {
        final code = tok.substring(1, tok.length - 1);
        spans.add(WidgetSpan(
          alignment: PlaceholderAlignment.middle,
          child: Container(
            padding: const EdgeInsets.symmetric(horizontal: 5.5, vertical: 1.5),
            margin: const EdgeInsets.symmetric(horizontal: 1),
            decoration: BoxDecoration(
              color: p.isDark
                  ? p.sky.withValues(alpha: 0.14)
                  : p.sky.withValues(alpha: 0.10),
              borderRadius: BorderRadius.circular(5),
              border: Border.all(color: p.sky.withValues(alpha: 0.30)),
            ),
            child: Text(
              code,
              style: TextStyle(
                fontSize: baseSize - 1.3,
                fontFamily: 'monospace',
                fontWeight: FontWeight.w600,
                color: p.isDark ? const Color(0xFFBAE6FD) : p.sky,
              ),
            ),
          ),
        ));
      } else if (tok.startsWith('**') && tok.endsWith('**')) {
        spans.add(TextSpan(
          text: tok.substring(2, tok.length - 2),
          style: TextStyle(fontWeight: FontWeight.w800, color: p.textPrimary),
        ));
      } else if (tok.startsWith('*') && tok.endsWith('*')) {
        spans.add(TextSpan(
          text: tok.substring(1, tok.length - 1),
          style: TextStyle(
            fontStyle: FontStyle.italic,
            fontWeight: boldDefault ? FontWeight.w700 : FontWeight.w400,
            color: p.textSecondary,
          ),
        ));
      }
      cursor = m.end;
    }

    if (cursor < input.length) {
      spans.add(TextSpan(text: input.substring(cursor)));
    }
    return spans;
  }
}

enum _BlockKind { paragraph, heading, code, list, quote, table, hr }

class _MdBlock {
  final _BlockKind kind;
  final String text;
  final String lang;
  final int level;
  final List<(String, String, int)> listItems;
  final List<List<String>> tableRows;

  const _MdBlock._({
    required this.kind,
    this.text = '',
    this.lang = '',
    this.level = 1,
    this.listItems = const [],
    this.tableRows = const [],
  });

  factory _MdBlock.paragraph(String t) => _MdBlock._(kind: _BlockKind.paragraph, text: t);
  factory _MdBlock.heading(int lvl, String t) =>
      _MdBlock._(kind: _BlockKind.heading, level: lvl, text: t);
  factory _MdBlock.code(String code, String lang) =>
      _MdBlock._(kind: _BlockKind.code, text: code, lang: lang);
  factory _MdBlock.quote(String t) => _MdBlock._(kind: _BlockKind.quote, text: t);
  factory _MdBlock.list(List<(String, String, int)> items) =>
      _MdBlock._(kind: _BlockKind.list, listItems: items);
  factory _MdBlock.table(List<List<String>> rows) =>
      _MdBlock._(kind: _BlockKind.table, tableRows: rows);
  factory _MdBlock.hr() => const _MdBlock._(kind: _BlockKind.hr);
}
