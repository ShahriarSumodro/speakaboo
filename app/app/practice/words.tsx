import React, { useState } from 'react';
import { Stack as RouterStack } from 'expo-router';
import { api } from '../../src/api';
import { useAuth } from '../../src/auth';
import { useAsync } from '../../src/lib/useAsync';
import { speak } from '../../src/lib/audio';
import { Badge, Button, Card, Empty, ErrorView, Input, Loading, Row, Screen, SectionTitle, Stack, Txt } from '../../src/ui';

export default function Words() {
  const { userId } = useAuth();
  const due = useAsync(() => api.dueVocabulary(userId), [userId]);
  const all = useAsync(() => api.vocabulary(userId), [userId]);
  const [shown, setShown] = useState<string>('');
  const [word, setWord] = useState('');
  const [context, setContext] = useState('');
  const [err, setErr] = useState<unknown>(null);

  const review = async (id: string, ok: boolean) => {
    setErr(null);
    try {
      await api.reviewWord(userId, id, ok);
      setShown('');
      await Promise.all([due.reload(), all.reload()]);
    } catch (e) {
      setErr(e);
    }
  };
  const add = async () => {
    setErr(null);
    try {
      await api.addWord(userId, { word_or_phrase: word.trim(), context_sentence: context.trim() });
      setWord('');
      setContext('');
      await Promise.all([due.reload(), all.reload()]);
    } catch (e) {
      setErr(e);
    }
  };
  const next = due.data?.[0];

  return (
    <Screen maxWidth={720}>
      <RouterStack.Screen options={{ title: 'Words to review' }} />
      <Txt v="h1">Words to review</Txt>
      {due.loading ? <Loading /> : due.error ? <ErrorView error={due.error} onRetry={due.reload} /> : next ? (
        <Card tone="primary" style={{ gap: 12, alignItems: 'flex-start' }}>
          <Badge label={`${due.data!.length} due today`} tone="accent" />
          <Txt v="display" style={{ fontSize: 34 }}>{next.word_or_phrase}</Txt>
          <Button label="Hear it" icon="volume-2" variant="secondary" size="sm" onPress={() => speak(next.word_or_phrase)} />
          {shown === next.id ? (
            <Stack gap={6}>
              <Txt style={{ lineHeight: 24 }}>{next.context_sentence || 'No example saved yet.'}</Txt>
              {next.correction_notes ? <Txt v="small" soft>{next.correction_notes}</Txt> : null}
              <Row gap={10}>
                <Button label="I forgot" variant="secondary" onPress={() => review(next.id, false)} />
                <Button label="I remembered" onPress={() => review(next.id, true)} />
              </Row>
            </Stack>
          ) : (
            <Button label="Show the meaning" onPress={() => setShown(next.id)} />
          )}
        </Card>
      ) : (
        <Empty icon="check-circle" title="All caught up" message="Nothing is due. Words you save from conversations and drills come back here at the right time to stick." />
      )}
      {err ? <ErrorView error={err} /> : null}

      <Card style={{ gap: 10 }}>
        <Txt v="h2">Save a word</Txt>
        <Input value={word} onChangeText={setWord} placeholder="Word or phrase" autoCapitalize="none" />
        <Input value={context} onChangeText={setContext} placeholder="An example sentence (optional)" />
        <Button label="Add to my deck" icon="plus" disabled={!word.trim()} onPress={add} />
      </Card>

      <Stack gap={8}>
        <SectionTitle title={`Your deck (${all.data?.length ?? 0})`} />
        {(all.data ?? []).map((w: any) => (
          <Card key={w.id} padding={12}>
            <Row style={{ justifyContent: 'space-between' }}>
              <Txt style={{ fontFamily: 'Inter_600SemiBold' }}>{w.word_or_phrase}</Txt>
              <Badge label={`Box ${w.box}`} tone="muted" />
            </Row>
          </Card>
        ))}
      </Stack>
    </Screen>
  );
}
