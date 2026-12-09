import { sfx } from '../../src/lib/sound';
import React, { useCallback, useEffect, useRef, useState } from 'react';
import { View } from 'react-native';
import { useRouter } from 'expo-router';
import { Feather } from '@expo/vector-icons';
import { api, JOURNEY_COURSE_ID } from '../../src/api';
import { useAsync, useRefreshOnFocus } from '../../src/lib/useAsync';
import { nextClass, PathDay, tapMessage } from '../../src/lib/journey';
import { JourneyPath } from '../../src/features/JourneyPath';
import { Button, ErrorView, Loading, ProgressBar, Row, Screen, Txt } from '../../src/ui';
import { fonts, radius, space, useTheme } from '../../src/theme';

export default function JourneyTab() {
  const { c, dark } = useTheme();
  const router = useRouter();
  const { data: j, error, loading, reload } = useAsync(() => api.journey(JOURNEY_COURSE_ID), []);
  useRefreshOnFocus(reload);
  const scroller = useRef<{ scrollTo: (o: { y: number; animated: boolean }) => void } | null>(null);
  const scrolled = useRef(false);
  const [toast, setToast] = useState('');

  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(''), 2600);
    return () => clearTimeout(t);
  }, [toast]);

  const open = useCallback(
    (d: PathDay) => {
      if (!j) return;
      if (d.state === 'pass') return router.push('/paywall');
      if ((d.state === 'done' || d.state === 'current' || d.state === 'open') && d.topicId) return router.push(`/class/${d.topicId}`);
      sfx.locked();
      setToast(tapMessage(d, j));
    },
    [j, router],
  );

  // Open the book at the learner's page, one screen above it so the next class sits in view.
  const onMeasured = useCallback((y: number) => {
    if (scrolled.current) return;
    scrolled.current = true;
    if (y < 520) return; // the first classes already fit on screen
    setTimeout(() => scroller.current?.scrollTo({ y: y - 220, animated: true }), 250);
  }, []);

  return (
    <View style={{ flex: 1 }}>
      <Screen scrollRef={scroller} maxWidth={560}>
        <Row style={{ justifyContent: 'space-between' }}>
          <View style={{ gap: 2, flex: 1 }}>
            <Txt v="label" color={c.primaryText}>The book</Txt>
            <Txt v="h1">Your IELTS journey</Txt>
          </View>
          <Button label="Notebook" variant="secondary" size="sm" icon="bookmark" onPress={() => router.push('/notebook')} />
        </Row>
        {loading && !j ? <Loading /> : error && !j ? <ErrorView error={error} onRetry={reload} /> : j ? (
          <>
            <View style={{ gap: 8 }}>
              <Row style={{ justifyContent: 'space-between' }}>
                <Txt v="small" soft>{j.done_count} of {j.total_days} classes done</Txt>
                {!j.has_pass ? <Txt v="small" faint>Part 1 is free</Txt> : null}
              </Row>
              <ProgressBar value={j.done_count / j.total_days} />
            </View>
            {(() => {
              const next = nextClass(j);
              if (!next || next.locked) return null;
              return (
                <Row style={{ justifyContent: 'space-between', backgroundColor: c.primarySoft, borderRadius: radius.lg, padding: 14, gap: 12 }}>
                  <View style={{ flex: 1, gap: 2 }}>
                    <Txt v="label" color={c.primaryText}>{j.done_count === 0 ? 'Start here' : `Next: Day ${next.day}`}</Txt>
                    <Txt style={{ fontFamily: fonts.semibold }} numberOfLines={2}>{next.title}</Txt>
                  </View>
                  <Button label={j.done_count === 0 ? 'Start' : 'Continue'} icon="arrow-right" onPress={() => router.push(`/class/${next.topic_id}`)} />
                </Row>
              );
            })()}
            <JourneyPath j={j} onOpen={open} onMeasured={onMeasured} />
          </>
        ) : null}
      </Screen>
      {toast ? (
        <View pointerEvents="none" style={{ position: 'absolute', left: space.lg, right: space.lg, bottom: space.lg, alignItems: 'center' }}>
          <View style={{ flexDirection: 'row', gap: 10, alignItems: 'center', backgroundColor: dark ? c.surfaceMuted : '#12141C', borderRadius: radius.md, paddingHorizontal: 16, paddingVertical: 12, boxShadow: '0 10px 28px rgba(0,0,0,0.3)' } as any}>
            <Feather name="lock" size={16} color="#F2B04A" />
            <Txt color="#FFFFFF" style={{ flexShrink: 1 }}>{toast}</Txt>
          </View>
        </View>
      ) : null}
    </View>
  );
}
