import React, { useState } from 'react';
import { Stack as RouterStack } from 'expo-router';
import { api } from '../../src/api';
import { useAuth } from '../../src/auth';
import { useAsync } from '../../src/lib/useAsync';
import { speak } from '../../src/lib/audio';
import { useRecorder } from '../../src/lib/audio';
import { Badge, Button, Card, Chip, ErrorView, Loading, Row, Screen, Stack, Txt } from '../../src/ui';
import { useTheme } from '../../src/theme';

export default function Shadowing() {
  const { c } = useTheme();
  const { userId } = useAuth();
  const list = useAsync(() => api.shadowing(), []);
  const rec = useRecorder();
  const [idx, setIdx] = useState(0);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<unknown>(null);
  const [res, setRes] = useState<any>(null);
  const script = list.data?.[idx];

  const toggle = async () => {
    setErr(null);
    try {
      if (!rec.recording) return await rec.start();
      const { uri, seconds } = await rec.stop();
      setBusy(true);
      const t = await api.transcribe(uri);
      setRes(await api.evaluateShadowing({ user_id: userId, script_id: script.id, transcript: t.transcript, duration_seconds: t.duration_seconds || seconds || 1 }));
    } catch (e) {
      setErr(e);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Screen maxWidth={720}>
      <RouterStack.Screen options={{ title: 'Shadowing' }} />
      <Stack gap={4}>
        <Txt v="h1">Shadowing</Txt>
        <Txt soft>Listen to the model, then read it aloud with the same rhythm. We compare your words and pace.</Txt>
      </Stack>
      {list.loading ? <Loading /> : list.error ? <ErrorView error={list.error} onRetry={list.reload} /> : script ? (
        <>
          <Row gap={8} wrap>
            {list.data!.map((s: any, i: number) => <Chip key={s.id} label={s.title} selected={i === idx} onPress={() => { setIdx(i); setRes(null); }} />)}
          </Row>
          <Card tone="primary" style={{ gap: 12 }}>
            <Row gap={8}><Badge label={script.difficulty} tone="accent" /><Badge label={`${script.target_wpm} wpm`} tone="muted" icon="activity" /></Row>
            <Txt style={{ fontSize: 18, lineHeight: 30 }}>{script.target_text}</Txt>
            <Button label="Hear the model" icon="volume-2" variant="secondary" size="sm" onPress={() => speak(script.target_text, { rate: Math.min(1, script.target_wpm / 150) })} />
          </Card>
          <Button label={rec.recording ? `Stop and score (${rec.seconds}s)` : 'Record my reading'} icon={rec.recording ? 'square' : 'mic'} loading={busy} onPress={toggle} />
          {err ? <ErrorView error={err} /> : null}
          {res ? (
            <Card style={{ gap: 10 }}>
              <Row gap={20}>
                {[['Accuracy', res.accuracy_score], ['Pace', res.pace_score], ['Overall', res.overall_score]].map(([k, v]: any) => (
                  <Stack key={k} gap={0}><Txt v="label" faint>{k}</Txt><Txt v="h1" color={c.primaryText}>{Math.round(v)}</Txt></Stack>
                ))}
              </Row>
              <Txt v="small" soft>{Math.round(res.pace_wpm)} words per minute</Txt>
              {res.feedback ? <Txt>{res.feedback}</Txt> : null}
              {res.missed_words?.length ? <Txt v="small" color={c.danger}>Missed: {res.missed_words.join(', ')}</Txt> : null}
              {res.xp_earned ? <Badge label={`+${res.xp_earned} XP`} tone="success" icon="zap" /> : null}
            </Card>
          ) : null}
        </>
      ) : null}
    </Screen>
  );
}
