import { describe, expect, it } from 'vitest';
import { ClockSync, Director, Performance } from '../src/avatar/performance';

const perf = (over: Partial<Performance> = {}): Performance => ({
  id: 'p1',
  conversation_id: 'c',
  character_id: 'dr_theo',
  kind: 'reply',
  text: 'Fun fact! Hello?',
  start_at_ms: 10_000,
  audio_offset_ms: 0,
  duration_ms: 2000,
  events: [{ t: 0, state: 'speaking' }, { t: 2000, state: 'idle' }],
  gestures: [{ t: 500, gesture: 'fun_fact' }],
  mouth: { fps: 25, offset_ms: 0, values: [0, 100, 50, 0] },
  ...over,
});

describe('ClockSync', () => {
  it('keeps the quickest round trip and converts both ways', () => {
    const c = new ClockSync();
    c.sample(1000, 5100, 1200); // rtt 200 -> server 5000 at local 1100 ... offset 4000
    c.sample(2000, 6500, 2600); // slower, ignored
    expect(c.offsetMs).toBe(5100 + 100 - 1200);
    expect(c.toLocal(c.serverNow(777))).toBe(777);
  });
});

describe('Director', () => {
  it('shows what the server timeline says at a given moment, the same on every screen', () => {
    const d = new Director();
    d.clock.offsetMs = 0;
    d.play(perf());
    expect(d.frame(9_900).speaking).toBe(false); // not started yet
    const mid = d.frame(10_040); // frame 1 of the mouth track: fully open
    expect(mid.speaking && mid.state === 'speaking').toBe(true);
    expect(mid.mouth).toBeCloseTo(1, 1);
    expect(d.frame(10_600).gestures.map((g) => g.name)).toEqual(['fun_fact']);
    expect(d.frame(12_100).state).toBe('idle');
  });

  it('applies the clock gap between this device and the server', () => {
    const phone = new Director();
    const display = new Director();
    phone.clock.offsetMs = 250; // the phone is 250 ms behind the server
    display.clock.offsetMs = -100; // the display is 100 ms ahead
    phone.play(perf());
    display.play(perf());
    // the same server moment (10 040) seen from each device's own clock
    expect(phone.frame(10_040 - 250).mouth).toBeCloseTo(display.frame(10_040 + 100).mouth, 5);
  });

  it('keeps the room empty until the welcome walks in, then walks in over its duration', () => {
    const d = new Director();
    expect(d.frame(0).present).toBe(false);
    d.play(perf({ kind: 'welcome', gestures: [{ t: 0, gesture: 'walk_in' }] }));
    expect(d.frame(9_000).present).toBe(false);
    const half = d.frame(10_550);
    expect(half.present && half.walkIn > 0.3 && half.walkIn < 0.7).toBe(true);
    expect(d.frame(11_500).walkIn).toBe(1);
  });

  it('shows him anyway if there is no welcome, plays a line once, and follows live states', () => {
    const d = new Director();
    d.showNow();
    expect(d.frame(0).present).toBe(true);
    expect(d.isNew('a')).toBe(true);
    expect(d.isNew('a')).toBe(false);
    d.setLive('listening');
    expect(d.frame(1).state).toBe('listening');
  });
});

import { approach, restPose, targetPose } from '../src/avatar/pose';

describe('pose', () => {
  const frame = (over: object = {}) => ({ present: true, walkIn: 1, state: 'idle' as const, mouth: 0, gestures: [], speaking: false, ...over });
  it('opens the jaw with the voice and shuts it in silence', () => {
    expect(targetPose(frame({ state: 'speaking', speaking: true, mouth: 0.9 }), 1).open).toBeGreaterThan(0.8);
    expect(targetPose(frame({ state: 'speaking', speaking: true, mouth: 0 }), 1).open).toBe(0);
  });
  it('raises both arms to celebrate and lifts one finger for a fun fact', () => {
    const c = targetPose(frame({ gestures: [{ name: 'celebrate', p: 0.4 }] }), 1);
    expect(c.armL.sx).toBeLessThan(-1.2); expect(c.armR.sx).toBeLessThan(-1.2);
    const f = targetPose(frame({ gestures: [{ name: 'fun_fact', p: 0.5 }] }), 1);
    expect(f.armR.point).toBeGreaterThan(0.9); expect(f.armL.point).toBe(0);
  });
  it('walks in from the back of the room and ends at the centre', () => {
    expect(targetPose(frame({ walkIn: 0.1 }), 1).bodyZ).toBeLessThan(-1.5);
    expect(targetPose(frame({ walkIn: 1 }), 1).bodyZ).toBe(0);
  });
  it('moves smoothly toward a target without overshooting', () => {
    const cur = restPose();
    const target = { ...restPose(), open: 1 };
    approach(cur, target, 0.016);
    expect(cur.open).toBeGreaterThan(0.3); expect(cur.open).toBeLessThanOrEqual(1);
  });
});

