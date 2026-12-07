/// Tiny markdown renderer for lesson text: **bold**, *italic*, "- " bullets, "1. " lists, blank-line paragraphs.
/// Deliberately small: lesson JSON only uses these.
library;

import 'package:flutter/material.dart';

class SimpleMarkdown extends StatelessWidget {
  final String text;
  final TextStyle? style;

  const SimpleMarkdown(this.text, {super.key, this.style});

  static final RegExp _inline = RegExp(r'\*\*(.+?)\*\*|\*(.+?)\*');

  /// Public for tests: converts one line of markdown into styled spans.
  static List<InlineSpan> spansFor(String line, TextStyle base) {
    final spans = <InlineSpan>[];
    var last = 0;
    for (final m in _inline.allMatches(line)) {
      if (m.start > last) spans.add(TextSpan(text: line.substring(last, m.start), style: base));
      if (m.group(1) != null) {
        spans.add(TextSpan(text: m.group(1), style: base.copyWith(fontWeight: FontWeight.w800)));
      } else {
        spans.add(TextSpan(text: m.group(2), style: base.copyWith(fontStyle: FontStyle.italic)));
      }
      last = m.end;
    }
    if (last < line.length) spans.add(TextSpan(text: line.substring(last), style: base));
    return spans;
  }

  @override
  Widget build(BuildContext context) {
    final base = (style ?? Theme.of(context).textTheme.bodyMedium ?? const TextStyle()).copyWith(height: 1.5);
    final lines = text.split('\n');
    final children = <Widget>[];
    for (final raw in lines) {
      final line = raw.trimRight();
      if (line.trim().isEmpty) {
        children.add(const SizedBox(height: 8));
        continue;
      }
      final bullet = RegExp(r'^\s*(?:-|\d+\.)\s+(.*)$').firstMatch(line);
      final content = bullet != null ? bullet.group(1)! : line;
      final marker = bullet == null ? '' : (line.trimLeft().startsWith('-') ? '•  ' : '${line.trimLeft().split('.').first}.  ');
      children.add(Padding(
        padding: EdgeInsets.only(left: bullet != null ? 8 : 0, bottom: 2),
        child: Text.rich(TextSpan(children: [
          if (marker.isNotEmpty) TextSpan(text: marker, style: base.copyWith(fontWeight: FontWeight.w800)),
          ...spansFor(content, base),
        ])),
      ));
    }
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: children);
  }
}
