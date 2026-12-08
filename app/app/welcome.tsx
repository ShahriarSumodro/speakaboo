import React, { useState } from 'react';
import { ScrollView, View } from 'react-native';
import { useRouter } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { LinearGradient } from 'expo-linear-gradient';
import { useAuth } from '../src/auth';
import { Button, Card, ErrorView, IconTile, Row, Stack, Txt } from '../src/ui';
import { Wordmark } from '../src/ui/Brand';
import { radius, space, useLayout, useTheme } from '../src/theme';

const points = [
  { icon: 'book-open', title: 'A course you finish like a book', text: '90 days, one class a day. Parts, chapters, and a notebook that becomes your own summary of IELTS.' },
  { icon: 'mic', title: 'An examiner that listens', text: 'Speak your answers. Get a band estimate against the real descriptors, with the exact lines to fix.' },
  { icon: 'layers', title: 'Taught three ways', text: 'Step by step, a real-life story, or wrong versus right. If one does not click, the next one will.' },
] as const;

export default function Welcome() {
  const { c } = useTheme();
  const { isWide } = useLayout();
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const { continueAsGuest } = useAuth();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  const guest = async () => {
    setBusy(true);
    setError(null);
    try {
      await continueAsGuest();
      router.replace('/(tabs)');
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  };

  return (
    <ScrollView style={{ flex: 1, backgroundColor: c.bg }} contentContainerStyle={{ flexGrow: 1 }}>
      <View style={{ width: '100%', maxWidth: 1120, alignSelf: 'center', padding: isWide ? space.xxl : space.lg, paddingTop: (isWide ? space.xxl : space.lg) + insets.top, paddingBottom: (isWide ? space.xxl : space.lg) + insets.bottom, gap: isWide ? 56 : 32 }}>
        <Row style={{ justifyContent: 'space-between' }}>
          <Wordmark />
          <Button label="Log in" variant="ghost" size="sm" onPress={() => router.push('/login')} />
        </Row>

        <View style={{ flexDirection: isWide ? 'row' : 'column', gap: isWide ? 56 : 28, alignItems: isWide ? 'center' : 'stretch' }}>
          <View style={{ flex: 1, gap: 20 }}>
            <Txt v="label" color={c.primaryText}>IELTS in 90 days</Txt>
            <Txt v="display" style={{ fontSize: isWide ? 56 : 40, lineHeight: isWide ? 62 : 46 }}>Finish IELTS the way you finish a good book.</Txt>
            <Txt v="body" soft style={{ fontSize: 17, lineHeight: 27, maxWidth: 520 }}>
              A guided course that feels like sitting in a class every day: warm-up, lesson, practice, and a short speaking or writing task marked by an AI examiner.
            </Txt>
            <Stack gap={12} style={{ maxWidth: 380 }}>
              <Button label="Create free account" size="lg" full onPress={() => router.push('/register')} icon="arrow-right" />
              <Button label="Try it as a guest" variant="secondary" size="lg" full loading={busy} onPress={guest} />
            </Stack>
            {error ? <ErrorView error={error} /> : null}
            <Txt v="small" faint>Part 1 (Days 1 to 14) is free. Your progress syncs between the app and the website once you have an account.</Txt>
          </View>

          <LinearGradient colors={[c.heroFrom, c.heroTo]} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={{ flex: isWide ? 0.85 : undefined, borderRadius: radius.xl, padding: 28, gap: 18, minHeight: 280, boxShadow: '0 24px 60px rgba(43,35,128,0.35)' } as any}>
            <Txt v="label" color="rgba(255,255,255,0.7)">Day 4 of 90</Txt>
            <Txt v="h1" color="#FFFFFF">Listening: answers in other words</Txt>
            <Stack gap={10}>
              {['Warm-up', 'Lesson, three ways', 'Practice, marked instantly', 'Your turn: speak or write'].map((t, i) => (
                <Row key={t} gap={12}>
                  <View style={{ width: 26, height: 26, borderRadius: 13, backgroundColor: i < 2 ? '#FFFFFF' : 'rgba(255,255,255,0.18)', alignItems: 'center', justifyContent: 'center' }}>
                    <Txt v="small" color={i < 2 ? '#3F35BF' : '#FFFFFF'} style={{ fontFamily: 'Inter_700Bold' }}>{i + 1}</Txt>
                  </View>
                  <Txt color="#FFFFFF" style={{ fontFamily: 'Inter_500Medium' }}>{t}</Txt>
                </Row>
              ))}
            </Stack>
          </LinearGradient>
        </View>

        <View style={{ flexDirection: isWide ? 'row' : 'column', gap: 16 }}>
          {points.map((p) => (
            <Card key={p.title} style={{ flex: 1, gap: 12 }}>
              <IconTile name={p.icon} />
              <Txt v="h2">{p.title}</Txt>
              <Txt v="small" soft>{p.text}</Txt>
            </Card>
          ))}
        </View>
        <Txt v="small" faint style={{ textAlign: 'center' }}>Speakaboo is not affiliated with or endorsed by the IELTS owners. IELTS is a registered trademark of its owners. Band numbers here are AI practice estimates, not official scores.</Txt>
      </View>
    </ScrollView>
  );
}
