import React from 'react';
import { sfx } from '../../src/lib/sound';
import { Platform, Pressable, View } from 'react-native';
import { Redirect, Slot, usePathname, useRouter } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Feather } from '@expo/vector-icons';
import { useAuth } from '../../src/auth';
import { onboardingSkipped } from '../../src/lib/onboarding';
import { Loading, Txt, Row } from '../../src/ui';
import { Wordmark } from '../../src/ui/Brand';
import { ServerStatus } from '../../src/features/ServerStatus';
import { fonts, radius, space, useLayout, useTheme } from '../../src/theme';

const tabs = [
  { href: '/', match: (p: string) => p === '/' || p === '/index', label: 'Talk', icon: 'message-circle' },
  { href: '/ielts', match: (p: string) => p.startsWith('/ielts') || p.startsWith('/journey'), label: 'IELTS', icon: 'book-open' },
  { href: '/characters', match: (p: string) => p.startsWith('/characters'), label: 'Characters', icon: 'users' },
  { href: '/practice', match: (p: string) => p.startsWith('/practice'), label: 'Practice', icon: 'mic' },
  { href: '/me', match: (p: string) => p.startsWith('/me'), label: 'Me', icon: 'user' },
] as const;

type Tab = (typeof tabs)[number];

// Learners who did not choose IELTS as their goal do not see an IELTS tab (the course is still reachable from Practice).
const NON_EXAM_GOALS = ['everyday', 'school', 'job', 'company'];

function Sidebar({ path, items }: { path: string; items: readonly Tab[] }) {
  const { c } = useTheme();
  const router = useRouter();
  return (
    <View style={{ width: 248, backgroundColor: c.surface, borderRightWidth: 1, borderRightColor: c.line, padding: space.xl, gap: space.xxl }}>
      <Wordmark />
      <View style={{ gap: 4 }}>
        {items.map((t) => {
          const on = t.match(path);
          return (
            <Pressable
              key={t.href}
              onPress={() => { sfx.tap(); router.navigate(t.href as any); }}
              accessibilityRole="button"
              style={({ hovered }: any) => ({ flexDirection: 'row', alignItems: 'center', gap: 12, paddingVertical: 11, paddingHorizontal: 14, borderRadius: radius.md, backgroundColor: on ? c.primarySoft : hovered ? c.surfaceMuted : 'transparent' })}
            >
              <Feather name={t.icon} size={19} color={on ? c.primaryText : c.textSoft} />
              <Txt style={{ fontFamily: on ? fonts.semibold : fonts.medium, color: on ? c.primaryText : c.textSoft }}>{t.label}</Txt>
            </Pressable>
          );
        })}
      </View>
    </View>
  );
}

function BottomBar({ path, items }: { path: string; items: readonly Tab[] }) {
  const { c } = useTheme();
  const router = useRouter();
  const insets = useSafeAreaInsets();
  return (
    <View style={{ flexDirection: 'row', backgroundColor: c.surface, borderTopWidth: 1, borderTopColor: c.line, paddingBottom: Math.max(insets.bottom, 8), paddingTop: 8 }}>
      {items.map((t) => {
        const on = t.match(path);
        return (
          <Pressable key={t.href} onPress={() => { sfx.tap(); router.navigate(t.href as any); }} accessibilityRole="button" accessibilityLabel={t.label} accessibilityState={{ selected: on }} style={{ flex: 1, alignItems: 'center', gap: 3, paddingVertical: 4 }}>
            <View style={{ paddingHorizontal: 18, paddingVertical: 5, borderRadius: radius.pill, backgroundColor: on ? c.primarySoft : 'transparent' }}>
              <Feather name={t.icon} size={20} color={on ? c.primaryText : c.textFaint} />
            </View>
            <Txt v="small" style={{ fontSize: 11.5, fontFamily: on ? fonts.semibold : fonts.medium, color: on ? c.primaryText : c.textFaint }}>{t.label}</Txt>
          </Pressable>
        );
      })}
    </View>
  );
}

export default function TabsLayout() {
  const { status, profile } = useAuth();
  const { isWide } = useLayout();
  const path = usePathname();
  const { c } = useTheme();
  const insets = useSafeAreaInsets();
  const items = profile && NON_EXAM_GOALS.includes(profile.goal) ? tabs.filter((t) => t.href !== '/ielts') : tabs;
  if (status === 'loading') return <Loading />;
  if (status === 'signedOut') return <Redirect href="/welcome" />;
  if (profile && !profile.onboarding_completed && !onboardingSkipped()) return <Redirect href="/onboarding" />;
  return (
    <View style={{ flex: 1, flexDirection: isWide ? 'row' : 'column', backgroundColor: c.bg }}>
      {isWide ? <Sidebar path={path} items={items} /> : null}
      <View style={{ flex: 1, paddingTop: isWide ? 0 : insets.top }}>
        <ServerStatus />
        <Slot />
      </View>
      {isWide ? null : <BottomBar path={path} items={items} />}
    </View>
  );
}
