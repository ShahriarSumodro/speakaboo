import React from 'react';
import { Pressable, View } from 'react-native';
import { useRouter } from 'expo-router';
import { Feather } from '@expo/vector-icons';
import { api, JOURNEY_COURSE_ID, Journey, JourneyDay } from '../../src/api';
import { useAsync } from '../../src/lib/useAsync';
import { notebookCards, skillIcon } from '../../src/lib/journey';
import { Badge, Button, Card, ErrorView, Loading, ProgressBar, Row, Screen, Stack, Txt } from '../../src/ui';
import { radius, space, useTheme } from '../../src/theme';

function DayRow({ day, isNext, onOpen }: { day: JourneyDay; isNext: boolean; onOpen: () => void }) {
  const { c } = useTheme();
  const circle = day.done ? c.success : isNext ? c.primary : c.surfaceMuted;
  return (
    <Pressable
      onPress={onOpen}
      accessibilityRole="button"
      style={({ hovered, pressed }: any) => ({
        flexDirection: 'row',
        alignItems: 'center',
        gap: 14,
        paddingVertical: 12,
        paddingHorizontal: 12,
        borderRadius: radius.md,
        backgroundColor: isNext ? c.primarySoft : hovered ? c.surfaceMuted : 'transparent',
        opacity: pressed ? 0.85 : 1,
      })}
    >
      <View style={{ width: 38, height: 38, borderRadius: 19, backgroundColor: circle, alignItems: 'center', justifyContent: 'center' }}>
        {day.done ? <Feather name="check" size={18} color="#fff" /> : day.locked ? <Feather name="lock" size={16} color={c.textFaint} /> : <Txt style={{ fontFamily: 'Inter_700Bold', color: isNext ? '#fff' : c.textSoft }}>{day.day}</Txt>}
      </View>
      <View style={{ flex: 1, gap: 2 }}>
        <Txt v="title" color={day.locked ? c.textFaint : c.text} numberOfLines={2}>{day.title}</Txt>
        <Row gap={6}>
          <Feather name={skillIcon(day)} size={13} color={c.textFaint} />
          <Txt v="small" faint>Day {day.day} · {day.minutes} min{day.kind === 'checkpoint' ? ' · Checkpoint' : ''}</Txt>
        </Row>
      </View>
      {isNext ? <Badge label="NEXT" tone="primary" /> : <Feather name="chevron-right" size={18} color={c.textFaint} />}
    </Pressable>
  );
}

function Book({ j }: { j: Journey }) {
  const router = useRouter();
  const { c } = useTheme();
  const open = (d: JourneyDay) => (d.locked ? router.push('/paywall') : router.push(`/class/${d.topic_id}`));
  return (
    <Stack gap={space.xl}>
      {j.parts.map((part) => (
        <Stack key={part.number} gap={space.md}>
          <Row gap={12}>
            <Badge label={`PART ${part.number}`} tone="accent" />
            <Txt v="h2" style={{ flex: 1 }}>{part.title}</Txt>
          </Row>
          {part.chapters.map((ch) => {
            const days = j.days.filter((d) => d.day >= ch.first_day && d.day <= ch.last_day);
            return (
              <Card key={ch.id} padding={space.md} style={{ gap: 4 }}>
                <Row style={{ justifyContent: 'space-between', paddingHorizontal: 12, paddingTop: 6, paddingBottom: 4 }}>
                  <Txt v="title" style={{ flex: 1 }}>{ch.title}</Txt>
                  <Txt v="small" faint>Days {ch.first_day}-{ch.last_day}</Txt>
                </Row>
                {days.length === 0 ? (
                  <Txt v="small" faint style={{ paddingHorizontal: 12, paddingBottom: 10 }}>Coming soon</Txt>
                ) : (
                  days.map((d) => <DayRow key={d.day} day={d} isNext={d.day === j.next_day} onOpen={() => open(d)} />)
                )}
              </Card>
            );
          })}
        </Stack>
      ))}
    </Stack>
  );
}

export default function JourneyTab() {
  const { c } = useTheme();
  const router = useRouter();
  const { data: j, error, loading, reload } = useAsync(() => api.journey(JOURNEY_COURSE_ID), []);
  return (
    <Screen>
      <Row style={{ justifyContent: 'space-between' }}>
        <View style={{ gap: 4 }}>
          <Txt v="label" color={c.primaryText}>The book</Txt>
          <Txt v="h1">Your IELTS journey</Txt>
        </View>
        <Button label="Notebook" variant="secondary" size="sm" icon="bookmark" onPress={() => router.push('/notebook')} />
      </Row>
      {loading && !j ? <Loading /> : error && !j ? <ErrorView error={error} onRetry={reload} /> : j ? (
        <>
          <Card tone="primary" style={{ gap: 10 }}>
            <Row style={{ justifyContent: 'space-between' }}>
              <Txt v="h2">Day {j.next_day ?? j.total_days} of {j.total_days}</Txt>
              <Txt v="small" soft>{j.done_count} classes · {notebookCards(j).length} notebook cards</Txt>
            </Row>
            <ProgressBar value={j.done_count / j.total_days} />
            {!j.has_pass ? <Txt v="small" soft>Part 1 (Days 1-{j.free_days}) is free.</Txt> : null}
          </Card>
          <Book j={j} />
        </>
      ) : null}
    </Screen>
  );
}
