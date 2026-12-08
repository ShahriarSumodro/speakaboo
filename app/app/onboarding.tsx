import React, { useState } from 'react';
import { View } from 'react-native';
import { useRouter } from 'expo-router';
import { useAuth } from '../src/auth';
import { skipOnboarding } from '../src/lib/onboarding';
import { Button, Card, Chip, ErrorView, Input, Row, Screen, Stack, Txt } from '../src/ui';
import { Switch } from 'react-native';
import { useTheme } from '../src/theme';

export default function Onboarding() {
  const { c } = useTheme();
  const router = useRouter();
  const { profile, saveProfile } = useAuth();
  const [name, setName] = useState(profile?.display_name && profile.display_name !== 'Learner' ? profile.display_name : '');
  const [track, setTrack] = useState(profile?.exam_type ?? 'ielts_academic');
  const [band, setBand] = useState(profile?.target_band ?? 7);
  const [exam, setExam] = useState(profile?.exam_date ?? '');
  const [bn, setBn] = useState(profile?.bangla_help_enabled ?? true);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<unknown>(null);

  const finish = async () => {
    setBusy(true);
    setErr(null);
    try {
      await saveProfile({ display_name: name.trim() || 'Learner', exam_type: track, target_band: band, exam_date: exam.trim(), bangla_help_enabled: bn, onboarding_completed: true } as any);
      router.replace('/(tabs)');
    } catch (e) {
      setErr(e);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Screen maxWidth={560} safeTop>
      <Stack gap={6}>
        <Txt v="label" color={c.primaryText}>Welcome</Txt>
        <Txt v="h1">Let's set your goal</Txt>
        <Txt soft>Three quick answers so the plan fits you. You can change them any time in Me.</Txt>
      </Stack>
      <Card style={{ gap: 18 }}>
        <Input label="What should we call you?" value={name} onChangeText={setName} placeholder="Your name" />
        <Stack gap={8}>
          <Txt v="small" soft>Which IELTS?</Txt>
          <Row gap={8}>
            <Chip label="Academic" selected={track === 'ielts_academic'} onPress={() => setTrack('ielts_academic')} />
            <Chip label="General Training" selected={track === 'ielts_general'} onPress={() => setTrack('ielts_general')} />
          </Row>
        </Stack>
        <Stack gap={8}>
          <Txt v="small" soft>Your target band</Txt>
          <Row gap={8} wrap>
            {[6, 6.5, 7, 7.5, 8, 8.5].map((b) => <Chip key={b} label={b.toFixed(1)} selected={band === b} onPress={() => setBand(b)} />)}
          </Row>
        </Stack>
        <Input label="Exam date, if you have one (YYYY-MM-DD)" value={exam} onChangeText={setExam} placeholder="2027-03-15" />
        <Row style={{ justifyContent: 'space-between' }}>
          <View style={{ flex: 1 }}><Txt>Show Bangla help in lessons</Txt></View>
          <Switch value={bn} onValueChange={setBn} trackColor={{ true: c.primary, false: c.line }} thumbColor="#FFFFFF" />
        </Row>
      </Card>
      {err ? <ErrorView error={err} /> : null}
      <Button label="Start learning" size="lg" full loading={busy} icon="arrow-right" onPress={finish} />
      <Button label="Skip for now" variant="ghost" full onPress={async () => { skipOnboarding(); try { await saveProfile({ onboarding_completed: true } as any); } catch (e) { console.warn('could not save onboarding skip', e); } router.replace('/(tabs)'); }} />
    </Screen>
  );
}
