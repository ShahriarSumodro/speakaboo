import React, { useState } from 'react';
import { Stack as RouterStack } from 'expo-router';
import { api } from '../../src/api';
import { useAuth } from '../../src/auth';
import { useAsync } from '../../src/lib/useAsync';
import { speak } from '../../src/lib/audio';
import { SpeakAnswer } from '../../src/features/Speak';
import { Badge, Button, Card, Chip, ErrorView, Loading, Row, Screen, Stack, Txt } from '../../src/ui';
import { useTheme } from '../../src/theme';

type Part = 'part1' | 'part2' | 'part3';

export default function Speaking() {
  const { c } = useTheme();
  const { profile } = useAuth();
  const { data, error, loading, reload } = useAsync(() => api.speakingSets(), []);
  const [setIdx, setSetIdx] = useState(0);
  const [part, setPart] = useState<Part>('part1');
  const [qIdx, setQIdx] = useState(0);
  const [hint, setHint] = useState<any>(null);
  const [hintErr, setHintErr] = useState<unknown>(null);
  const [round, setRound] = useState(0);

  const sets = data?.sets ?? [];
  const set = sets[setIdx];
  const questions: string[] = set ? (part === 'part1' ? set.part1 : part === 'part3' ? set.part3 : []) : [];
  const prompt = part === 'part2' && set ? `${set.part2.topic}\n${(set.part2.bullets ?? []).map((b: string) => `• ${b}`).join('\n')}` : questions[qIdx] ?? '';
  const spokenPrompt = part === 'part2' && set ? set.part2.topic : prompt;

  const getHint = async () => {
    setHintErr(null);
    try {
      setHint(await api.speakingHint({ set_id: set.id, part, mode: 'learn', bangla_help_enabled: profile?.bangla_help_enabled ?? true }));
    } catch (e) {
      setHintErr(e);
    }
  };
  const reset = () => { setHint(null); setRound((r) => r + 1); };

  return (
    <Screen maxWidth={760}>
      <RouterStack.Screen options={{ title: 'Speaking' }} />
      <Stack gap={4}>
        <Txt v="h1">Speaking practice</Txt>
        <Txt soft>Pick a part, listen to the examiner, answer out loud, and get an honest band estimate.</Txt>
      </Stack>
      {loading ? <Loading /> : error ? <ErrorView error={error} onRetry={reload} /> : set ? (
        <>
          <Row gap={8} wrap>
            {sets.map((s: any, i: number) => <Chip key={s.id} label={s.title} selected={i === setIdx} onPress={() => { setSetIdx(i); setQIdx(0); reset(); }} />)}
          </Row>
          <Row gap={8}>
            {(['part1', 'part2', 'part3'] as Part[]).map((p) => <Chip key={p} label={p.replace('part', 'Part ')} selected={part === p} onPress={() => { setPart(p); setQIdx(0); reset(); }} />)}
          </Row>
          <Card tone="primary" style={{ gap: 10 }}>
            <Badge label={set.theme} tone="accent" />
            {part !== 'part2' && questions.length > 1 ? <Txt v="small" soft>Question {qIdx + 1} of {questions.length}</Txt> : null}
            <Txt v="h2" style={{ lineHeight: 28 }}>{prompt}</Txt>
            <Row gap={8} wrap>
              <Button label="Hear the question" icon="volume-2" variant="secondary" size="sm" onPress={() => speak(spokenPrompt)} />
              {part !== 'part2' && questions.length > 1 ? <Button label="Next question" icon="skip-forward" variant="secondary" size="sm" onPress={() => { setQIdx((qIdx + 1) % questions.length); reset(); }} /> : null}
              <Button label="I am stuck" icon="life-buoy" variant="ghost" size="sm" onPress={getHint} />
            </Row>
            {part === 'part2' ? <Txt v="small" soft>Prepare for {set.part2.prep_seconds}s, then speak for up to {Math.round(set.part2.talk_max_seconds / 60)} minutes.</Txt> : null}
          </Card>
          {hint ? <Card tone="accent" style={{ gap: 6 }}>{Object.entries(hint).filter(([, v]) => typeof v === 'string' || Array.isArray(v)).map(([k, v]) => <Txt key={k} v="small"><Txt v="small" style={{ fontFamily: 'Inter_700Bold' }}>{k.replace(/_/g, ' ')}: </Txt>{Array.isArray(v) ? (v as string[]).join(', ') : String(v)}</Txt>)}</Card> : null}
          {hintErr ? <ErrorView error={hintErr} /> : null}
          <SpeakAnswer key={`${setIdx}-${part}-${qIdx}-${round}`} prompt={spokenPrompt} part={part} setId={set.id} targetSeconds={part === 'part2' ? 90 : 25} />
        </>
      ) : null}
    </Screen>
  );
}