import { Vad } from '../src/avatar/vad';

describe('Vad (hands-free turn taking)', () => {
  const run = (vad: Vad, levels: number[], step = 80) => {
    const events: string[] = [];
    levels.forEach((l, i) => { const e = vad.push(l, i * step); if (e) events.push(`${e}@${i * step}`); });
    return events;
  };
  const quiet = Array(8).fill(-58);
  const talk = (n: number) => Array(n).fill(-25);
  const hush = (n: number) => Array(n).fill(-58);

  it('starts when you speak and ends after a pause', () => {
    const e = run(new Vad(), [...quiet, ...talk(15), ...hush(20)]);
    expect(e[0].startsWith('speech_start')).toBe(true);
    expect(e[1].startsWith('speech_end')).toBe(true);
  });
  it('ignores a cough or a bump', () => {
    const e = run(new Vad(), [...quiet, ...talk(3), ...hush(20)]);
    expect(e.map((x) => x.split('@')[0])).toEqual(['speech_start', 'discard']);
  });
  it('does not end the turn on a short pause between words', () => {
    const e = run(new Vad(), [...quiet, ...talk(10), ...hush(7), ...talk(10), ...hush(20)]);
    expect(e.filter((x) => x.startsWith('speech_end'))).toHaveLength(1);
  });
  it('hears you even if you start talking the instant listening begins', () => {
    const e = run(new Vad(), [...talk(15), ...hush(20)]);
    expect(e.map((x) => x.split('@')[0])).toEqual(['speech_start', 'speech_end']);
  });
  it('ends your turn in a moderately noisy room by comparing with your own voice', () => {
    const e = run(new Vad(), [...Array(8).fill(-45), ...Array(15).fill(-14), ...Array(20).fill(-36)]);
    expect(e.map((x) => x.split('@')[0])).toEqual(['speech_start', 'speech_end']);
  });
  it('adapts to a noisy room instead of hearing speech all the time', () => {
    const e = run(new Vad(), Array(60).fill(-38)); // steady fan noise
    expect(e).toEqual([]);
    expect(run(new Vad(), [...Array(8).fill(-38), ...Array(15).fill(-18), ...Array(20).fill(-38)])[0].startsWith('speech_start')).toBe(true);
  });
});

import { pixelPose } from '../src/avatar/pixelPose';

describe('pixelPose (2D block creature)', () => {
  const frame = (over: object = {}) => ({ present: true, walkIn: 1, state: 'idle' as const, mouth: 0, gestures: [], speaking: false, ...over });
  it('opens its mouth with the voice and closes it in silence', () => {
    expect(pixelPose(frame({ state: 'speaking', speaking: true, mouth: 0.8 }), 1, false).mouth).toBeCloseTo(0.8);
    expect(pixelPose(frame(), 1, false).mouth).toBe(0);
  });
  it('hops and sparks when it celebrates, and blinks', () => {
    const c = pixelPose(frame({ gestures: [{ name: 'celebrate', p: 0.4 }] }), 1, false);
    expect(c.sparks).toBeGreaterThan(0.5); expect(c.y).toBeLessThan(-1);
    expect(pixelPose(frame(), 1, true).eye).toBeLessThan(0.2);
  });
  it('hops in from the left and ends in the middle', () => {
    expect(pixelPose(frame({ walkIn: 0.05 }), 1, false).x).toBeLessThan(-50);
    expect(pixelPose(frame({ walkIn: 1 }), 1, false).x).toBe(0);
  });
});

describe('Director with a streamed reply', () => {
  it('plays queued pieces one after another at their own start times', () => {
    const d = new Director();
    d.clock.offsetMs = 0;
    const seg = (id: string, start: number) => ({ ...perfFor(id), start_at_ms: start });
    d.queueSegment(seg('a', 1000));
    d.queueSegment(seg('b', 3000));
    expect(d.frame(1500).speaking).toBe(true);
    expect(d.current?.id).toBe('a');
    d.frame(3100);
    expect(d.current?.id).toBe('b');
  });
});

function perfFor(id: string) {
  return { id, conversation_id: 'c', character_id: 'dr_theo', kind: 'reply', text: 'Hi there friend.', start_at_ms: 0, audio_offset_ms: 0, duration_ms: 1500, events: [{ t: 0, state: 'speaking' }, { t: 1500, state: 'idle' }], gestures: [], mouth: { fps: 25, offset_ms: 0, values: [50, 50] } };
}

