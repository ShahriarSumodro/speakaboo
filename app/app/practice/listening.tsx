import React, { useState } from 'react';
import { Stack as RouterStack } from 'expo-router';
import { api } from '../../src/api';
import { useAuth } from '../../src/auth';
import { useAsync } from '../../src/lib/useAsync';
import { playWav, speak, stopAudio, stopSpeaking } from '../../src/lib/audio';
import { TestQuestion, TestReport } from '../../src/features/TestParts';
import { Button, Card, Chip, ErrorView, ListRow, Loading, Row, Screen, Stack, Txt } from '../../src/ui';

export default function Listening() {
  const { userId } = useAuth();
  const list = useAsync(() => api.listeningTests(), []);
  const [testId, setTestId] = useState('');
  const paper = useAsync(() => (testId ? api.listeningTest(testId, 'learn') : Promise.resolve(null)), [testId]);
  const [partIdx, setPartIdx] = useState(0);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [playing, setPlaying] = useState(false);
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<unknown>(null);
  const [report, setReport] = useState<any>(null);

  const part = paper.data?.parts?.[partIdx];

  const play = async () => {
    setPlaying(true);
    setNote('');
    try {
      await playWav(await api.listeningAudio({ user_id: userId, test_id: testId, part_number: part.part_number, mode: 'learn' }));
    } catch {
      // The studio voice is not available: read the recording aloud with this device's voice instead.
      setNote('Using your device voice because the studio recording is not available.');
      await speak(part.segments.map((s: any) => s.line).join(' '), { rate: 0.9 });
    }
    setPlaying(false);
  };
  const stop = () => { stopAudio(); stopSpeaking(); setPlaying(false); };

  const grade = async () => {
    setBusy(true);
    setErr(null);
    try {
      setReport((await api.gradeListening({ user_id: userId, test_id: testId, mode: 'learn', answers })).report);
    } catch (e) {
      setErr(e);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Screen maxWidth={820}>
      <RouterStack.Screen options={{ title: 'Listening' }} />
      <Txt v="h1">Listening practice</Txt>
      {!testId ? (
        list.loading ? <Loading /> : list.error ? <ErrorView error={list.error} onRetry={list.reload} /> : (
          <Stack gap={10}>
            {(list.data?.tests ?? []).map((t: any) => (
              <ListRow key={t.id} icon="headphones" title={t.title} subtitle={`${t.parts_count} parts · ${t.question_count} questions`} onPress={() => setTestId(t.id)} />
            ))}
          </Stack>
        )
      ) : paper.loading ? <Loading /> : paper.error ? <ErrorView error={paper.error} onRetry={paper.reload} /> : paper.data ? (
        report ? (
          <>
            <TestReport report={report} extra={(report.transcripts ?? []).map((t: any) => (
              <Card key={t.part_number} style={{ gap: 6 }}>
                <Txt v="h2">Part {t.part_number} transcript</Txt>
                {t.segments.map((s: any, i: number) => <Txt key={i} v="small"><Txt v="small" style={{ fontFamily: 'Inter_700Bold' }}>{s.speaker}: </Txt>{s.line}</Txt>)}
              </Card>
            ))} />
            <Button label="Try another test" variant="secondary" onPress={() => { setTestId(''); setReport(null); setAnswers({}); setPartIdx(0); }} />
          </>
        ) : (
          <>
            <Row gap={8} wrap>
              {paper.data.parts.map((p: any, i: number) => <Chip key={p.part_number} label={`Part ${p.part_number}`} selected={i === partIdx} onPress={() => { stop(); setPartIdx(i); }} />)}
            </Row>
            <Card tone="primary" style={{ gap: 10 }}>
              <Txt v="h2">{part.title}</Txt>
              <Txt soft>{part.context}</Txt>
              <Row gap={8} wrap>
                <Button label={playing ? 'Playing…' : 'Play the recording'} icon="play" disabled={playing} onPress={play} />
                {playing ? <Button label="Stop" variant="secondary" onPress={stop} /> : null}
              </Row>
              {note ? <Txt v="small" faint>{note}</Txt> : null}
            </Card>
            {part.questions.map((q: any) => <TestQuestion key={q.id} q={q} value={answers[q.id] ?? ''} onChange={(v) => setAnswers((a) => ({ ...a, [q.id]: v }))} />)}
            {err ? <ErrorView error={err} /> : null}
            <Button label={`Check my answers (${Object.values(answers).filter(Boolean).length} answered)`} full size="lg" loading={busy} onPress={grade} />
          </>
        )
      ) : null}
    </Screen>
  );
}
