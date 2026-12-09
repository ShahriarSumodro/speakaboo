import React from 'react';
import { RefreshControl, View } from 'react-native';
import { useRouter } from 'expo-router';
import { LinearGradient } from 'expo-linear-gradient';
import { useAuth } from '../../src/auth';
import { api, JOURNEY_COURSE_ID } from '../../src/api';
import { useAsync, useRefreshOnFocus } from '../../src/lib/useAsync';
import { chapterOfDay, daysUntil, nextClass, partOfDay, skillIcon } from '../../src/lib/journey';
import { TrackCard } from '../../src/features/TrackCard';
import { Badge, Button, ErrorView, ListRow, Loading, ProgressBar, Row, Screen, Txt } from '../../src/ui';
import { radius, space, useLayout, useTheme } from '../../src/theme';

function greeting(name: string) {
  const h = new Date().getHours();
  const part = h < 5 ? 'Late night' : h < 12 ? 'Good morning' : h < 18 ? 'Good afternoon' : 'Good evening';
  return name && name !== 'Learner' ? `${part}, ${name}` : part;
}

export default function IeltsHome() {
  const { c } = useTheme();
  const { isWide } = useLayout();
  const router = useRouter();
  const { profile, userId } = useAuth();
  const journey = useAsync(() => api.journey(JOURNEY_COURSE_ID), []);
  const progress = useAsync(() => api.progress(userId), [userId]);
  const due = useAsync(() => api.dueVocabulary(userId).catch(() => []), [userId]);
  const review = useAsync(() => api.dailyReview(JOURNEY_COURSE_ID, 8).catch(() => ({ items: [], available: 0 })), [userId]);

  useRefreshOnFocus(review.reload);
  useRefreshOnFocus(journey.reload);
  useRefreshOnFocus(progress.reload);
  useRefreshOnFocus(due.reload);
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
        <Txt v="label" color={c.primaryText}>IELTS</Txt>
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
        <>
          <LinearGradient colors={[c.heroFrom, c.heroTo]} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={{ borderRadius: radius.xl, padding: isWide ? 32 : 22, gap: 14, boxShadow: '0 20px 48px rgba(43,35,128,0.30)' } as any}>
            <Txt v="label" color="rgba(255,255,255,0.72)">{eyebrow}</Txt>
            <Txt v="h1" color="#FFFFFF" style={{ fontSize: isWide ? 32 : 26, lineHeight: isWide ? 38 : 32 }}>{headline}</Txt>
            {detail ? <Txt color="rgba(255,255,255,0.82)" style={{ lineHeight: 22 }}>{detail}</Txt> : null}
            <View style={{ alignSelf: 'flex-start', marginTop: 4 }}>
              <Button label={cta} variant="accent" size="lg" icon="arrow-right" onPress={go} />
            </View>
          </LinearGradient>
          <TrackCard j={j} onPress={() => router.navigate('/journey')} />
        </>
      ) : null}

      <ListRow icon="map" tone="primary" title="My journey" subtitle={j ? `${j.done_count} of ${j.total_days} days done. See the whole 90-day roadmap` : 'See the whole 90-day roadmap'} onPress={() => router.push('/journey')} />

      <ListRow
        icon="rotate-ccw"
        tone="accent"
        title="Daily review"
        subtitle={(review.data?.available ?? 0) > 0 ? `${review.data!.available} questions from classes you finished. A few minutes keeps them in your memory` : 'Appears after you finish your first class'}
        onPress={() => router.push('/review')}
      />

      <View style={{ flexDirection: isWide ? 'row' : 'column', gap: space.md }}>
        <View style={{ flex: 1 }}>
          <ListRow icon="layers" tone="accent" title="Words to review" subtitle={(due.data?.length ?? 0) > 0 ? `${due.data!.length} due today` : 'All caught up'} onPress={() => router.push('/practice/words')} />
        </View>
        <View style={{ flex: 1 }}>
          <ListRow icon="bookmark" title="My notebook" subtitle="A card for every class you finish" onPress={() => router.push('/notebook')} />
        </View>
      </View>
    </Screen>
  );
}
