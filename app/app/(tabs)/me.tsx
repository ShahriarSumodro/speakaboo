import { AiCheck, checkAi } from '../../src/lib/serverStatus';
import React, { useState } from 'react';
import { Switch, View } from 'react-native';
import { useRouter } from 'expo-router';
import { api, client } from '../../src/api';
import { useAuth } from '../../src/auth';
import { useAsync } from '../../src/lib/useAsync';
import { storage } from '../../src/lib/storage';
import { sfx, setSoundEnabled, soundEnabled } from '../../src/lib/sound';
import { Badge, Button, Card, Chip, ErrorView, Input, ListRow, Row, Screen, SectionTitle, Stack, Txt } from '../../src/ui';
import { radius, ThemeMode, useLayout, useTheme } from '../../src/theme';

function Trend({ points, label }: { points: { band: number }[]; label: string }) {
  const { c } = useTheme();
  const last = points.slice(-10);
  return (
    <Card style={{ flex: 1, gap: 10 }}>
      <Txt v="label" faint>{label}</Txt>
      {last.length < 1 ? (
        <Txt soft>No marks yet. Your band estimates will appear here.</Txt>
      ) : (
        <>
          <Row gap={6} align="flex-end" style={{ height: 70 }}>
            {last.map((p, i) => (
              <View key={i} style={{ flex: 1, height: `${Math.max(12, ((p.band - 3) / 6) * 100)}%`, backgroundColor: i === last.length - 1 ? c.primary : c.primarySoft, borderRadius: 4 }} />
            ))}
          </Row>
          <Txt v="h2" color={c.primaryText}>Latest {last[last.length - 1].band.toFixed(1)}</Txt>
        </>
      )}
    </Card>
  );
}