import { EMOTIONS, feelingOf, FEELINGS } from '../src/avatar/emotion';
import { lipSequence, LipTrack } from '../src/avatar/visemes';
import { mouthOutline } from '../src/avatar/face';

describe('emotions on both characters', () => {
  const frame = (name: string, level = 1) => ({ present: true, walkIn: 1, state: 'idle' as const, mouth: 0, gestures: [], speaking: false, emotion: { name: name as any, level } });
  it('gives all five basic emotions a different face and body', () => {
    const five = EMOTIONS.filter((e) => e !== 'neutral');
    expect(five).toHaveLength(5);
    const theo = new Set(five.map((e) => { const p = targetPose(frame(e), 1); return [p.corner, p.browInner, p.lidTop, p.lean].map((v) => v.toFixed(1)).join(); }));
    const zappo = new Set(five.map((e) => { const p = pixelPose(frame(e), 1, false); return [p.corner, p.earL, p.armL].map((v) => v.toFixed(0)).join(); }));
    expect(theo.size).toBe(5);
    expect(zappo.size).toBe(5);
  });
  it('smiles when happy, frowns when sad, and scales with intensity', () => {
    expect(targetPose(frame('happy'), 1).corner).toBeGreaterThan(0.8);
    expect(targetPose(frame('sad'), 1).corner).toBeLessThan(-0.3);
    expect(pixelPose(frame('sad'), 1, false).corner).toBeLessThan(0);
    expect(feelingOf({ name: 'sad', level: 0.5 }).tears).toBeCloseTo(FEELINGS.sad.tears / 2);
  });
  it('lets a feeling linger after the line and then fade', () => {
    const d = new Director();
    d.clock.offsetMs = 0;
    d.play(perf({ emotion: { name: 'happy', level: 1 } }));
    expect(d.frame(10_500).emotion).toEqual({ name: 'happy', level: 1 });
    d.frame(12_500);
    expect(d.frame(13_000).emotion?.name).toBe('happy');
    expect(d.frame(30_000).emotion?.name).toBe('neutral');
  });
});

describe('lip shapes', () => {
  it('closes the lips on m/b/p and rounds them for oo', () => {
    expect(lipSequence('mama').map((s) => s.name)).toEqual(['mbp', 'a', 'mbp', 'a']);
    expect(lipSequence('zoo')[1].name).toBe('u');
  });
  it('does not run ahead through a silence', () => {
    const track = new LipTrack('ma oo', [50, 50, 0, 0, 0, 0, 0, 0, 50, 50]);
    expect(track.at(2)).toEqual(track.at(7)); // quiet frames hold the same place in the words
  });
  it('draws a wider gap when the jaw opens and none when the lips press', () => {
    const base = { corner: 0, wide: 0, round: 0, press: 0, bite: 0 };
    expect(mouthOutline({ ...base, open: 1 }).gap).toBeGreaterThan(0.6);
    expect(mouthOutline({ ...base, open: 1, press: 1 }).gap).toBeLessThan(0.15);
    expect(mouthOutline({ ...base, open: 0, corner: 1 }).innerTop[0][1]).toBeGreaterThan(mouthOutline({ ...base, open: 0, corner: -1 }).innerTop[0][1]);
  });
});

import { animePose, elbowFor, idleHabit } from '../src/avatar/animePose';

describe('anime Dr. Theo movement', () => {
  const frame = (over: object = {}) => ({ present: true, walkIn: 1, state: 'idle' as const, mouth: 0, gestures: [], speaking: false, ...over });
  const at = (name: string) => animePose(frame({ gestures: [{ name, p: 0.5 }] }), 2);
  it('puts the hand where the gesture needs it', () => {
    expect(at('wave').left.y).toBeLessThan(280);
    expect(at('fun_fact').left.shape).toBe('point');
    expect(at('celebrate').right.y).toBeLessThan(200);
    expect(at('adjust_tie').left.x).toBeCloseTo(182, -1);
    expect(animePose(frame({ state: 'thinking' }), 2).left.y).toBeLessThan(320); // to his chin
  });
  it('keeps the elbow hanging down when the hand is near the shoulder', () => {
    const { elbow } = elbowFor([128, 324], [100, 300], 112, 106, -1);
    expect(elbow[1]).toBeGreaterThan(324);
  });
  it('fidgets only now and then, and not while talking', () => {
    const share = Array.from({ length: 900 }, (_, i) => idleHabit(i / 10)).filter((h) => h.name !== 'none').length / 900;
    expect(share).toBeGreaterThan(0.1);
    expect(share).toBeLessThan(0.4);
  });
});
