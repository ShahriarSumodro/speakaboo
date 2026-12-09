import { sfx } from '../../src/lib/sound';
import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Pressable, ScrollView, Switch, View } from 'react-native';
import { Stack as RouterStack, useLocalSearchParams, useRouter } from 'expo-router';
import { Feather } from '@expo/vector-icons';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { api, ApiError, JOURNEY_COURSE_ID, TopicContent } from '../../src/api';
import { useAuth } from '../../src/auth';
import { useAsync } from '../../src/lib/useAsync';
import { speak, stopSpeaking } from '../../src/lib/audio';
import { Markdown, speakable } from '../../src/ui/Markdown';
import { QuestionCard } from '../../src/features/QuestionCard';
import { ResponseBox, SpeakAnswer } from '../../src/features/Speak';
import { Badge, Button, Card, Chip, Empty, ErrorView, Input, Loading, ProgressBar, Row, Stack, Txt } from '../../src/ui';
import { fonts, radius, space, useLayout, useTheme } from '../../src/theme';

const styleLabel = (s: string) => (s === 'scenario' ? 'Real-life story' : s === 'contrast' ? 'Wrong vs right' : 'Step by step');

type StepKey = 'welcome' | 'warmup' | 'lesson' | 'example' | 'guided' | 'words' | 'practice' | 'produce' | 'recap';
const stepMeta: Record<StepKey, { label: string; icon: React.ComponentProps<typeof Feather>['name'] }> = {
  welcome: { label: 'Welcome', icon: 'flag' },
  warmup: { label: 'Warm-up', icon: 'coffee' },
  lesson: { label: 'Lesson', icon: 'book-open' },
  example: { label: 'Worked example', icon: 'eye' },
  guided: { label: 'Try it with help', icon: 'life-buoy' },
  words: { label: 'Key words', icon: 'layers' },
  practice: { label: 'Practice', icon: 'check-square' },
  produce: { label: 'Your turn', icon: 'mic' },
  recap: { label: 'Recap', icon: 'award' },
};

