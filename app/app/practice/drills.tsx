import React, { useState } from 'react';
import { View } from 'react-native';
import { Stack as RouterStack } from 'expo-router';
import { api } from '../../src/api';
import { useAuth } from '../../src/auth';
import { useAsync } from '../../src/lib/useAsync';
import { speak } from '../../src/lib/audio';
import { Badge, Button, Card, Chip, ErrorView, Input, Loading, Row, Screen, Stack, Txt } from '../../src/ui';
import { useTheme } from '../../src/theme';

type Tab = 'grammar' | 'vocab' | 'sound';

export default function Drills() {
  const { c } = useTheme();
  const { userId, profile } = useAuth();
  const bn = profile?.bangla_help_enabled ?? true;
  const [tab, setTab] = useState<Tab>('grammar');
  const catalog = useAsync(() => api.bookCatalog(bn), [bn]);
  const grammar = useAsync(() => api.grammarPath(userId, bn), [userId, bn]);
  const [loopIdx, setLoopIdx] = useState(0);
  const [reuse, setReuse] = useState('');
  const [result, setResult] = useState<any>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<unknown>(null);
  const [quiz, setQuiz] = useState<Record<string, string>>({});

  const loop = catalog.data?.vocab_loops?.[loopIdx];
  const check = async () => {
    setBusy(true);
    setErr(null);
    try {
      setResult(await api.vocabReuse({ user_id: userId, loop_id: loop.id, response_text: reuse }));
    } catch (e) {
      setErr(e);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Screen maxWidth={820}>
      <RouterStack.Screen options={{ title: 'Vocabulary and grammar' }} />
      <Txt v="h1">Vocabulary and grammar</Txt>
      <Row gap={8} wrap>
        <Chip label="Grammar path" selected={tab === 'grammar'} onPress={() => setTab('grammar')} icon="type" />
        <Chip label="Vocab loop" selected={tab === 'vocab'} onPress={() => setTab('vocab')} icon="layers" />
        <Chip label="Pronunciation ladder" selected={tab === 'sound'} onPress={() => setTab('sound')} icon="volume-2" />
      </Row>

      {tab === 'grammar' ? (
        grammar.loading ? <Loading /> : grammar.error ? <ErrorView error={grammar.error} onRetry={grammar.reload} /> : (
          <Stack gap={12}>
            <Card tone={grammar.data?.personalized ? 'primary' : 'muted'}><Txt soft>{grammar.data?.note}</Txt></Card>
            {(grammar.data?.modules ?? []).map((m: any) => (
              <Card key={m.category} style={{ gap: 8 }}>
                <Row style={{ justifyContent: 'space-between' }}>
                  <Txt v="h2" style={{ flex: 1 }}>{m.title}</Txt>
                  {m.occurrences ? <Badge label={`${m.occurrences}x`} tone="accent" /> : null}
                </Row>
                <Txt style={{ lineHeight: 24 }}>{m.rule}</Txt>
                {bn && m.bangla_rule ? <Txt soft>{m.bangla_rule}</Txt> : null}
                <Card tone="success" padding={12}><Txt style={{ fontFamily: 'Inter_600SemiBold' }}>{m.fix_example}</Txt></Card>
                {(m.your_recent_slips ?? []).map((s: any, i: number) => (
                  <Txt key={i} v="small" soft>You said “{s.original}” → “{s.better}”</Txt>
                ))}
              </Card>
            ))}
          </Stack>
        )
      ) : null}

      {tab === 'vocab' ? (
        catalog.loading ? <Loading /> : catalog.error ? <ErrorView error={catalog.error} onRetry={catalog.reload} /> : loop ? (
          <Stack gap={14}>
            <Row gap={8} wrap>
              {catalog.data.vocab_loops.map((l: any, i: number) => <Chip key={l.id} label={l.title} selected={i === loopIdx} onPress={() => { setLoopIdx(i); setResult(null); setReuse(''); }} />)}
            </Row>
            {loop.words.map((w: any) => (
              <Card key={w.word} style={{ gap: 6 }}>
                <Row style={{ justifyContent: 'space-between' }}>
                  <View style={{ gap: 2 }}>
                    <Txt v="h2">{w.word}</Txt>
                    <Txt v="small" faint>{w.phonetic}</Txt>
                  </View>
                  <Button label="Hear" icon="volume-2" variant="secondary" size="sm" onPress={() => speak(w.word)} />
                </Row>
                <Txt>{w.meaning_en}{bn && w.meaning_bn ? `  ·  ${w.meaning_bn}` : ''}</Txt>
                <Txt v="small" soft style={{ fontStyle: 'italic' }}>{w.example}</Txt>
                {w.collocations?.length ? <Txt v="small" faint>Goes with: {w.collocations.join(', ')}</Txt> : null}
              </Card>
            ))}
            <Card tone="primary" style={{ gap: 6 }}>
              <Txt v="label">A short story with all five</Txt>
              <Txt style={{ lineHeight: 24 }}>{loop.story_en}</Txt>
              {bn && loop.story_bn ? <Txt soft>{loop.story_bn}</Txt> : null}
            </Card>
            {(loop.quiz ?? []).map((qz: any) => (
              <Card key={qz.id} style={{ gap: 8 }}>
                <Txt v="title">{qz.prompt}</Txt>
                <Row gap={8} wrap>
                  {qz.options.map((o: string) => (
                    <Chip key={o} label={o} selected={quiz[qz.id] === o} onPress={() => setQuiz((s) => ({ ...s, [qz.id]: o }))} />
                  ))}
                </Row>
                {quiz[qz.id] ? <Txt color={quiz[qz.id] === qz.answer ? c.success : c.danger} style={{ fontFamily: 'Inter_600SemiBold' }}>{quiz[qz.id] === qz.answer ? 'Correct' : `Answer: ${qz.answer}`}</Txt> : null}
              </Card>
            ))}
            <Card style={{ gap: 10 }}>
              <Txt v="h2">Use them in your own words</Txt>
              <Txt soft>{loop.reuse_prompt}</Txt>
              <Input value={reuse} onChangeText={setReuse} multiline placeholder="Write two sentences…" />
              <Button label="Check and save to my review deck" loading={busy} disabled={reuse.trim().length < 10} onPress={check} />
              {err ? <ErrorView error={err} /> : null}
              {result ? <Card tone={result.passed ? 'success' : 'accent'}><Txt>{result.feedback}</Txt>{result.saved_to_srs_count ? <Txt v="small" soft>{result.saved_to_srs_count} words added to your review deck.</Txt> : null}</Card> : null}
            </Card>
          </Stack>
        ) : null
      ) : null}

      {tab === 'sound' ? (
        catalog.loading ? <Loading /> : catalog.error ? <ErrorView error={catalog.error} onRetry={catalog.reload} /> : (
          <Stack gap={12}>
            {(catalog.data?.pronunciation_ladder ?? []).map((s: any) => (
              <Card key={s.step_number} style={{ gap: 8 }}>
                <Txt v="h2">{s.title}</Txt>
                {bn && s.bangla_tip ? <Txt soft>{s.bangla_tip}</Txt> : null}
                {(s.practice_items ?? []).map((p: any, i: number) => (
                  <Row key={i} gap={10} style={{ justifyContent: 'space-between' }}>
                    <View style={{ flex: 1 }}>
                      <Txt style={{ fontFamily: 'Inter_600SemiBold' }}>{p.pair ?? p.prompt}</Txt>
                      <Txt v="small" soft>{p.cue}</Txt>
                    </View>
                    <Button label="Hear" icon="volume-2" variant="secondary" size="sm" onPress={() => speak(String(p.pair ?? p.prompt).replace('/', ', '))} />
                  </Row>
                ))}
                {s.honest_note ? <Txt v="small" faint>{s.honest_note}</Txt> : null}
              </Card>
            ))}
          </Stack>
        )
      ) : null}
    </Screen>
  );
}
