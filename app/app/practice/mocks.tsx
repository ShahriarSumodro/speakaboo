import React from 'react';
import { View } from 'react-native';
import { Stack as RouterStack, useRouter } from 'expo-router';
import { api } from '../../src/api';
import { useAuth } from '../../src/auth';
import { useAsync } from '../../src/lib/useAsync';
import { Badge, Card, ErrorView, ListRow, Loading, ProgressBar, Row, Screen, SectionTitle, Stack, Txt } from '../../src/ui';
import { useTheme } from '../../src/theme';

export default function Mocks() {
  const { c } = useTheme();
  const router = useRouter();
  const { userId } = useAuth();
  const mocks = useAsync(() => api.mocks(), []);
  const progress = useAsync(() => api.examProgress(userId), [userId]);
  const skills = progress.data?.band_estimates?.by_skill ?? {};
  const types: any[] = (progress.data?.band_estimates?.by_question_type ?? []).slice(0, 8);
  const sections = mocks.data?.section_mocks;

  return (
    <Screen maxWidth={820}>
      <RouterStack.Screen options={{ title: 'Mocks and progress' }} />
      <Txt v="h1">Mocks and progress</Txt>
      <Card tone="muted"><Txt v="small" soft>{progress.data?.band_estimates?.separation_notice ?? 'Band estimates are approximate and kept separate from effort (XP, streaks).'}</Txt></Card>

      <Stack gap={12}>
        <SectionTitle title="Your band estimates" />
        {progress.loading ? <Loading /> : progress.error ? <ErrorView error={progress.error} onRetry={progress.reload} /> : (
          <Row gap={12} wrap align="stretch">
            {['listening', 'reading', 'writing', 'speaking'].map((k) => {
              const s = skills[k];
              return (
                <Card key={k} style={{ flexGrow: 1, flexBasis: 160, gap: 4 }}>
                  <Txt v="label" faint>{k}</Txt>
                  <Txt v="h1" color={c.primaryText}>{s?.latest_band != null ? s.latest_band.toFixed(1) : '–'}</Txt>
                  <Txt v="small" faint>{s?.attempts ?? 0} attempts{s?.average_band != null ? ` · avg ${s.average_band.toFixed(1)}` : ''}</Txt>
                </Card>
              );
            })}
          </Row>
        )}
      </Stack>

      {types.length ? (
        <Stack gap={10}>
          <SectionTitle title="By question type" />
          <Card style={{ gap: 12 }}>
            {types.map((t) => (
              <View key={t.question_type} style={{ gap: 4 }}>
                <Row style={{ justifyContent: 'space-between' }}>
                  <Txt v="small" style={{ textTransform: 'capitalize' }}>{String(t.question_type).replace(/_/g, ' ')}</Txt>
                  <Txt v="small" soft>{t.correct}/{t.total} · {Math.round(t.accuracy_pct)}%</Txt>
                </Row>
                <ProgressBar value={t.accuracy_pct / 100} tone={t.accuracy_pct >= 70 ? 'success' : 'accent'} height={6} />
              </View>
            ))}
          </Card>
        </Stack>
      ) : null}

      <Stack gap={10}>
        <SectionTitle title="Take a section" />
        {mocks.loading ? <Loading /> : mocks.error ? <ErrorView error={mocks.error} onRetry={mocks.reload} /> : sections ? (
          <>
            <ListRow icon="headphones" title="Listening" subtitle={`${sections.listening?.length ?? 0} tests · 40 questions each`} onPress={() => router.push('/practice/listening')} />
            <ListRow icon="book-open" title="Reading" subtitle={`${sections.reading?.length ?? 0} tests · Academic and General`} onPress={() => router.push('/practice/reading')} />
            <ListRow icon="edit-3" title="Writing" subtitle={`${sections.writing?.length ?? 0} tasks`} onPress={() => router.push('/practice/writing')} />
            <ListRow icon="mic" title="Speaking" subtitle={`${sections.speaking?.length ?? 0} sets`} onPress={() => router.push('/practice/speaking')} />
          </>
        ) : null}
        <Row gap={8}><Badge label={`${mocks.data?.full_mocks?.length ?? 0} full mocks bundle all four sections`} tone="muted" icon="layers" /></Row>
      </Stack>
    </Screen>
  );
}
