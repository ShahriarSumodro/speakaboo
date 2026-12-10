import React, { useState } from 'react';
import { View } from 'react-native';
import { useRouter } from 'expo-router';
import { useAuth } from '../src/auth';
import { skipOnboarding } from '../src/lib/onboarding';
import { Button, Card, Chip, ErrorView, Input, Row, Screen, Stack, Txt } from '../src/ui';
import { Switch } from 'react-native';
import { useTheme } from '../src/theme';
import type { LearnerGoal } from '../src/api';

const GOALS: { id: LearnerGoal; label: string; sub: string }[] = [
  { id: 'everyday', label: 'Speak everyday English', sub: 'Talk with confidence in daily life' },
  { id: 'school', label: 'School or college', sub: 'Better marks and less shyness in class' },
  { id: 'job', label: 'Job and interviews', sub: 'English for work and getting hired' },
  { id: 'company', label: 'Someone to talk to', sub: 'A friendly voice to chat with every day' },
  { id: 'ielts', label: 'IELTS', sub: 'A 90-day plan, mocks and a band estimate' },
];

const LEVELS: { id: 'beginner' | 'intermediate' | 'advanced'; label: string }[] = [
  { id: 'beginner', label: 'Just starting  ·  short, simple sentences' },
  { id: 'intermediate', label: 'I can chat about everyday things' },
  { id: 'advanced', label: 'I speak well and want to polish it' },
];

export default function Onboarding() {
  const { c } = useTheme();
  const router = useRouter();
  const { profile, saveProfile } = useAuth();
  const [name, setName] = useState(profile?.display_name && profile.display_name !== 'Learner' ? profile.display_name : '');
  const known = GOALS.some((g) => g.id === profile?.goal);
  const [goal, setGoal] = useState<LearnerGoal>(known ? (profile!.goal as LearnerGoal) : 'everyday');
  const [level, setLevel] = useState<'beginner' | 'intermediate' | 'advanced'>(['beginner', 'intermediate', 'advanced'].includes(profile?.level ?? '') ? (profile!.level as any) : 'intermediate');
  const [track, setTrack] = useState(profile?.exam_type === 'ielts_general' ? 'ielts_general' : 'ielts_academic');
  const [band, setBand] = useState(profile?.target_band ?? 7);
  const [exam, setExam] = useState(profile?.exam_date ?? '');
  const [bn, setBn] = useState(profile?.bangla_help_enabled ?? true);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<unknown>(null);
  const exams = goal === 'ielts';

  const finish = async () => {
    setBusy(true);
    setErr(null);
    try {
      await saveProfile({
        display_name: name.trim() || 'Learner',
        goal,
        level,
        // only exam learners have an exam track, a band and a date; everyone else is practising fluency
        exam_type: exams ? track : 'fluency',
        ...(exams ? { target_band: band, exam_date: exam.trim() } : { exam_date: '' }),
        bangla_help_enabled: bn || level === 'beginner',
        onboarding_completed: true,
      } as any);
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
        <Txt v="h1">What do you want English for?</Txt>
        <Txt soft>Pick one so the app fits you. You can change it any time in Me.</Txt>
      </Stack>
      <Card style={{ gap: 18 }}>
        <Input label="What should we call you?" value={name} onChangeText={setName} placeholder="Your name" />
        <Stack gap={8}>
          <Txt v="small" soft>I want English for</Txt>
          <Stack gap={8}>
            {GOALS.map((g) => (
              <Chip key={g.id} label={`${g.label}  ·  ${g.sub}`} selected={goal === g.id} onPress={() => setGoal(g.id)} />
            ))}
          </Stack>
        </Stack>
        <Stack gap={8}>
          <Txt v="small" soft>How is your English now?</Txt>
          <Stack gap={8}>
            {LEVELS.map((l) => <Chip key={l.id} label={l.label} selected={level === l.id} onPress={() => setLevel(l.id)} />)}
          </Stack>
          {exams && level === 'beginner' ? (
            <Card tone="accent" style={{ gap: 4 }}>
              <Txt v="label">A tip before you start</Txt>
              <Txt style={{ lineHeight: 22 }}>The IELTS classes explain things in English (with Bangla help, which we will keep on). Spend your first 2 or 3 weeks talking with Dusty or Zappo and shadowing, then start Day 1 with more confidence.</Txt>
            </Card>
          ) : null}
        </Stack>
        {exams ? (
          <>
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
          </>
        ) : null}
        <Row style={{ justifyContent: 'space-between' }}>
          <View style={{ flex: 1 }}><Txt>Show Bangla help in lessons</Txt></View>
          <Switch value={bn} onValueChange={setBn} trackColor={{ true: c.primary, false: c.line }} thumbColor="#FFFFFF" accessibilityLabel="Show Bangla help in lessons" />
        </Row>
      </Card>
      {err ? <ErrorView error={err} /> : null}
      <Button label="Start learning" size="lg" full loading={busy} icon="arrow-right" onPress={finish} />
      <Button label="Skip for now" variant="ghost" full onPress={async () => { skipOnboarding(); try { await saveProfile({ onboarding_completed: true } as any); } catch (e) { console.warn('could not save onboarding skip', e); } router.replace('/(tabs)'); }} />
    </Screen>
  );
}