export default function ClassPage() {
  const { topicId } = useLocalSearchParams<{ topicId: string }>();
  const router = useRouter();
  const { c } = useTheme();
  const { isWide } = useLayout();
  const { data, error, loading, reload } = useAsync(() => api.classContent(JOURNEY_COURSE_ID, topicId), [topicId]);
  const [step, setStep] = useState(0);
  const [correct, setCorrect] = useState<Record<string, boolean>>({});
  const [qi, setQi] = useState(0);
  const scroller = useRef<{ scrollTo: (o: { y: number; animated: boolean }) => void } | null>(null);
  const [styleIdx, setStyleIdx] = useState(0);
  const [page, setPage] = useState(0);
  useEffect(() => { scroller.current?.scrollTo({ y: 0, animated: false }); }, [qi, step, page]);
  const insets = useSafeAreaInsets();

  const steps = useMemo<StepKey[]>(() => {
    if (!data) return [];
    const p = data.class_plan;
    return (['welcome', p?.warmup ? 'warmup' : null, 'lesson', p?.worked_example ? 'example' : null, p?.guided?.length ? 'guided' : null, p?.flashcards?.length ? 'words' : null, data.questions.length ? 'practice' : null, p?.produce ? 'produce' : null, 'recap'].filter(Boolean) as StepKey[]);
  }, [data]);

  if (loading) return <Loading label="Opening your class…" />;
  if (error) {
    const locked = error instanceof ApiError && error.status === 402;
    const early = error instanceof ApiError && error.code === 'finish_previous';
    return (
      <View style={{ flex: 1, backgroundColor: c.bg, padding: space.lg }}>
        {early ? (
          <Empty icon="lock" title="Not yet" message={error.message} action="Back to the journey" onAction={() => router.replace('/journey')} />
        ) : locked ? (
          <Empty icon="lock" title="This class is part of the IELTS Pass" message="Part 1 (Days 1 to 14) is free. The pass unlocks the whole journey." action="See the IELTS Pass" onAction={() => router.replace('/paywall')} />
        ) : (
          <ErrorView error={error} onRetry={reload} />
        )}
      </View>
    );
  }
  if (!data) return null;

  const key = steps[step];
  const lessonPages = (data.explanations.length ? data.explanations[styleIdx % data.explanations.length].blocks : data.blocks).length;
  const answeredNow = Object.keys(correct).length;
  const curQ = data.questions[Math.min(qi, data.questions.length - 1)];
  const lastQ = qi >= data.questions.length - 1;
  // Practice is one question at a time; the single bottom button moves on once the current one is answered.
  const mustAnswer = key === 'practice' && !!curQ && !(curQ.group_id in correct);
  const forward = () => {
    stopSpeaking();
    if (key === 'practice' && !lastQ) setQi(qi + 1);
    else if (key === 'lesson' && page < lessonPages - 1) setPage(page + 1);
    else setStep(step + 1);
  };
  const back = () => {
    stopSpeaking();
    if (key === 'practice' && qi > 0) setQi(qi - 1);
    else if (key === 'lesson' && page > 0) setPage(page - 1);
    else if (step > 0) setStep(step - 1);
  };
  const last = step === steps.length - 1;
  const answered = Object.keys(correct).length;

  const body = (
    <View style={{ gap: space.lg }}>
      <View style={{ gap: 4 }}>
        <Txt v="label" color={c.primaryText}>{data.day ? `Day ${data.day} · ` : ''}{stepMeta[key].label}</Txt>
      </View>
      {key === 'welcome' && <Welcome data={data} />}
      {key === 'warmup' && <Warmup data={data} />}
      {key === 'lesson' && <Lesson data={data} idx={styleIdx} setIdx={setStyleIdx} page={page} setPage={setPage} />}
      {key === 'example' && <Example data={data} />}
      {key === 'guided' && <Guided data={data} />}
      {key === 'words' && <Words data={data} />}
      {key === 'practice' && (
        <Stack gap={16}>
          <Row style={{ justifyContent: 'space-between' }}>
            <Txt soft>Question {Math.min(qi + 1, data.questions.length)} of {data.questions.length}</Txt>
            <Row gap={5}>
              {data.questions.map((q, i) => (
                <View key={q.group_id} style={{ width: 8, height: 8, borderRadius: 4, backgroundColor: q.group_id in correct ? (correct[q.group_id] ? c.success : c.accent) : i === qi ? c.primary : c.line }} />
              ))}
            </Row>
          </Row>
          <QuestionCard key={data.questions[qi].group_id} q={data.questions[qi]} index={qi} courseId={JOURNEY_COURSE_ID} topicId={topicId} style={data.style} onAnswered={(g, ok) => setCorrect((m) => ({ ...m, [g]: ok }))} />
        </Stack>
      )}
      {key === 'produce' && <Produce data={data} />}
      {key === 'recap' && <Recap data={data} score={Object.values(correct).filter(Boolean).length} total={data.questions.length} answered={answered} />}
    </View>
  );

  return (
    <View style={{ flex: 1, backgroundColor: c.bg, flexDirection: isWide ? 'row' : 'column' }}>
      <RouterStack.Screen options={{ title: data.topic.title }} />
      {isWide ? (
        <View style={{ width: 260, padding: space.xl, gap: 6, borderRightWidth: 1, borderRightColor: c.line, backgroundColor: c.surface }}>
          <Txt v="label" faint style={{ marginBottom: 8 }}>This class</Txt>
          {steps.map((s, i) => (
            <Pressable key={s} onPress={() => setStep(i)} style={({ hovered }: any) => ({ flexDirection: 'row', alignItems: 'center', gap: 12, paddingVertical: 10, paddingHorizontal: 12, borderRadius: radius.md, backgroundColor: i === step ? c.primarySoft : hovered ? c.surfaceMuted : 'transparent' })}>
              <Feather name={i < step ? 'check-circle' : stepMeta[s].icon} size={18} color={i === step ? c.primaryText : i < step ? c.success : c.textFaint} />
              <Txt style={{ fontFamily: i === step ? fonts.semibold : fonts.medium, color: i === step ? c.primaryText : c.textSoft }}>{stepMeta[s].label}</Txt>
            </Pressable>
          ))}
        </View>
      ) : (
        <View style={{ paddingHorizontal: space.lg, paddingTop: 4, paddingBottom: 10, gap: 6 }}>
          <ProgressBar value={(step + 1) / steps.length} height={6} />
          <Txt v="small" faint>Step {step + 1} of {steps.length}</Txt>
        </View>
      )}
      <View style={{ flex: 1 }}>
        <ScrollView ref={scroller as React.Ref<any>} contentContainerStyle={{ padding: isWide ? space.xxl : space.lg, paddingBottom: 150 + insets.bottom, maxWidth: 820, width: '100%', alignSelf: 'center' }} keyboardShouldPersistTaps="handled">
          {body}
        </ScrollView>
        <View style={{ position: 'absolute', left: 0, right: 0, bottom: 0, backgroundColor: c.bg, borderTopWidth: 1, borderTopColor: c.line, padding: space.md, paddingBottom: space.md + insets.bottom, alignItems: 'center' }}>
          <Row style={{ width: '100%', maxWidth: 820, justifyContent: 'space-between' }}>
            <Button label="Back" variant="secondary" disabled={step === 0 && page === 0 && qi === 0} icon="arrow-left" onPress={back} />
            {last ? (
              <Button label="Finish class" icon="check" onPress={() => { sfx.complete(); router.replace('/journey'); }} />
            ) : (
              <Button label={mustAnswer ? 'Answer to continue' : key === 'practice' && !lastQ ? 'Next question' : 'Next'} icon="arrow-right" disabled={mustAnswer} onPress={forward} />
            )}
          </Row>
        </View>
      </View>
    </View>
  );
}

