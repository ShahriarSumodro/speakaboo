import React, { useState } from 'react';
import { ScrollView, View } from 'react-native';
import { Stack as RouterStack, useRouter } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api, JOURNEY_COURSE_ID } from '../src/api';
import { useAsync } from '../src/lib/useAsync';
import { sfx } from '../src/lib/sound';
import { QuestionCard } from '../src/features/QuestionCard';
import { Badge, Button, Card, Empty, ErrorView, Loading, Row, Stack, Txt } from '../src/ui';
import { space, useTheme } from '../src/theme';

/** Daily review: a few questions from classes already finished, so what was learned stays learned. */
export default function Review() {
  const { c } = useTheme();
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { data, error, loading, reload } = useAsync(() => api.dailyReview(JOURNEY_COURSE_ID, 8), []);
  const [i, setI] = useState(0);
  const [done, setDone] = useState<Record<string, boolean>>({});
  const [xp, setXp] = useState(0);

  if (loading) return <Loading label="Choosing your review…" />;
  if (error) return <View style={{ flex: 1, backgroundColor: c.bg, padding: space.lg }}><ErrorView error={error} onRetry={reload} /></View>;
  const items = data?.items ?? [];
  if (items.length === 0) {
    return (
      <View style={{ flex: 1, backgroundColor: c.bg, padding: space.lg }}>
        <RouterStack.Screen options={{ title: 'Daily review' }} />
        <Empty icon="rotate-ccw" title="Nothing to review yet" message="Finish a class first. Then a few of its questions come back here, so you remember them." action="Go to my journey" onAction={() => router.replace('/journey')} />
      </View>
    );
  }
  const cur = items[Math.min(i, items.length - 1)];
  const key = `${cur.topic_id}:${cur.group_id}`;
  const finished = i >= items.length;
  const right = Object.values(done).filter(Boolean).length;

  return (
    <View style={{ flex: 1, backgroundColor: c.bg }}>
      <RouterStack.Screen options={{ title: 'Daily review' }} />
      <ScrollView contentContainerStyle={{ padding: space.lg, paddingBottom: 140 + insets.bottom, maxWidth: 820, width: '100%', alignSelf: 'center' }} keyboardShouldPersistTaps="handled">
        {finished ? (
          <Stack gap={16}>
            <Txt v="h1">Review done</Txt>
            <Card style={{ gap: 6 }}>
              <Txt v="label" faint>You remembered</Txt>
              <Txt style={{ fontFamily: 'Fraunces_700Bold', fontSize: 40, color: c.primaryText }}>{right} / {items.length}</Txt>
              <Txt soft>Questions you missed will come back in a later review.</Txt>
            </Card>
            {xp > 0 ? <Badge icon="zap" tone="accent" label={`+${xp} XP · counts for your streak`} /> : <Badge icon="zap" tone="muted" label="Counts for your streak" />}
          </Stack>
        ) : (
          <Stack gap={14}>
            <Row style={{ justifyContent: 'space-between' }}>
              <Txt soft>Question {i + 1} of {items.length}</Txt>
              <Badge tone="muted" label={`From Day ${cur.day}`} />
            </Row>
            <Txt v="small" faint>{cur.title}</Txt>
            <QuestionCard
              key={key}
              q={cur}
              index={i}
              courseId={JOURNEY_COURSE_ID}
              topicId={cur.topic_id}
              style="review"
              onAnswered={(g, ok, res) => {
                setDone((m) => ({ ...m, [key]: ok }));
                setXp((x) => x + (res.xp_earned ?? 0));
              }}
            />
          </Stack>
        )}
      </ScrollView>
      <View style={{ position: 'absolute', left: 0, right: 0, bottom: 0, backgroundColor: c.bg, borderTopWidth: 1, borderTopColor: c.line, padding: space.md, paddingBottom: space.md + insets.bottom, alignItems: 'center' }}>
        <View style={{ width: '100%', maxWidth: 820 }}>
          {finished ? (
            <Button label="Done" icon="check" full onPress={() => { sfx.complete(); router.back(); }} />
          ) : (
            <Button label={!(key in done) ? 'Answer to continue' : i === items.length - 1 ? 'Finish review' : 'Next question'} icon="arrow-right" full disabled={!(key in done)} onPress={() => setI(i + 1)} />
          )}
        </View>
      </View>
    </View>
  );
}
