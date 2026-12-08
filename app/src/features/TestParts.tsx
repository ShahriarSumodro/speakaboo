import React from 'react';
import { Pressable, View } from 'react-native';
import { Badge, Card, Input, Row, Stack, Txt } from '../ui';
import { fonts, radius, useTheme } from '../theme';

const typeName = (t: string) => t.replace(/_/g, ' ');

export function TestQuestion({ q, value, onChange, locked }: { q: any; value: string; onChange: (v: string) => void; locked?: boolean }) {
  const { c } = useTheme();
  return (
    <Card style={{ gap: 10 }}>
      <Row gap={8}>
        <Badge label={`Q${q.number}`} tone="primary" />
        <Txt v="small" faint>{typeName(q.type)}</Txt>
      </Row>
      <Txt style={{ lineHeight: 24, fontFamily: fonts.medium }}>{q.prompt}</Txt>
      {q.options?.length ? (
        <Stack gap={6}>
          {q.options.map((o: string) => {
            const on = value === o;
            return (
              <Pressable key={o} disabled={locked} onPress={() => onChange(o)} style={{ borderWidth: 1.5, borderColor: on ? c.primary : c.line, backgroundColor: on ? c.primarySoft : c.surface, borderRadius: radius.md, paddingVertical: 11, paddingHorizontal: 14 }}>
                <Txt style={{ fontFamily: on ? fonts.semibold : fonts.body }}>{o}</Txt>
              </Pressable>
            );
          })}
        </Stack>
      ) : (
        <Input value={value} onChangeText={onChange} editable={!locked} placeholder="Your answer" autoCapitalize="none" />
      )}
    </Card>
  );
}

export function TestReport({ report, extra }: { report: any; extra?: React.ReactNode }) {
  const { c } = useTheme();
  return (
    <Stack gap={14}>
      <Card style={{ gap: 12 }}>
        <Badge label="Approximate band, not official" tone="muted" icon="info" />
        <Row gap={16} align="flex-end">
          <Txt style={{ fontFamily: 'Fraunces_700Bold', fontSize: 52, lineHeight: 56, color: c.primaryText }}>{report.range_label}</Txt>
          <Txt soft style={{ paddingBottom: 8 }}>{report.correct_count} of {report.total_questions} correct</Txt>
        </Row>
        <Txt v="small" faint>{report.disclaimer}</Txt>
        <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8 }}>
          {Object.entries(report.by_question_type ?? {}).filter(([, v]: any) => v.total > 0).map(([k, v]: any) => (
            <Badge key={k} label={`${typeName(k)} ${v.correct}/${v.total}`} tone={v.correct === v.total ? 'success' : 'muted'} />
          ))}
        </View>
      </Card>
      <Stack gap={10}>
        <Txt v="h2">Question by question</Txt>
        {report.question_results.map((r: any) => (
          <Card key={r.id} tone={r.correct ? 'success' : 'danger'} style={{ gap: 4 }}>
            <Txt style={{ fontFamily: fonts.semibold }}>{r.number}. {r.prompt}</Txt>
            <Txt v="small" soft>You wrote: {r.user_answer || '(blank)'}{r.correct ? '' : `  ·  Answer: ${r.expected_answer}`}</Txt>
            {r.proving_line || r.proving_sentence ? <Txt v="small" soft style={{ fontStyle: 'italic' }}>“{r.proving_line || r.proving_sentence}”</Txt> : null}
            {r.explanation ? <Txt v="small">{r.explanation}</Txt> : null}
          </Card>
        ))}
      </Stack>
      {extra}
    </Stack>
  );
}
