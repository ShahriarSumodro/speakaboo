import { sfx } from '../lib/sound';
import React, { useState } from 'react';
import { View } from 'react-native';
import { AnswerResult, api, ClassQuestion } from '../api';
import { speak, stopSpeaking } from '../lib/audio';
import { Badge, Button, Card, ErrorView, Icon, Input, Row, Stack, Txt } from '../ui';
import { Pressable } from 'react-native';
import { fonts, radius, useTheme } from '../theme';

export interface Result {
  correct: boolean;
  correct_answer: string;
  explanation: string;
}

export function QuestionCard({
  q,
  index,
  courseId,
  topicId,
  style,
  onAnswered,
}: {
  q: ClassQuestion;
  index: number;
  courseId: string;
  topicId: string;
  style: string;
  onAnswered?: (groupId: string, correct: boolean, result: AnswerResult) => void;
}) {
  const { c } = useTheme();
  const v = q.variant;
  const [text, setText] = useState('');
  const [picked, setPicked] = useState('');
  const [result, setResult] = useState<Result | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [playing, setPlaying] = useState(false);
  const [showScript, setShowScript] = useState(false);
  const [aiText, setAiText] = useState('');

  const submit = async (answer: string) => {
    if (result || busy) return;
    setBusy(true);
    setError(null);
    try {
      const r = await api.answer({ course_id: courseId, topic_id: topicId, group_id: q.group_id, variant_id: v.id, answer, style });
      setResult(r);
      setPicked(answer);
      if (r.correct) sfx.correct(); else sfx.wrong();
      onAnswered?.(q.group_id, r.correct, r);
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  };

  const explain = async (mode: string) => {
    setBusy(true);
    setError(null);
    try {
      const r = await api.explain({ course_id: courseId, topic_id: topicId, mode, group_id: q.group_id, variant_id: v.id, learner_answer: picked || text });
      setAiText(r.explanation);
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  };

  const play = async () => {
    setPlaying(true);
    await speak(v.audio_script, { rate: 0.9 });
    setPlaying(false);
  };

  const listening = !!v.audio_script;
  return (
    <Card style={{ gap: 14 }}>
      <Row gap={10}>
        <View style={{ width: 28, height: 28, borderRadius: 14, backgroundColor: c.primarySoft, alignItems: 'center', justifyContent: 'center' }}>
          <Txt v="small" color={c.primaryText} style={{ fontFamily: fonts.bold }}>{index + 1}</Txt>
        </View>
        <Badge label={listening ? 'Listening' : q.type === 'tfng' ? 'True / False / Not Given' : q.type === 'ynng' ? 'Yes / No / Not Given' : q.type === 'fill' ? 'Fill the gap' : 'Choose one'} tone="muted" icon={listening ? 'headphones' : undefined} />
      </Row>

      {listening ? (
        <Card tone="muted" style={{ gap: 10 }}>
          <Txt v="small" soft>In the exam you hear it once. Here you can replay it.</Txt>
          <Row gap={10} wrap>
            <Button label={playing ? 'Playing…' : result ? 'Play again' : 'Play the recording'} icon="volume-2" size="sm" disabled={playing} onPress={play} />
            {playing ? <Button label="Stop" variant="ghost" size="sm" onPress={() => { stopSpeaking(); setPlaying(false); }} /> : null}
          </Row>
          {result ? (
            <Pressable onPress={() => setShowScript((s) => !s)} accessibilityRole="button">
              <Txt v="small" color={c.primaryText} style={{ fontFamily: fonts.semibold }}>{showScript ? 'Hide' : 'Show'} what was said</Txt>
            </Pressable>
          ) : null}
          {showScript ? <Txt soft style={{ lineHeight: 24 }}>{v.audio_script}</Txt> : null}
        </Card>
      ) : null}

      {v.passage ? (
        <View style={{ borderLeftWidth: 3, borderLeftColor: c.primary, paddingLeft: 14 }}>
          <Txt style={{ lineHeight: 25 }}>{v.passage}</Txt>
        </View>
      ) : null}
      <Txt v="title" style={{ lineHeight: 24 }}>{v.stem}</Txt>

      {q.type === 'fill' ? (
        <Row gap={10} align="flex-end">
          <View style={{ flex: 1 }}>
            <Input value={text} onChangeText={setText} editable={!result} placeholder="Your answer" autoCapitalize="none" onSubmitEditing={() => submit(text)} />
          </View>
          {!result ? <Button label="Check" disabled={!text.trim()} loading={busy} onPress={() => submit(text)} /> : null}
        </Row>
      ) : (
        <Stack gap={8}>
          {v.options.map((o) => {
            const chosen = picked === o;
            const right = result && o.toLowerCase() === result.correct_answer.toLowerCase();
            const wrong = result && chosen && !result.correct;
            return (
              <Pressable
                key={o}
                disabled={!!result || busy}
                onPress={() => submit(o)}
                accessibilityRole="button"
                accessibilityLabel={result ? `${o}${right ? ', the correct answer' : wrong ? ', your answer, not correct' : ''}` : o}
                accessibilityState={{ disabled: !!result || busy, selected: chosen }}
                style={({ hovered }: any) => ({
                  borderWidth: 1.5,
                  borderColor: right ? c.success : wrong ? c.danger : chosen ? c.primary : c.line,
                  backgroundColor: right ? c.successSoft : wrong ? c.dangerSoft : hovered && !result ? c.surfaceMuted : c.surface,
                  borderRadius: radius.md,
                  paddingVertical: 13,
                  paddingHorizontal: 16,
                })}
              >
                <Row gap={10} style={{ justifyContent: 'space-between' }}>
                  <Txt style={{ fontFamily: fonts.medium, flex: 1 }}>{o}</Txt>
                  {right ? <Icon name="check-circle" color={c.success} /> : wrong ? <Icon name="x-circle" color={c.danger} /> : null}
                </Row>
              </Pressable>
            );
          })}
        </Stack>
      )}

      {error ? <ErrorView error={error} /> : null}
      {result ? (
        <Card tone={result.correct ? 'success' : 'danger'} style={{ gap: 6 }}>
          <Row gap={8}>
            <Icon name={result.correct ? 'check-circle' : 'x-circle'} color={result.correct ? c.success : c.danger} />
            <Txt v="title" color={result.correct ? c.success : c.danger}>{result.correct ? 'Correct' : `Not quite. Answer: ${result.correct_answer}`}</Txt>
          </Row>
          <Txt style={{ lineHeight: 23 }}>{result.explanation}</Txt>
          <Row gap={8} wrap>
            <Button label="Explain simpler" variant="secondary" size="sm" disabled={busy} onPress={() => explain('simpler')} />
            <Button label="New examples" variant="secondary" size="sm" disabled={busy} onPress={() => explain('example')} />
            {!result.correct ? <Button label="Why was I wrong?" variant="secondary" size="sm" disabled={busy} onPress={() => explain('why_wrong')} /> : null}
          </Row>
          {aiText ? <Txt v="small" soft style={{ lineHeight: 21 }}>AI tutor: {aiText}</Txt> : null}
        </Card>
      ) : null}
    </Card>
  );
}
