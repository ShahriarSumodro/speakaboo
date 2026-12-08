import React, { useRef, useState } from 'react';
import { Pressable, ScrollView, View } from 'react-native';
import { Stack as RouterStack } from 'expo-router';
import { Feather } from '@expo/vector-icons';
import { api } from '../../src/api';
import { useAuth } from '../../src/auth';
import { useAsync } from '../../src/lib/useAsync';
import { playWav, speak, stopAudio, useRecorder } from '../../src/lib/audio';
import { Badge, Button, Card, ErrorView, Loading, Row, Screen, Stack, Txt } from '../../src/ui';
import { radius, space, useTheme } from '../../src/theme';

interface Msg { who: 'me' | 'bot'; text: string; correction?: { original: string; better: string; reason_short: string } | null }

function b64ToBytes(b64: string) {
  const bin = atob(b64);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

export default function Talk() {
  const { c } = useTheme();
  const { userId } = useAuth();
  const chars = useAsync(() => api.characters(), []);
  const rec = useRecorder();
  const [char, setChar] = useState<any>(null);
  const [convId, setConvId] = useState('');
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [busy, setBusy] = useState('');
  const [err, setErr] = useState<unknown>(null);
  const [hint, setHint] = useState<any>(null);
  const scroller = useRef<any>(null);

  const say = async (text: string, chunks: string[] = []) => {
    try {
      if (chunks.length) for (const ch of chunks) await playWav(b64ToBytes(ch));
      else await speak(text);
    } catch {
      await speak(text);
    }
  };

  const start = async (ch: any) => {
    setBusy('Starting…');
    setErr(null);
    try {
      const r = await api.startConversation({ user_id: userId, character_id: ch.id });
      setChar(ch);
      setConvId(r.conversation_id);
      setMsgs([{ who: 'bot', text: r.greeting }]);
      say(r.greeting);
    } catch (e) {
      setErr(e);
    } finally {
      setBusy('');
    }
  };

  const toggle = async () => {
    setErr(null);
    try {
      if (!rec.recording) return await rec.start();
      const { uri } = await rec.stop();
      setBusy('Listening to you…');
      const r = await api.turn(convId, uri);
      setMsgs((m) => [...m, { who: 'me', text: r.user_transcript, correction: r.correction }, { who: 'bot', text: r.reply }]);
      setBusy('');
      setTimeout(() => scroller.current?.scrollToEnd({ animated: true }), 50);
      await say(r.reply, r.audio_base64 ?? []);
    } catch (e) {
      setErr(e);
    } finally {
      setBusy('');
    }
  };

  if (!char) {
    return (
      <Screen maxWidth={820}>
        <RouterStack.Screen options={{ title: 'Free talk' }} />
        <Stack gap={4}>
          <Txt v="h1">Free talk</Txt>
          <Txt soft>Pick a speaking partner. Relaxed conversation, gentle corrections, no pressure.</Txt>
        </Stack>
        {chars.loading ? <Loading /> : chars.error ? <ErrorView error={chars.error} onRetry={chars.reload} /> : (
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 12 }}>
            {(chars.data ?? []).map((ch: any) => (
              <View key={ch.id} style={{ flexGrow: 1, flexBasis: 280 }}>
                <Card onPress={() => start(ch)} style={{ gap: 8 }}>
                  <Row gap={12}>
                    <View style={{ width: 48, height: 48, borderRadius: 24, backgroundColor: c.primarySoft, alignItems: 'center', justifyContent: 'center' }}>
                      <Txt v="h2" color={c.primaryText}>{ch.name.charAt(0)}</Txt>
                    </View>
                    <View style={{ flex: 1 }}>
                      <Txt v="title">{ch.name}</Txt>
                      <Txt v="small" faint>{ch.role}</Txt>
                    </View>
                    {ch.locked ? <Badge label="Pass" tone="accent" icon="lock" /> : null}
                  </Row>
                  <Txt v="small" soft>{ch.tagline}</Txt>
                </Card>
              </View>
            ))}
          </View>
        )}
        {err ? <ErrorView error={err} /> : null}
        {busy ? <Loading label={busy} /> : null}
      </Screen>
    );
  }

  return (
    <View style={{ flex: 1, backgroundColor: c.bg }}>
      <RouterStack.Screen options={{ title: char.name }} />
      <ScrollView ref={scroller} contentContainerStyle={{ padding: space.lg, gap: 12, maxWidth: 760, width: '100%', alignSelf: 'center', paddingBottom: 24 }}>
        {msgs.map((m, i) => (
          <View key={i} style={{ alignSelf: m.who === 'me' ? 'flex-end' : 'flex-start', maxWidth: '85%', gap: 6 }}>
            <View style={{ backgroundColor: m.who === 'me' ? c.primary : c.surface, borderWidth: m.who === 'me' ? 0 : 1, borderColor: c.line, paddingVertical: 11, paddingHorizontal: 15, borderRadius: radius.lg }}>
              <Txt color={m.who === 'me' ? '#fff' : c.text} style={{ lineHeight: 23 }}>{m.text}</Txt>
            </View>
            {m.correction?.better ? (
              <Card tone="accent" padding={10} style={{ gap: 2 }}>
                <Txt v="small" color={c.danger} style={{ textDecorationLine: 'line-through' }}>{m.correction.original}</Txt>
                <Txt v="small" color={c.success} style={{ fontFamily: 'Inter_600SemiBold' }}>{m.correction.better}</Txt>
                <Txt v="small" soft>{m.correction.reason_short}</Txt>
              </Card>
            ) : null}
          </View>
        ))}
        {hint ? <Card tone="primary" style={{ gap: 4 }}><Txt v="label">Try saying</Txt><Txt>{hint.sentence_starter ?? hint.model_answer}</Txt></Card> : null}
        {err ? <ErrorView error={err} /> : null}
      </ScrollView>
      <View style={{ borderTopWidth: 1, borderTopColor: c.line, backgroundColor: c.surface, padding: space.md, alignItems: 'center', gap: 8 }}>
        {busy ? <Txt v="small" soft>{busy}</Txt> : null}
        <Row gap={16}>
          <Button label="Hint" variant="ghost" icon="life-buoy" size="sm" onPress={async () => { try { setHint(await api.hint(convId)); } catch (e) { setErr(e); } }} />
          <Pressable onPress={toggle} accessibilityRole="button" accessibilityLabel={rec.recording ? 'Stop' : 'Speak'} style={{ width: 72, height: 72, borderRadius: 36, backgroundColor: rec.recording ? c.danger : c.primary, alignItems: 'center', justifyContent: 'center' }}>
            <Feather name={rec.recording ? 'square' : 'mic'} size={28} color="#fff" />
          </Pressable>
          <Button label="End" variant="ghost" size="sm" onPress={() => { stopAudio(); setChar(null); setMsgs([]); setHint(null); }} />
        </Row>
        <Txt v="small" faint>{rec.recording ? `Recording ${rec.seconds}s. Tap to send.` : 'Tap the mic and speak.'}</Txt>
      </View>
    </View>
  );
}
