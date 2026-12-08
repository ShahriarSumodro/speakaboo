import React, { useState } from 'react';
import { View } from 'react-native';
import { Stack as RouterStack } from 'expo-router';
import { api, WritingReport } from '../../src/api';
import { useAuth } from '../../src/auth';
import { useAsync } from '../../src/lib/useAsync';
import { BandHeadline } from '../../src/features/SpeakingReport';
import { Badge, Button, Card, Chip, ErrorView, Input, Loading, Row, Screen, Stack, Txt } from '../../src/ui';
import { useTheme } from '../../src/theme';

const labels: Record<string, string> = {
  task_achievement: 'Task achievement',
  task_response: 'Task response',
  coherence_and_cohesion: 'Coherence and cohesion',
  lexical_resource: 'Vocabulary',
  grammatical_range_and_accuracy: 'Grammar',
};

export default function Writing() {
  const { c } = useTheme();
  const { userId } = useAuth();
  const { data, error, loading, reload } = useAsync(() => api.writingTasks(), []);
  const [taskIdx, setTaskIdx] = useState(0);
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<unknown>(null);
  const [report, setReport] = useState<WritingReport | null>(null);
  const tasks = data?.tasks ?? [];
  const task = tasks[taskIdx];
  const words = text.trim().split(/\s+/).filter(Boolean).length;

  const submit = async () => {
    setBusy(true);
    setErr(null);
    try {
      setReport((await api.evaluateWriting({ user_id: userId, task_id: task.id, essay_text: text })).report);
    } catch (e) {
      setErr(e);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Screen maxWidth={820}>
      <RouterStack.Screen options={{ title: 'Writing' }} />
      <Stack gap={4}>
        <Txt v="h1">Writing practice</Txt>
        <Txt soft>Write under real conditions. You get a band estimate, line-by-line fixes and a Band 8 sample.</Txt>
      </Stack>
      {loading ? <Loading /> : error ? <ErrorView error={error} onRetry={reload} /> : task ? (
        <>
          <Row gap={8} wrap>
            {tasks.map((t: any, i: number) => <Chip key={t.id} label={`${t.exam_type === 'ielts_general' ? 'General' : 'Academic'} · Task ${t.task_number}`} selected={i === taskIdx} onPress={() => { setTaskIdx(i); setReport(null); setText(''); }} />)}
          </Row>
          <Card tone="primary" style={{ gap: 10 }}>
            <Row gap={8} wrap>
              <Badge label={`Task ${task.task_number}`} tone="accent" />
              <Badge label={`${task.min_words}+ words`} tone="muted" icon="edit-3" />
              <Badge label={`${task.recommended_minutes} min`} tone="muted" icon="clock" />
            </Row>
            <Txt v="h2">{task.title}</Txt>
            <Txt style={{ lineHeight: 24 }}>{task.prompt}</Txt>
            {task.visual_data?.rows?.length ? (
              <View style={{ borderWidth: 1, borderColor: c.line, borderRadius: 10, overflow: 'hidden', backgroundColor: c.surface }}>
                <Row gap={0} style={{ backgroundColor: c.surfaceMuted }}>
                  {task.visual_data.columns.map((col: string) => <Txt key={col} v="small" style={{ flex: 1, padding: 8, fontFamily: 'Inter_700Bold' }}>{col}</Txt>)}
                </Row>
                {task.visual_data.rows.map((r: string[], i: number) => (
                  <Row key={i} gap={0} style={{ borderTopWidth: 1, borderTopColor: c.line }}>
                    {r.map((cell, j) => <Txt key={j} v="small" style={{ flex: 1, padding: 8 }}>{cell}</Txt>)}
                  </Row>
                ))}
              </View>
            ) : null}
            {task.bangla_hint ? <Txt v="small" soft>{task.bangla_hint}</Txt> : null}
          </Card>
          <Input value={text} onChangeText={setText} multiline placeholder="Write your answer here…" style={{ minHeight: 280 }} />
          <Row style={{ justifyContent: 'space-between' }}>
            <Txt color={words >= task.min_words ? c.success : c.textFaint}>{words} / {task.min_words} words</Txt>
            <Button label="Get my band estimate" icon="award" loading={busy} disabled={words < 10} onPress={submit} />
          </Row>
          {err ? <ErrorView error={err} /> : null}
          {report ? (
            report.sufficient_evidence ? (
              <Stack gap={14}>
                <Card style={{ gap: 12 }}>
                  <Badge label="AI estimate, not an official score" tone="muted" icon="info" />
                  <BandHeadline low={report.band_low} high={report.band_high} label={report.range_label} caption={`${report.word_count} words`} />
                  {Object.entries(report.criteria).map(([k, v]: any) => (
                    <View key={k} style={{ gap: 2 }}>
                      <Row style={{ justifyContent: 'space-between' }}>
                        <Txt style={{ fontFamily: 'Inter_600SemiBold' }}>{labels[k] ?? k}</Txt>
                        <Txt color={c.primaryText} style={{ fontFamily: 'Inter_700Bold' }}>{v.range_label}</Txt>
                      </Row>
                      {v.note ? <Txt v="small" soft>{v.note}</Txt> : null}
                    </View>
                  ))}
                </Card>
                {report.line_fixes?.length ? (
                  <Card style={{ gap: 12 }}>
                    <Txt v="h2">Fix these lines</Txt>
                    {report.line_fixes.map((f: any, i: number) => (
                      <View key={i} style={{ gap: 3 }}>
                        <Txt color={c.danger} style={{ textDecorationLine: 'line-through' }}>{f.original}</Txt>
                        <Txt color={c.success} style={{ fontFamily: 'Inter_600SemiBold' }}>{f.improved}</Txt>
                        <Txt v="small" soft>{f.issue}</Txt>
                      </View>
                    ))}
                  </Card>
                ) : null}
                {report.band8_sample ? <Card tone="primary" style={{ gap: 6 }}><Txt v="label" color={c.primaryText}>A Band 8 answer</Txt><Txt style={{ lineHeight: 24 }}>{report.band8_sample}</Txt></Card> : null}
              </Stack>
            ) : (
              <Card tone="accent" style={{ gap: 6 }}><Txt v="title">Not enough to mark yet</Txt><Txt soft>{report.reason}</Txt></Card>
            )
          ) : null}
        </>
      ) : null}
    </Screen>
  );
}
