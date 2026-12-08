import React from 'react';
import { View } from 'react-native';
import type { SpeakingReport } from '../api';
import { Badge, Card, Stack, Txt, Row } from '../ui';
import { useTheme } from '../theme';

const names: Record<string, string> = {
  fluency_and_coherence: 'Fluency and coherence',
  lexical_resource: 'Vocabulary',
  grammatical_range_and_accuracy: 'Grammar',
  pronunciation: 'Pronunciation',
};

export function BandHeadline({ low, high, label, caption }: { low: number | null; high: number | null; label: string; caption: string }) {
  const { c } = useTheme();
  return (
    <Row gap={16} align="flex-end">
      <Txt style={{ fontFamily: 'Fraunces_700Bold', fontSize: 52, lineHeight: 56, color: c.primaryText }}>{label || (low != null ? `${low}-${high}` : '–')}</Txt>
      <Txt v="small" soft style={{ flex: 1, paddingBottom: 8 }}>{caption}</Txt>
    </Row>
  );
}

export function SpeakingReportView({ report }: { report: SpeakingReport }) {
  const { c } = useTheme();
  if (!report.sufficient_evidence) {
    return (
      <Card tone="accent" style={{ gap: 6 }}>
        <Txt v="title">Not enough to mark yet</Txt>
        <Txt soft>{report.reason}</Txt>
      </Card>
    );
  }
  return (
    <Stack gap={14}>
      <Card style={{ gap: 12 }}>
        <Badge label="AI estimate, not an official score" tone="muted" icon="info" />
        <BandHeadline low={report.band_low} high={report.band_high} label={report.range_label} caption={`${report.word_count} words · ${Math.round(report.wpm)} words per minute`} />
        <Stack gap={10}>
          {Object.entries(report.criteria).map(([k, v]) => (
            <View key={k} style={{ gap: 3 }}>
              <Row style={{ justifyContent: 'space-between' }}>
                <Txt style={{ fontFamily: 'Inter_600SemiBold' }}>{names[k] ?? k}</Txt>
                <Txt color={v.scored ? c.primaryText : c.textFaint} style={{ fontFamily: 'Inter_700Bold' }}>{v.scored ? v.range_label : 'Not scored'}</Txt>
              </Row>
              {v.note ? <Txt v="small" soft>{v.note}</Txt> : null}
            </View>
          ))}
        </Stack>
      </Card>
      {report.fixes?.length ? (
        <Card style={{ gap: 12 }}>
          <Txt v="h2">Fix these</Txt>
          {report.fixes.map((f, i) => (
            <View key={i} style={{ gap: 4 }}>
              <Txt color={c.danger} style={{ textDecorationLine: 'line-through' }}>{f.quote}</Txt>
              <Txt color={c.success} style={{ fontFamily: 'Inter_600SemiBold' }}>{f.improved}</Txt>
              <Txt v="small" soft>{f.issue}</Txt>
            </View>
          ))}
        </Card>
      ) : null}
      {report.band8_sample ? (
        <Card tone="primary" style={{ gap: 6 }}>
          <Txt v="label" color={c.primaryText}>A Band 8 answer sounds like</Txt>
          <Txt style={{ lineHeight: 24 }}>{report.band8_sample}</Txt>
        </Card>
      ) : null}
    </Stack>
  );
}
