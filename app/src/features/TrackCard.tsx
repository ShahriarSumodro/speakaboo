import React, { useState } from 'react';
import { LayoutChangeEvent, View } from 'react-native';
import type { Journey } from '../api';
import { pathDays } from '../lib/journey';
import { Card, Row, Txt } from '../ui';
import { fonts, useTheme } from '../theme';

const COLS = 15;
const GAP = 4;

/** All 90 days as a grid of small tiles: filled when done, ringed when it is your turn. A glance shows how far you are. */
export function TrackCard({ j, onPress }: { j: Journey; onPress: () => void }) {
  const { c } = useTheme();
  const [w, setW] = useState(0);
  const days = pathDays(j);
  const size = w > 0 ? Math.floor((w - GAP * (COLS - 1)) / COLS) : 0;
  const pct = Math.round((j.done_count / j.total_days) * 100);
  const onLayout = (e: LayoutChangeEvent) => setW(e.nativeEvent.layout.width);
  return (
    <Card onPress={onPress} style={{ gap: 14 }}>
      <Row style={{ justifyContent: 'space-between', alignItems: 'flex-end' }}>
        <View style={{ gap: 2 }}>
          <Txt v="label" faint>Your 90 days</Txt>
          <Txt style={{ fontFamily: fonts.display, fontSize: 26, lineHeight: 32 }}>{j.done_count} <Txt soft style={{ fontSize: 16 }}>of {j.total_days} done</Txt></Txt>
        </View>
        <Txt style={{ fontFamily: fonts.display, fontSize: 26, lineHeight: 32 }} color={c.primaryText}>{pct}%</Txt>
      </Row>
      <View onLayout={onLayout} style={{ flexDirection: 'row', flexWrap: 'wrap', gap: GAP, minHeight: 6 * 14 }}>
        {size > 0
          ? days.map((d) => {
              const done = d.state === 'done';
              const now = d.state === 'current' || d.state === 'pass';
              return (
                <View
                  key={d.day}
                  style={{
                    width: size,
                    height: size,
                    borderRadius: Math.max(3, size / 3.2),
                    backgroundColor: done ? c.success : now ? c.accent : d.state === 'soon' ? 'transparent' : c.surfaceMuted,
                    borderWidth: d.state === 'soon' ? 1 : now ? 2 : 0,
                    borderColor: now ? c.primary : c.line,
                    borderStyle: d.state === 'soon' ? 'dashed' : 'solid',
                  }}
                />
              );
            })
          : null}
      </View>
    </Card>
  );
}
