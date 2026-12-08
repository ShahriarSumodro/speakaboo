import React, { useEffect, useRef, useState } from 'react';
import { Animated, Easing, LayoutChangeEvent, Platform, Pressable, View } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { Feather } from '@expo/vector-icons';
import type { Journey } from '../api';
import { pathDays, PathDay, skillIcon } from '../lib/journey';
import { Txt } from '../ui';
import { fonts, radius, useTheme } from '../theme';

const ROW = 104; // height of one day on the path
const NODE = 62;
const CURRENT = 76;
const HEAD_PART = 128;
const HEAD_CHAPTER = 54;

type Item =
  | { kind: 'part'; key: string; number: number; title: string; doneDays: number; totalDays: number; y: number; h: number }
  | { kind: 'chapter'; key: string; title: string; range: string; y: number; h: number }
  | { kind: 'day'; key: string; day: PathDay; index: number; y: number; h: number; joinsNext: boolean };

/** Lay the whole book out top to bottom: part banners, chapter pills and one node per day. */
export function layoutPath(j: Journey): { items: Item[]; height: number; currentY: number } {
  const days = pathDays(j);
  const items: Item[] = [];
  let y = 8;
  let idx = 0;
  let currentY = 0;
  for (const part of j.parts) {
    const first = Math.min(...part.chapters.map((c) => c.first_day));
    const last = Math.max(...part.chapters.map((c) => c.last_day));
    const doneDays = days.filter((d) => d.day >= first && d.day <= last && d.state === 'done').length;
    items.push({ kind: 'part', key: `p${part.number}`, number: part.number, title: part.title, doneDays, totalDays: last - first + 1, y, h: HEAD_PART });
    y += HEAD_PART;
    for (const ch of part.chapters) {
      items.push({ kind: 'chapter', key: ch.id, title: ch.title, range: `Days ${ch.first_day}-${ch.last_day}`, y, h: HEAD_CHAPTER });
      y += HEAD_CHAPTER;
      for (let n = ch.first_day; n <= ch.last_day; n++) {
        const d = days[n - 1];
        if (!d) continue;
        if (d.state === 'current' || d.state === 'pass') currentY = y;
        items.push({ kind: 'day', key: `d${n}`, day: d, index: idx++, y, h: ROW, joinsNext: n < ch.last_day });
        y += ROW;
      }
    }
  }
  return { items, height: y + 24, currentY };
}

const xOffset = (index: number, amp: number) => Math.sin(index * 0.95) * amp;

function Dots({ from, to, done }: { from: number; to: number; done: boolean }) {
  const { c } = useTheme();
  const dots = [0.22, 0.4, 0.58, 0.76];
  return (
    <>
      {dots.map((t) => (
        <View
          key={t}
          style={{
            position: 'absolute',
            left: from + (to - from) * t - 3,
            top: ROW / 2 + ROW * t - 3,
            width: 6,
            height: 6,
            borderRadius: 3,
            backgroundColor: done ? c.success : c.line,
          }}
        />
      ))}
    </>
  );
}

function Pulse({ size }: { size: number }) {
  const { c } = useTheme();
  const v = useRef(new Animated.Value(0)).current;
  useEffect(() => {
    const loop = Animated.loop(Animated.timing(v, { toValue: 1, duration: 1700, easing: Easing.out(Easing.quad), useNativeDriver: Platform.OS !== 'web' }));
    loop.start();
    return () => loop.stop();
  }, [v]);
  return (
    <Animated.View
      pointerEvents="none"
      style={{
        position: 'absolute',
        width: size,
        height: size,
        borderRadius: size / 2,
        borderWidth: 3,
        borderColor: c.accent,
        opacity: v.interpolate({ inputRange: [0, 1], outputRange: [0.7, 0] }),
        transform: [{ scale: v.interpolate({ inputRange: [0, 1], outputRange: [1, 1.55] }) }],
      }}
    />
  );
}