export default function Me() {
  const { c, mode, setMode } = useTheme();
  const { isWide } = useLayout();
  const router = useRouter();
  const { profile, userId, hasAccount, email, signOut, saveProfile } = useAuth();
  const progress = useAsync(() => api.progress(userId), [userId]);
  const trend = useAsync(() => api.bandTrend(), []);
  const [server, setServer] = useState(client.baseUrl);
  const [savedServer, setSavedServer] = useState(false);
  const [sound, setSound] = useState(soundEnabled());
  const [aiCheck, setAiCheck] = useState<AiCheck | null>(null);
  const [aiError, setAiError] = useState('');
  const checkServer = async () => {
    setAiError('');
    setAiCheck(null);
    try {
      setAiCheck(checkAi(await api.health()));
    } catch (e) {
      setAiError(e instanceof Error ? e.message : 'Could not reach the server.');
    }
  };
  const [exam, setExam] = useState(profile?.exam_date ?? '');
  const [err, setErr] = useState<unknown>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);

  const run = async (fn: () => Promise<unknown>) => {
    setErr(null);
    try {
      await fn();
    } catch (e) {
      setErr(e);
    }
  };
  const p = progress.data;
  const initial = (profile?.display_name || 'L').trim().charAt(0).toUpperCase();

  return (
    <Screen>
      <Row gap={16}>
        <View style={{ width: 64, height: 64, borderRadius: 32, backgroundColor: c.primary, alignItems: 'center', justifyContent: 'center' }}>
          <Txt v="h1" color="#fff">{initial}</Txt>
        </View>
        <View style={{ flex: 1, gap: 4 }}>
          <Txt v="h1">{profile?.display_name || 'Learner'}</Txt>
          <Txt v="small" soft>{hasAccount ? email : 'Guest on this device'}</Txt>
        </View>
      </Row>

      {!hasAccount ? (
        <Card tone="accent" style={{ gap: 10 }}>
          <Txt v="title">Save your progress</Txt>
          <Txt soft>Create a free account to keep your journey and use the same lessons on the website and on your phone.</Txt>
          <Button label="Create account" icon="user-plus" onPress={() => router.push('/register')} />
        </Card>
      ) : null}

      <Row gap={12} wrap align="stretch">
        {[['Streak', `${p?.current_streak ?? 0} days`], ['Longest', `${p?.longest_streak ?? 0} days`], ['Level', String(p?.level ?? 1)], ['XP', String(p?.xp ?? 0)]].map(([k, v]) => (
          <Card key={k} style={{ flexGrow: 1, flexBasis: 120, gap: 2 }}>
            <Txt v="label" faint>{k}</Txt>
            <Txt v="h1">{v}</Txt>
          </Card>
        ))}
      </Row>

      <View style={{ flexDirection: isWide ? 'row' : 'column', gap: 12 }}>
        <Trend label="Speaking band estimates" points={trend.data?.skills?.speaking?.points ?? []} />
        <Trend label="Writing band estimates" points={trend.data?.skills?.writing?.points ?? []} />
      </View>
      <Txt v="small" faint>Band numbers are AI estimates for practice, not official scores. Effort (XP, streaks) is kept separate from skill.</Txt>

      <Stack gap={12}>
        <SectionTitle title="Your plan" />
        <Card style={{ gap: 14 }}>
          <Txt v="small" soft>Target band</Txt>
          <Row gap={8} wrap>
            {[6, 6.5, 7, 7.5, 8, 8.5].map((b) => (
              <Chip key={b} label={b.toFixed(1)} selected={profile?.target_band === b} onPress={() => run(() => saveProfile({ target_band: b }))} />
            ))}
          </Row>
          <Input label="Exam date (YYYY-MM-DD)" value={exam} onChangeText={setExam} placeholder="2027-03-15" onBlur={() => exam !== (profile?.exam_date ?? '') && run(() => saveProfile({ exam_date: exam }))} />
          <Row style={{ justifyContent: 'space-between' }}>
            <Txt>Bangla help in lessons</Txt>
            <Switch value={profile?.bangla_help_enabled ?? true} onValueChange={(v) => run(() => saveProfile({ bangla_help_enabled: v }))} trackColor={{ true: c.primary, false: c.line }} thumbColor="#FFFFFF" {...({ activeThumbColor: '#FFFFFF' } as any)} />
          </Row>
        </Card>
        <Card style={{ gap: 10 }}>
          <Txt v="small" soft>Appearance</Txt>
          <Row gap={8}>
            {(['system', 'light', 'dark'] as ThemeMode[]).map((m) => (
              <Chip key={m} label={m[0].toUpperCase() + m.slice(1)} selected={mode === m} onPress={() => setMode(m)} />
            ))}
          </Row>
        </Card>
        {err ? <ErrorView error={err} /> : null}
      </Stack>

      <Stack gap={12}>
        <SectionTitle title="Account" />
        <ListRow icon="award" tone="accent" title="IELTS Pass" subtitle="Unlock the whole 90-day journey" onPress={() => router.push('/paywall')} />
        <Card style={{ gap: 12 }}>
          <Row style={{ justifyContent: 'space-between' }}>
            <Stack gap={2} style={{ flex: 1 }}>
              <Txt v="title">Sound effects</Txt>
              <Txt v="small" soft>Taps, right and wrong answers, recording, and finishing a class.</Txt>
            </Stack>
            <Switch value={sound} onValueChange={async (on) => { setSound(on); await setSoundEnabled(on); if (on) sfx.preview('correct'); }} />
          </Row>
          <Txt v="label" faint>Preview</Txt>
          <Row gap={8} wrap>
            {([['tap', 'Tap'], ['select', 'Select'], ['correct', 'Right'], ['wrong', 'Wrong'], ['reveal', 'Reveal'], ['flip', 'Flip'], ['locked', 'Locked'], ['recStart', 'Record'], ['complete', 'Finish']] as const).map(([k, label]) => (
              <Chip key={k} label={label} onPress={() => sfx.preview(k)} />
            ))}
          </Row>
        </Card>
        <Card style={{ gap: 10 }}>
          <Row style={{ justifyContent: 'space-between' }}>
            <Txt v="title">Check the AI</Txt>
            <Button label="Run check" variant="secondary" size="sm" icon="activity" onPress={checkServer} />
          </Row>
          {aiCheck ? (
            <>
              {aiCheck.lines.map((l) => <Txt key={l.label} v="small" soft>{l.label}: {l.value}</Txt>)}
              {aiCheck.problems.length ? aiCheck.problems.map((p) => <Txt key={p} v="small" color={c.danger}>{p}</Txt>) : <Badge label="Voice and marking are connected" tone="success" icon="check" />}
            </>
          ) : null}
          {aiError ? <Txt v="small" color={c.danger}>{aiError}</Txt> : null}
        </Card>
        <Card style={{ gap: 12 }}>
          <Input label="Server address (for developers)" value={server} onChangeText={(v) => { setServer(v); setSavedServer(false); }} autoCapitalize="none" />
          <Row gap={10}>
            <Button label="Save address" variant="secondary" size="sm" onPress={async () => { client.baseUrl = server.replace(/\/$/, ''); await storage.set('server_url', client.baseUrl); setSavedServer(true); }} />
            {savedServer ? <Badge label="Saved" tone="success" icon="check" /> : null}
          </Row>
        </Card>
        <Row gap={10} wrap>
          <Button label="Log out" variant="secondary" icon="log-out" onPress={async () => { await signOut(); router.replace('/welcome'); }} />
          {!confirmDelete ? (
            <Button label="Delete my data" variant="ghost" onPress={() => setConfirmDelete(true)} />
          ) : (
            <Button label="Yes, delete everything" variant="danger" onPress={() => run(async () => { await api.deleteMyData(userId); await signOut(); router.replace('/welcome'); })} />
          )}
        </Row>
      </Stack>
      <Txt v="small" faint>Speakaboo is not affiliated with or endorsed by the IELTS owners. IELTS is a registered trademark of its owners. Band numbers here are AI practice estimates, not official scores.</Txt>
    </Screen>
  );
}
