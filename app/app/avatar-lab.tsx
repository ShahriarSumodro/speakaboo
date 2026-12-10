import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Pressable, ScrollView, View } from 'react-native';
import { useLocalSearchParams } from 'expo-router';
import * as Speech from 'expo-speech';
import { AvatarStage } from '../src/avatar/AvatarStage';
import { Director, GESTURE_MS, GestureName } from '../src/avatar/performance';
import { EmotionName, EMOTIONS, isEmotion } from '../src/avatar/emotion';
import { Txt } from '../src/ui';
import { radius, useTheme } from '../src/theme';

const LINES: Record<EmotionName, string> = {
  neutral: 'Tell me about your day. What did you do this morning?',
  happy: 'Wow, that was brilliant! I am so proud of you.',
  sad: 'Oh, I am sorry. That sounds really hard for you.',
  angry: 'Grr! That is so unfair. Those tricky English verbs again!',
  surprised: 'What? Really? You did that all by yourself?',
  afraid: 'Oh no, a big spider! I am a little bit scared.',
};
const GESTURES = (Object.keys(GESTURE_MS) as GestureName[]).filter((g) => g !== 'walk_in');
const WHO = [{ style: 'toy_cowboy' as const, id: 'dr_theo', name: 'Sheriff Dusty' }, { style: 'pixel_block' as const, id: 'zappo', name: 'Zappo' }];

/** Try every expression, gesture and way of talking on both characters, without a conversation or the AI. */
export default function AvatarLab() {
  const { c } = useTheme();
  const params = useLocalSearchParams<{ character?: string; emotion?: string; talk?: string; gesture?: string; bare?: string; freeze?: string }>();
  const [who, setWho] = useState(params.character === 'zappo' ? 1 : 0);
  const [emotion, setEmotion] = useState<EmotionName>(isEmotion(params.emotion) ? params.emotion : 'neutral');
  const director = useMemo(() => {
    const d = new Director();
    if (params.freeze && params.gesture) { // hold a gesture at its peak, to look at it (or screenshot it)
      const live = d.frame.bind(d);
      d.frame = (now: number) => ({ ...live(now), gestures: [{ name: params.gesture as GestureName, p: 0.5 }] });
    }
    return d;
  }, [who, params.freeze, params.gesture]);

  const play = useCallback((feel: EmotionName, talk: boolean, gesture?: GestureName) => {
    const text = LINES[feel];
    const words = text.split(' ').length;
    const talkMs = words * 360;
    // a loudness track shaped like speech: a bump per syllable, a gap after punctuation
    const values: number[] = [];
    for (const word of text.split(' ')) {
      const frames = Math.max(4, Math.round(word.length * 1.8));
      for (let i = 0; i < frames; i++) values.push(Math.round(35 + 60 * Math.abs(Math.sin((i / frames) * Math.PI * Math.ceil(word.length / 3)))));
      values.push(...(/[.,!?]$/.test(word) ? [0, 0, 0, 0, 0, 0, 0] : [8]));
    }
    director.showNow();
    director.play({
      id: `lab-${Date.now()}`, conversation_id: 'lab', character_id: WHO[who].id, kind: 'reply', text, start_at_ms: 0, audio_offset_ms: 0,
      duration_ms: talk ? Math.max(talkMs, values.length * 40) : 600_000,
      events: [{ t: 0, state: talk ? 'speaking' : 'idle' }],
      gestures: gesture ? [{ t: 300, gesture }] : [],
      mouth: { fps: 25, offset_ms: 0, values: talk ? values : [] },
      emotion: { name: feel, level: 1 },
    }, Date.now());
    if (talk && !params.bare) {
      Speech.stop();
      Speech.speak(text, { language: 'en-US', pitch: who === 1 ? 1.7 : 0.95, rate: 1 });
    }
  }, [director, who, params.bare]);

  useEffect(() => {
    play(emotion, params.talk === '1', params.gesture as GestureName | undefined);
  }, [director]); // eslint-disable-line react-hooks/exhaustive-deps

  const Chip = ({ label, on, press }: { label: string; on?: boolean; press: () => void }) => (
    <Pressable accessibilityRole="button" accessibilityState={{ selected: !!on }} onPress={press} style={{ paddingHorizontal: 12, paddingVertical: 8, borderRadius: radius.lg, backgroundColor: on ? c.primary : c.surfaceMuted }}>
      <Txt v="small" color={on ? '#fff' : c.text}>{label.replace('_', ' ')}</Txt>
    </Pressable>
  );
  const row = { flexDirection: 'row' as const, flexWrap: 'wrap' as const, gap: 8 };

  return (
    <View style={{ flex: 1 }}>
      <View style={{ flex: 3 }}>
        <AvatarStage key={who} style={WHO[who].style} director={director} name={WHO[who].name} />
      </View>
      {params.bare ? null : (
        <ScrollView style={{ flex: 2 }} contentContainerStyle={{ padding: 12, gap: 12 }}>
          <View style={row}>{WHO.map((w, i) => <Chip key={w.id} label={w.name} on={i === who} press={() => setWho(i)} />)}</View>
          <Txt v="label">Feeling</Txt>
          <View style={row}>{EMOTIONS.map((e) => <Chip key={e} label={e} on={e === emotion} press={() => { setEmotion(e); play(e, false); }} />)}</View>
          <View style={row}><Chip label="Say a line with this feeling" press={() => play(emotion, true)} /></View>
          <Txt v="label">Gesture</Txt>
          <View style={row}>{GESTURES.map((g) => <Chip key={g} label={g} press={() => play(emotion, false, g)} />)}</View>
        </ScrollView>
      )}
    </View>
  );
}