function Node({ d, x, w, onPress, side }: { d: PathDay; x: number; w: number; onPress: () => void; side: 'left' | 'right' }) {
  const { c, dark } = useTheme();
  const current = d.state === 'current' || d.state === 'pass';
  const size = current ? CURRENT : NODE;
  const done = d.state === 'done';
  const muted = d.state === 'upcoming' || d.state === 'soon';
  const icon = done ? 'check' : d.state === 'pass' ? 'lock' : muted ? 'lock' : skillIcon({ skill: d.skill, kind: d.kind ?? 'lesson' });
  const colors: [string, string] = done ? [c.success, '#14A06A'] : current ? [c.primary, c.primaryBright] : [c.surfaceMuted, c.surfaceMuted];
  return (
    <View style={{ position: 'absolute', top: 0, height: ROW, left: 0, right: 0 }} pointerEvents="box-none">
      <View style={{ position: 'absolute', left: x - size / 2, top: (ROW - size) / 2, width: size, height: size, alignItems: 'center', justifyContent: 'center' }}>
        {current ? <Pulse size={size} /> : null}
        <Pressable
          onPress={onPress}
          accessibilityRole="button"
          accessibilityLabel={`Day ${d.day}${d.title ? `: ${d.title}` : ''}`}
          style={({ pressed, hovered }: any) => ({ transform: [{ scale: pressed ? 0.94 : hovered && !muted ? 1.05 : 1 }] })}
        >
          <LinearGradient
            colors={colors}
            style={{
              width: size,
              height: size,
              borderRadius: size / 2,
              alignItems: 'center',
              justifyContent: 'center',
              borderWidth: muted ? 2 : 0,
              borderColor: c.line,
              borderStyle: d.state === 'soon' ? 'dashed' : 'solid',
              boxShadow: muted ? undefined : dark ? '0 8px 18px rgba(0,0,0,0.5)' : `0 8px 18px ${done ? 'rgba(11,112,72,0.32)' : 'rgba(67,56,202,0.38)'}`,
            } as any}
          >
            <Feather name={icon as any} size={current ? 28 : 22} color={muted ? c.textFaint : '#FFFFFF'} />
          </LinearGradient>
        </Pressable>
        <View style={{ position: 'absolute', bottom: -6, alignSelf: 'center', backgroundColor: c.surface, borderRadius: 10, paddingHorizontal: 7, paddingVertical: 1, borderWidth: 1, borderColor: c.line }}>
          <Txt style={{ fontFamily: fonts.bold, fontSize: 11, lineHeight: 15 }} color={muted ? c.textFaint : c.text}>{d.day}</Txt>
        </View>
      </View>
      {d.title ? (
        <View
          pointerEvents="none"
          style={{
            position: 'absolute',
            top: ROW / 2 - 30,
            ...(side === 'right'
              ? { left: x + size / 2 + 12, width: Math.min(160, w - (x + size / 2 + 12) - 4) }
              : { left: Math.max(4, x - size / 2 - 12 - 160), width: Math.min(160, x - size / 2 - 12 - 4), alignItems: 'flex-end' }),
          }}
        >
          <Txt style={{ fontFamily: fonts.semibold, fontSize: 13.5, lineHeight: 18, textAlign: side === 'right' ? 'left' : 'right' }} color={muted ? c.textFaint : c.text} numberOfLines={3}>{d.title}</Txt>
          <Txt v="small" faint style={{ textAlign: side === 'right' ? 'left' : 'right' }}>{d.minutes} min{d.kind === 'checkpoint' ? ' · Checkpoint' : ''}</Txt>
        </View>
      ) : null}
    </View>
  );
}

function PartBanner({ it }: { it: Extract<Item, { kind: 'part' }> }) {
  const { c } = useTheme();
  const ratio = it.doneDays / it.totalDays;
  return (
    <View style={{ position: 'absolute', top: it.y + 6, left: 0, right: 0, height: it.h - 18 }}>
      <LinearGradient colors={[c.heroFrom, c.heroTo]} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={{ flex: 1, borderRadius: radius.lg, padding: 18, justifyContent: 'center', gap: 6 }}>
        <Txt v="label" color="rgba(255,255,255,0.72)">Part {it.number}</Txt>
        <Txt v="h2" color="#FFFFFF" numberOfLines={1}>{it.title}</Txt>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
          <View style={{ flex: 1, height: 5, borderRadius: 3, backgroundColor: 'rgba(255,255,255,0.22)', overflow: 'hidden' }}>
            <View style={{ width: `${Math.round(ratio * 100)}%`, height: 5, backgroundColor: '#F2B04A' }} />
          </View>
          <Txt v="small" color="rgba(255,255,255,0.85)">{it.doneDays}/{it.totalDays}</Txt>
        </View>
      </LinearGradient>
    </View>
  );
}

export function JourneyPath({ j, onOpen, onMeasured }: { j: Journey; onOpen: (d: PathDay) => void; onMeasured?: (y: number) => void }) {
  const { c } = useTheme();
  const [w, setW] = useState(0);
  const { items, height, currentY } = React.useMemo(() => layoutPath(j), [j]);
  const amp = Math.max(30, Math.min(96, (w - NODE - 190) / 2 + 20));
  const cx = w / 2;
  const onLayout = (e: LayoutChangeEvent) => {
    setW(e.nativeEvent.layout.width);
    onMeasured?.(e.nativeEvent.layout.y + currentY);
  };
  const days = items.filter((i): i is Extract<Item, { kind: 'day' }> => i.kind === 'day');
  const xOf = (i: number) => cx + xOffset(i, amp);

  return (
    <View onLayout={onLayout} style={{ height, width: '100%' }}>
      {w > 0 ? (
        <>
          {items.map((it) => {
            if (it.kind === 'part') return <PartBanner key={it.key} it={it} />;
            if (it.kind === 'chapter') {
              return (
                <View key={it.key} style={{ position: 'absolute', top: it.y, height: it.h, left: 0, right: 0, alignItems: 'center', justifyContent: 'center' }}>
                  <View style={{ flexDirection: 'row', gap: 8, alignItems: 'center', backgroundColor: c.surfaceMuted, borderRadius: radius.pill, paddingHorizontal: 14, paddingVertical: 6 }}>
                    <Txt style={{ fontFamily: fonts.semibold, fontSize: 13 }} color={c.textSoft}>{it.title}</Txt>
                    <Txt v="small" faint>{it.range}</Txt>
                  </View>
                </View>
              );
            }
            const x = xOf(it.index);
            const next = days[it.index + 1];
            return (
              <View key={it.key} style={{ position: 'absolute', top: it.y, height: ROW, left: 0, right: 0 }} pointerEvents="box-none">
                {it.joinsNext && next ? <Dots from={x} to={xOf(it.index + 1)} done={it.day.state === 'done'} /> : null}
                <Node d={it.day} x={x} w={w} side={x < cx ? 'right' : 'left'} onPress={() => onOpen(it.day)} />
              </View>
            );
          })}
        </>
      ) : null}
    </View>
  );
}
