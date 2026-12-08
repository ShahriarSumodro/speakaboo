import React from 'react';
import { RefreshControl, View } from 'react-native';
import { useRouter } from 'expo-router';
import { LinearGradient } from 'expo-linear-gradient';
import { useAuth } from '../../src/auth';
import { api, JOURNEY_COURSE_ID } from '../../src/api';
import { useAsync } from '../../src/lib/useAsync';
import { chapterOfDay, daysUntil, nextClass, partOfDay, skillIcon } from '../../src/lib/journey';
import { Badge, Button, Card, ErrorView, Icon, ListRow, Loading, ProgressBar, Row, Screen, SectionTitle, Stack, Txt } from '../../src/ui';
import { radius, space, useLayout, useTheme } from '../../src/theme';

function greeting(name: string) {
  const h = new Date().getHours();
  const part = h < 5 ? 'Late night' : h < 12 ? 'Good morning' : h < 18 ? 'Good afternoon' : 'Good evening';
  return name && name !== 'Learner' ? `${part}, ${name}` : part;
}

export default function Today() {
  const { c } = useTheme();
  const { isWide } = useLayout();
  const router = useRouter();
  const { profile, userId } = useAuth();
  const journey = useAsync(() => api.journey(JOURNEY_COURSE_ID), []);
  const progress = useAsync(() => api.progress(userId), [userId]);
  const due = useAsync(() => api.dueVocabulary(userId).catch(() => []), [userId]);

  const j = journey.data;
  const next = j ? nextClass(j) : undefined;
  const exam = daysUntil(profile?.exam_date ?? '');
  const streak = progress.data?.current_streak ?? 0;

  let eyebrow = 'Your IELTS journey';
  let headline = 'Loading your next class';
  let detail = '';
  let cta = 'Open';
  let go: () => void = () => router.push('/journey');
  if (j) {
    const part = j.next_day ? partOfDay(j, j.next_day) : undefined;
    const chapter = j.next_day ? chapterOfDay(j, j.next_day) : undefined;
    if (j.done_count === 0 && next) {
      eyebrow = 'Start here';
      headline = 'Start your IELTS journey';
      detail = `${j.total_days} days, one class a day, like reading a book. Part 1 (${j.free_days} days) is free.\nDay 1: ${next.title} · ${next.minutes} min`;
      cta = 'Start Day 1';
      go = () => router.push(`/class/${next.topic_id}`);
    } else if (next?.locked) {
      eyebrow = 'Part 1 complete';
      headline = 'You finished Part 1. Ready for Part 2?';
      detail = `Day ${next.day} onwards is part of the IELTS Pass, which unlocks the whole journey.`;
      cta = 'See the IELTS Pass';
      go = () => router.push('/paywall');
    } else if (next) {
      eyebrow = `Day ${next.day} of ${j.total_days}`;
      headline = next.title;
      detail = [part ? `Part ${part.number}: ${part.title}` : '', chapter?.title ?? '', `${next.minutes} min`].filter(Boolean).join(' · ');
      cta = `Continue Day ${next.day}`;
      go = () => router.push(`/class/${next.topic_id}`);
    } else if (j.next_day) {
      eyebrow = `Day ${j.next_day} of ${j.total_days}`;
      headline = `Day ${j.next_day} is coming soon`;
      detail = 'You are up to date. Review your notebook while the next class is being written.';
      cta = 'Open my notebook';
      go = () => router.push('/notebook');
    } else {
      eyebrow = 'Book complete';
      headline = 'You finished the whole journey';
      detail = 'Every class is done. Your notebook is your summary of the book.';
      cta = 'Open my notebook';
      go = () => router.push('/notebook');
    }
  }

  return (
    <Screen>
      <View style={{ gap: 4 }}>
        <Txt v="label" color={c.primaryText}>Today</Txt>
        <Txt v="h1" style={{ fontSize: isWide ? 34 : 28 }}>{greeting(profile?.display_name ?? '')}</Txt>
      </View>

      <Row wrap gap={8}>
        <Badge icon="zap" tone={streak > 0 ? 'accent' : 'muted'} label={streak === 0 ? 'Start your streak' : `${streak}-day streak`} />
        {exam != null ? <Badge icon="calendar" tone="muted" label={exam === 0 ? 'Exam is today' : `${exam} days to your exam`} /> : null}
        {profile ? <Badge icon="flag" tone="muted" label={`Target ${profile.target_band.toFixed(1)}`} /> : null}
      </Row>

      {journey.loading && !j ? (
        <Loading />
      ) : journey.error && !j ? (
        <ErrorView error={journey.error} onRetry={journey.reload} />
      ) : j ? (
        <LinearGradient colors={[c.heroFrom, c.heroTo]} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={{ borderRadius: radius.xl, padding: isWide ? 32 : 22, gap: 16, boxShadow: '0 20px 48px rgba(43,35,128,0.30)' } as any}>
          <Row style={{ justifyContent: 'space-between' }}>
            <Txt v="label" color="rgba(255,255,255,0.72)">{eyebrow}</Txt>
            <Txt v="small" color="rgba(255,255,255,0.8)" style={{ fontFamily: 'Inter_600SemiBold' }}>{j.done_count}/{j.total_days}</Txt>
          </Row>
          <ProgressBar value={j.done_count / j.total_days} tone="light" height={6} />
          <Txt v="h1" color="#FFFFFF" style={{ fontSize: isWide ? 32 : 26, lineHeight: isWide ? 38 : 32 }}>{headline}</Txt>
          {detail ? <Txt color="rgba(255,255,255,0.82)" style={{ lineHeight: 22 }}>{detail}</Txt> : null}
          <Row wrap gap={10}>
            <View style={{ alignSelf: 'flex-start' }}>
              <Button label={cta} variant="accent" size="lg" icon="arrow-right" onPress={go} />
            </View>
            <Button label="Whole journey" variant="onDark" size="lg" icon="map" onPress={() => router.navigate('/journey')} />
          </Row>
        </LinearGradient>
      ) : null}

      <View style={{ flexDirection: isWide ? 'row' : 'column', gap: space.lg }}>
        <View style={{ flex: 1, gap: space.md }}>
          <SectionTitle title="Keep it sharp" />
          <ListRow icon="layers" tone="accent" title="Words to review" subtitle={(due.data?.length ?? 0) > 0 ? `${due.data!.length} saved word${due.data!.length === 1 ? '' : 's'} due today` : 'Nothing due. Your memory is up to date.'} onPress={() => router.push('/practice/words')} />
          <ListRow icon="bookmark" title="My notebook" subtitle="One card for every class you finish" onPress={() => router.push('/notebook')} />
        </View>
        <View style={{ flex: 1, gap: space.md }}>
          <SectionTitle title="Practice a skill" action="All practice" onAction={() => router.navigate('/practice')} />
          <ListRow icon="mic" title="Speaking" subtitle="Parts 1 to 3 with a band estimate" onPress={() => router.push('/practice/speaking')} />
          <ListRow icon="edit-3" title="Writing" subtitle="Task 1 and Task 2, marked line by line" onPress={() => router.push('/practice/writing')} />
        </View>
      </View>
    </Screen>
  );
}
