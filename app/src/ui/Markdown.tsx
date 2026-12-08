import React from 'react';
import { Text, View } from 'react-native';
import { fonts } from '../theme';
import { Txt } from './index';

/** Tiny markdown for lesson text: **bold**, *italic*, "- " bullets, "1. " lists, blank-line paragraphs. */
function spans(line: string, base: object) {
  const out: React.ReactNode[] = [];
  const re = /\*\*(.+?)\*\*|\*(.+?)\*/g;
  let last = 0;
  let m: RegExpExecArray | null;
  let i = 0;
  while ((m = re.exec(line))) {
    if (m.index > last) out.push(line.slice(last, m.index));
    out.push(
      <Text key={i++} style={m[1] ? { fontFamily: fonts.bold } : { fontStyle: 'italic' }}>
        {m[1] ?? m[2]}
      </Text>,
    );
    last = m.index + m[0].length;
  }
  if (last < line.length) out.push(line.slice(last));
  return out;
}

export function Markdown({ text, soft }: { text: string; soft?: boolean }) {
  const lines = text.split('\n');
  return (
    <View style={{ gap: 4 }}>
      {lines.map((raw, idx) => {
        const line = raw.trimEnd();
        if (!line.trim()) return <View key={idx} style={{ height: 6 }} />;
        const b = /^\s*(-|\d+\.)\s+(.*)$/.exec(line);
        const content = b ? b[2] : line;
        return (
          <View key={idx} style={{ flexDirection: 'row', gap: 8, paddingLeft: b ? 6 : 0 }}>
            {b ? <Txt soft={soft} style={{ fontFamily: fonts.bold, width: b[1] === '-' ? 10 : 22 }}>{b[1] === '-' ? '•' : b[1]}</Txt> : null}
            <Txt soft={soft} style={{ flex: 1, lineHeight: 25 }}>{spans(content, {})}</Txt>
          </View>
        );
      })}
    </View>
  );
}

export { speakable } from '../lib/text';
