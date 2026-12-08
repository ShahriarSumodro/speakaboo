import React, { useState } from 'react';
import { Stack as RouterStack } from 'expo-router';
import { api } from '../../src/api';
import { useAuth } from '../../src/auth';
import { useAsync } from '../../src/lib/useAsync';
import { TestQuestion, TestReport } from '../../src/features/TestParts';
import { Badge, Button, Card, Chip, ErrorView, ListRow, Loading, Row, Screen, Stack, Txt } from '../../src/ui';
import { useLayout } from '../../src/theme';
import { View } from 'react-native';

export default function Reading() {
  const { userId } = useAuth();
  const { isWide } = useLayout();
  const list = useAsync(() => api.readingTests(), []);
  const [testId, setTestId] = useState('');
  const paper = useAsync(() => (testId ? api.readingTest(testId) : Promise.resolve(null)), [testId]);
  const [pIdx, setPIdx] = useState(0);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<unknown>(null);
  const [report, setReport] = useState<any>(null);
  const passage = paper.data?.passages?.[pIdx];

  const grade = async () => {
    setBusy(true);
    setErr(null);
    try {
      setReport((await api.gradeReading({ user_id: userId, test_id: testId, mode: 'learn', answers })).report);
    } catch (e) {
      setErr(e);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Screen maxWidth={1040}>
      <RouterStack.Screen options={{ title: 'Reading' }} />
      <Txt v="h1">Reading practice</Txt>
      {!testId ? (
        list.loading ? <Loading /> : list.error ? <ErrorView error={list.error} onRetry={list.reload} /> : (
          <Stack gap={10}>
            {(list.data?.tests ?? []).map((t: any) => (
              <ListRow key={t.id} icon="book-open" title={t.title} subtitle={`${t.exam_type === 'ielts_general' ? 'General' : 'Academic'} · ${t.passages_count} passages · ${t.question_count} questions · ${t.duration_minutes} min`} onPress={() => setTestId(t.id)} />
            ))}
          </Stack>
        )
      ) : paper.loading ? <Loading /> : paper.error ? <ErrorView error={paper.error} onRetry={paper.reload} /> : paper.data ? (
        report ? (
          <>
            <TestReport report={report} />
            <Button label="Try another test" variant="secondary" onPress={() => { setTestId(''); setReport(null); setAnswers({}); setPIdx(0); }} />
          </>
        ) : (
          <>
            <Row gap={8} wrap>
              {paper.data.passages.map((p: any, i: number) => <Chip key={p.id} label={`Passage ${p.passage_number}`} selected={i === pIdx} onPress={() => setPIdx(i)} />)}
            </Row>
            <View style={{ flexDirection: isWide ? 'row' : 'column', gap: 16, alignItems: 'flex-start' }}>
              <Card style={{ flex: 1, gap: 12 }}>
                <Badge label={`Passage ${passage.passage_number}`} tone="accent" />
                <Txt v="h2">{passage.title}</Txt>
                {passage.paragraphs.map((p: string, i: number) => <Txt key={i} style={{ lineHeight: 26 }}>{p}</Txt>)}
              </Card>
              <Stack gap={12} style={{ flex: 1 }}>
                {passage.questions.map((q: any) => <TestQuestion key={q.id} q={q} value={answers[q.id] ?? ''} onChange={(v) => setAnswers((a) => ({ ...a, [q.id]: v }))} />)}
              </Stack>
            </View>
            {err ? <ErrorView error={err} /> : null}
            <Button label={`Check my answers (${Object.values(answers).filter(Boolean).length} answered)`} full size="lg" loading={busy} onPress={grade} />
          </>
        )
      ) : null}
    </Screen>
  );
}