function Welcome({ data }: { data: TopicContent }) {
  const { c } = useTheme();
  return (
    <Stack gap={16}>
      <Txt v="display" style={{ fontSize: 34, lineHeight: 40 }}>{data.topic.title}</Txt>
      {data.topic.title_bn ? <Txt soft style={{ fontSize: 17 }}>{data.topic.title_bn}</Txt> : null}
      <Row gap={8} wrap>
        <Badge icon="clock" tone="muted" label={`${data.topic.estimated_minutes} min`} />
        {data.kind === 'checkpoint' ? <Badge icon="award" tone="accent" label="Checkpoint" /> : null}
      </Row>
      {data.class_plan?.can_do?.length ? (
        <Card tone="primary" style={{ gap: 10 }}>
          <Txt v="h2">By the end you can</Txt>
          {data.class_plan.can_do.map((t) => (
            <Row key={t} gap={10} align="flex-start">
              <Feather name="check-circle" size={18} color={c.primaryText} style={{ marginTop: 3 }} />
              <Txt style={{ flex: 1, lineHeight: 24 }}>{t}</Txt>
            </Row>
          ))}
        </Card>
      ) : null}
    </Stack>
  );
}

function Warmup({ data }: { data: TopicContent }) {
  const w = data.class_plan!.warmup!;
  const [pick, setPick] = useState('');
  return (
    <Stack gap={14}>
      <Txt v="h1">{w.prompt}</Txt>
      <Txt soft>Think first. There is no wrong answer here.</Txt>
      <Stack gap={8}>
        {w.options.map((o) => (
          <Chip key={o} label={o} selected={pick === o} onPress={() => { sfx.select(); setPick(o); }} />
        ))}
      </Stack>
      {pick ? (
        <Card tone="accent" style={{ gap: 6 }}>
          <Txt v="label">Here is the idea</Txt>
          <Txt style={{ lineHeight: 24 }}>{w.reveal}</Txt>
        </Card>
      ) : null}
    </Stack>
  );
}

const kindTone: Record<string, 'primary' | 'accent' | 'danger' | 'success' | 'muted'> = { rule: 'primary', example: 'success', mistake: 'danger', tip: 'accent' };

function Lesson({ data, idx, setIdx, page, setPage }: { data: TopicContent; idx: number; setIdx: (n: number) => void; page: number; setPage: (n: number) => void }) {
  const { c } = useTheme();
  const { profile } = useAuth();
  const [bn, setBn] = useState(profile?.bangla_help_enabled ?? true);
  const [reading, setReading] = useState(false);
  const styles = data.explanations.length ? data.explanations : [{ style: 'rule' as const, title: data.topic.title, blocks: data.blocks }];
  const cur = styles[idx % styles.length];
  const b = cur.blocks[Math.min(page, cur.blocks.length - 1)];

  const read = async () => {
    if (reading) {
      stopSpeaking();
      setReading(false);
      return;
    }
    setReading(true);
    await speak(`${b.title ? b.title + '. ' : ''}${speakable(b.body_md)}`, { rate: 0.9 });
    setReading(false);
  };
  const another = () => {
    stopSpeaking();
    setReading(false);
    setPage(0);
    setIdx((idx + 1) % styles.length);
  };

  return (
    <Stack gap={14}>
      <Txt v="h1">{cur.title}</Txt>
      <Row gap={6}>
        {cur.blocks.map((blk, i) => (
          <View key={blk.id} style={{ flex: 1, height: 5, borderRadius: 3, backgroundColor: i <= page ? c.primary : c.line }} />
        ))}
      </Row>
      <Row gap={4} wrap style={{ justifyContent: 'space-between' }}>
        <Row gap={2}>
          <Button label={reading ? 'Stop' : 'Listen'} icon={reading ? 'square' : 'volume-2'} variant="ghost" size="sm" onPress={read} />
          {styles.length > 1 ? <Button label="Another way" icon="refresh-cw" variant="ghost" size="sm" onPress={another} /> : null}
        </Row>
        <Row gap={8}>
          <Txt v="small" soft>Bangla</Txt>
          <Switch value={bn} onValueChange={setBn} trackColor={{ true: c.primary, false: c.line }} thumbColor="#FFFFFF" {...({ activeThumbColor: '#FFFFFF' } as any)} />
        </Row>
      </Row>
      <Card style={{ gap: 12, padding: space.xl, borderLeftWidth: 4, borderLeftColor: b.kind === 'mistake' ? c.danger : b.kind === 'tip' ? c.accent : b.kind === 'example' ? c.success : c.primary }}>
        <Badge label={b.kind.toUpperCase()} tone={kindTone[b.kind] ?? 'muted'} />
        {b.title ? <Txt v="h2">{b.title}</Txt> : null}
        <Markdown text={b.body_md} />
        {bn && b.body_bn ? <Txt soft style={{ lineHeight: 24 }}>{b.body_bn}</Txt> : null}
      </Card>
      <Txt v="small" faint>Explained as: {styleLabel(cur.style)}. If it does not click, tap Another way.</Txt>
    </Stack>
  );
}

