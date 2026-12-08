import React, { useState } from 'react';
import { Pressable } from 'react-native';
import { Feather } from '@expo/vector-icons';
import { api, SpeakingReport } from '../api';
import { useRecorder } from '../lib/audio';
import { Button, Card, ErrorView, Input, Row, Stack, Txt } from '../ui';
import { SpeakingReportView } from './SpeakingReport';
import { useAuth } from '../auth';
import { useTheme } from '../theme';

const fmt = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;

/**
 * Record an answer (or type it), then optionally ask the AI examiner for a band estimate.
 * Used inside classes and on the Speaking practice screen.
 */
export function SpeakAnswer({
  prompt,
  part,
  setId,
  targetSeconds = 0,
  allowMark = true,
}: {
  prompt: string;
  part: string;
  setId: string;
  targetSeconds?: number;
  allowMark?: boolean;
}) {
  const { c } = useTheme();
  const { userId } = useAuth();
  const rec = useRecorder();
  const [transcript, setTranscript] = useState('');
  const [duration, setDuration] = useState(0);
  const [typing, setTyping] = useState(false);
  const [busy, setBusy] = useState<'' | 'transcribing' | 'marking'>('');
  const [error, setError] = useState<unknown>(null);
  const [report, setReport] = useState<SpeakingReport | null>(null);

  const toggle = async () => {
    setError(null);
    try {
      if (!rec.recording) {
        await rec.start();
        return;
      }
      const { uri, seconds } = await rec.stop();
      setBusy('transcribing');
      const res = await api.transcribe(uri);
      setTranscript(res.transcript);
      setDuration(res.duration_seconds || seconds);
    } catch (e) {
      setError(e);
    } finally {
      setBusy('');
    }
  };

  const mark = async () => {
    setError(null);
    setBusy('marking');
    try {
      const words = transcript.trim().split(/\s+/).filter(Boolean).length;
      const res = await api.evaluateSpeaking({ user_id: userId, set_id: setId, part, mode: 'learn', prompt, transcript, duration_seconds: duration || Math.max(10, words / 2.2) });
      setReport(res.report);
    } catch (e) {
      setError(e);
    } finally {
      setBusy('');
    }
  };

  return (
    <Stack gap={14}>
      {!typing ? (
        <Card tone="muted" style={{ alignItems: 'center', gap: 14, paddingVertical: 24 }}>
          <Pressable
            onPress={toggle}
            accessibilityRole="button"
            accessibilityLabel={rec.recording ? 'Stop recording' : 'Start recording'}
            style={{ width: 84, height: 84, borderRadius: 42, backgroundColor: rec.recording ? c.danger : c.primary, alignItems: 'center', justifyContent: 'center', boxShadow: rec.recording ? '0 0 0 10px rgba(194,58,58,0.18)' : '0 10px 24px rgba(67,56,202,0.35)' } as any}
          >
            <Feather name={rec.recording ? 'square' : 'mic'} size={30} color="#fff" />
          </Pressable>
          <Txt v="title">{rec.recording ? `Recording ${fmt(rec.seconds)}${targetSeconds ? ` / aim for ${fmt(targetSeconds)}` : ''}` : busy === 'transcribing' ? 'Turning your voice into text…' : transcript ? 'Record again' : 'Tap the circle and speak'}</Txt>
          <Row gap={10} wrap>
            <Button label={rec.recording ? 'Stop and use this' : 'Start recording'} icon={rec.recording ? 'square' : 'mic'} onPress={toggle} loading={busy === 'transcribing'} />
            <Button label="Type instead" variant="ghost" onPress={() => setTyping(true)} />
          </Row>
        </Card>
      ) : (
        <Button label="Use the microphone instead" variant="ghost" size="sm" icon="mic" onPress={() => setTyping(false)} />
      )}

      {(transcript || typing) ? (
        <Input label={typing ? 'Type your answer' : 'What we heard (you can fix it)'} value={transcript} onChangeText={setTranscript} multiline placeholder="Your answer…" />
      ) : null}
      {error ? <ErrorView error={error} /> : null}
      {allowMark && transcript.trim().length > 0 ? (
        <Button label="Get my band estimate" icon="award" loading={busy === 'marking'} onPress={mark} />
      ) : null}
      {allowMark ? <Txt v="small" faint>Marking uses one of your daily AI marks. Pronunciation is not scored.</Txt> : null}
      {report ? <SpeakingReportView report={report} /> : null}
    </Stack>
  );
}