function Example({ data }: { data: TopicContent }) {
  const e = data.class_plan!.worked_example!;
  return (
    <Stack gap={14}>
      <Txt v="h1">{e.title}</Txt>
      <Card tone="muted" style={{ gap: 6 }}>
        <Txt v="label" faint>The task</Txt>
        <Txt style={{ lineHeight: 24 }}>{e.task}</Txt>
      </Card>
      <Card tone="primary" style={{ gap: 6 }}>
        <Txt v="label">A model answer</Txt>
        <Markdown text={e.model} />
      </Card>
      {e.notes.length ? (
        <Card style={{ gap: 8 }}>
          <Txt v="h2">Why it works</Txt>
          {e.notes.map((n, i) => (
            <Row key={i} gap={10} align="flex-start">
              <Txt color="#E39B2D" style={{ fontFamily: fonts.bold }}>{i + 1}</Txt>
              <Txt style={{ flex: 1, lineHeight: 23 }}>{n}</Txt>
            </Row>
          ))}
        </Card>
      ) : null}
    </Stack>
  );
}

function Guided({ data }: { data: TopicContent }) {
  const steps = data.class_plan!.guided;
  const [hints, setHints] = useState<Record<number, number>>({});
  const [mine, setMine] = useState<Record<number, string>>({});
  return (
    <Stack gap={14}>
      <Txt soft>Short tasks. Type or say your own answer first, then open the hint, then compare with the answer.</Txt>
      {steps.map((g, i) => {
        const lvl = hints[i] ?? 0;
        return (
          <Card key={i} style={{ gap: 10 }}>
            <Txt v="title" style={{ lineHeight: 24 }}>{i + 1}. {g.prompt}</Txt>
            <ResponseBox value={mine[i] ?? ''} onChange={(v) => setMine((m) => ({ ...m, [i]: v }))} />
            {lvl >= 1 ? <Card tone="accent" padding={12}><Txt>Hint: {g.hint}</Txt></Card> : null}
            {lvl >= 2 ? <Card tone="success" padding={12}><Txt v="label">A good answer</Txt><Txt style={{ fontFamily: fonts.semibold }}>{g.answer}</Txt></Card> : null}
            {lvl < 2 ? <Button label={lvl === 0 ? 'Show a hint' : 'Show the answer'} variant="secondary" size="sm" onPress={() => { sfx.reveal(); setHints((h) => ({ ...h, [i]: lvl + 1 })); }} /> : null}
          </Card>
        );
      })}
    </Stack>
  );
}

function Words({ data }: { data: TopicContent }) {
  const cards = data.class_plan!.flashcards;
  const [flipped, setFlipped] = useState<Record<number, boolean>>({});
  const { c } = useTheme();
  return (
    <Stack gap={14}>
      <Txt soft>Tap a card to flip it.</Txt>
      <Row gap={12} wrap align="stretch">
        {cards.map((f, i) => (
          <Pressable key={i} onPress={() => { sfx.flip(); setFlipped((s) => ({ ...s, [i]: !s[i] })); }} style={{ flexGrow: 1, flexBasis: 240, minHeight: 130 }}>
            <Card tone={flipped[i] ? 'primary' : 'default'} style={{ flex: 1, justifyContent: 'center', gap: 6 }}>
              <Txt v="label" faint>{flipped[i] ? 'Meaning' : 'Word'}</Txt>
              <Txt v={flipped[i] ? 'body' : 'h2'} style={{ lineHeight: 24 }}>{flipped[i] ? f.back : f.front}</Txt>
              {flipped[i] && f.bn ? <Txt soft color={c.textSoft}>{f.bn}</Txt> : null}
            </Card>
          </Pressable>
        ))}
      </Row>
    </Stack>
  );
}

function Produce({ data }: { data: TopicContent }) {
  const p = data.class_plan!.produce!;
  const { c } = useTheme();
  const [text, setText] = useState('');
  const [ticked, setTicked] = useState<Record<number, boolean>>({});
  const [showModel, setShowModel] = useState(false);
  const words = text.trim().split(/\s+/).filter(Boolean).length;
  return (
    <Stack gap={16}>
      <Txt v="h1">{p.mode === 'speak' ? 'Your turn to speak' : 'Your turn to write'}</Txt>
      <Card tone="primary" style={{ gap: 6 }}>
        <Txt v="label">The task</Txt>
        <Txt style={{ lineHeight: 24, fontFamily: fonts.medium }}>{p.prompt}</Txt>
        {p.prep_seconds ? <Txt v="small" soft>Take about {p.prep_seconds} seconds to think first.</Txt> : null}
      </Card>
      {p.mode === 'speak' ? (
        <SpeakAnswer prompt={p.prompt} part={p.part || 'part1'} setId={`journey_day_${data.day}`} targetSeconds={p.target_seconds} allowMark={p.ai_mark} />
      ) : (
        <Stack gap={8}>
          <Input value={text} onChangeText={setText} multiline placeholder="Write here…" style={{ minHeight: 160 }} />
          <Txt v="small" color={p.min_words && words >= p.min_words ? c.success : c.textFaint}>{words} words{p.min_words ? ` · aim for ${p.min_words}+` : ''}</Txt>
        </Stack>
      )}
      <Card style={{ gap: 10 }}>
        <Txt v="h2">Check yourself</Txt>
        {p.checklist.map((item, i) => (
          <Pressable key={i} onPress={() => { sfx.select(); setTicked((t) => ({ ...t, [i]: !t[i] })); }}>
            <Row gap={10} align="flex-start">
              <Feather name={ticked[i] ? 'check-square' : 'square'} size={20} color={ticked[i] ? c.success : c.textFaint} />
              <Txt style={{ flex: 1, lineHeight: 23 }}>{item}</Txt>
            </Row>
          </Pressable>
        ))}
        {!p.ai_mark && p.mode === 'write' ? <Txt v="small" faint>Short tasks are self-checked. We do not give a band score to a few sentences.</Txt> : null}
      </Card>
      {p.model_answer ? (
        showModel ? (
          <Card tone="success" style={{ gap: 6 }}>
            <Txt v="label">A model answer</Txt>
            <Markdown text={p.model_answer} />
          </Card>
        ) : (
          <Button label="Show a model answer" variant="secondary" onPress={() => { sfx.reveal(); setShowModel(true); }} />
        )
      ) : null}
    </Stack>
  );
}

function Recap({ data, score, total, answered }: { data: TopicContent; score: number; total: number; answered: number }) {
  const plan = data.class_plan;
  const { c } = useTheme();
  return (
    <Stack gap={16}>
      <Txt v="h1">{answered >= total && total > 0 ? 'Class complete' : 'Nearly there'}</Txt>
      {total > 0 ? (
        <Card style={{ gap: 6 }}>
          <Txt v="label" faint>Practice</Txt>
          <Txt style={{ fontFamily: 'Fraunces_700Bold', fontSize: 40, color: c.primaryText }}>{score} / {total}</Txt>
          <Txt soft>{answered < total ? `Answer the remaining ${total - answered} on the Practice step to finish the day.` : 'correct on the first try. Every answer helped you learn.'}</Txt>
        </Card>
      ) : null}
      {plan ? (
        <Card tone="accent" style={{ gap: 8 }}>
          <Badge icon="bookmark" label="Added to your notebook" tone="accent" />
          <Txt v="title" style={{ lineHeight: 24 }}>{plan.notebook.rule}</Txt>
          {plan.notebook.rule_bn ? <Txt soft>{plan.notebook.rule_bn}</Txt> : null}
        </Card>
      ) : null}
      {plan?.hook ? (
        <Card tone="primary" style={{ gap: 4 }}>
          <Txt v="label">Tomorrow</Txt>
          <Txt style={{ lineHeight: 24 }}>{plan.hook}</Txt>
        </Card>
      ) : null}
    </Stack>
  );
}
