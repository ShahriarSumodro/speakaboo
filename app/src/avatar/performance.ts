/**
 * The character's timeline on a screen. The server sends a "performance" (voice, mouth track, gestures, states) with a
 * start time on the SERVER clock. A Director turns that into "what should the character look like right now", so a
 * phone, the website and a physical display all show the same thing at the same moment.
 * No UI code here (src/lib-style rule): it is plain TypeScript and unit-tested.
 */

import { Emotion, isEmotion, NEUTRAL } from './emotion';
import { LipShape, LipTrack, SHAPES } from './visemes';

export type AvatarState = 'idle' | 'listening' | 'thinking' | 'speaking';
export type GestureName = 'wave' | 'walk_in' | 'hold_on' | 'fun_fact' | 'excited' | 'celebrate' | 'sigh' | 'adjust_glasses' | 'adjust_tie' | 'laugh' | 'tilt' | 'nod';

export interface Performance {
  id: string;
  conversation_id: string;
  character_id: string;
  kind: 'welcome' | 'reply' | string;
  text: string;
  start_at_ms: number;
  audio_offset_ms: number;
  duration_ms: number;
  events: { t: number; state: string }[];
  gestures: { t: number; gesture: string }[];
  mouth: { fps: number; offset_ms: number; values: number[] };
  audio?: string[];
  emotion?: { name: string; level: number }; // how the character feels while saying this line
}

export const GESTURE_MS: Record<GestureName, number> = {
  wave: 1700,
  walk_in: 1100,
  hold_on: 1500,
  fun_fact: 1700,
  excited: 1300,
  celebrate: 1900,
  sigh: 1600,
  adjust_glasses: 1300,
  adjust_tie: 1300,
  laugh: 1600,
  tilt: 1300,
  nod: 900,
};

export interface RigFrame {
  present: boolean; // the character has walked into the room
  walkIn: number; // 0..1 while walking in, 1 afterwards
  state: AvatarState;
  mouth: number; // 0..1
  gestures: { name: GestureName; p: number }[]; // gestures happening now, p = how far through (0..1)
  speaking: boolean;
  emotion?: Emotion;
  lips?: LipShape; // which shape the lips make right now
}

/** How long a feeling stays on the face after the line ends (ms). */
export const AFTERGLOW_MS = 3500;

/** Measures how far this device's clock is from the server's, using the quickest round trip seen. */
export class ClockSync {
  offsetMs = 0; // serverNow = localNow + offsetMs
  private bestRtt = Infinity;
  sample(sentLocalMs: number, serverMs: number, receivedLocalMs: number) {
    const rtt = receivedLocalMs - sentLocalMs;
    if (rtt < 0 || rtt > this.bestRtt) return;
    this.bestRtt = rtt;
    this.offsetMs = serverMs + rtt / 2 - receivedLocalMs;
  }
  serverNow(localMs: number) {
    return localMs + this.offsetMs;
  }
  toLocal(serverMs: number) {
    return serverMs - this.offsetMs;
  }
}

const known = (g: string): g is GestureName => g in GESTURE_MS;

export class Director {
  readonly clock = new ClockSync();
  private perf: Performance | null = null;
  private localStart = 0; // when the performance began on this device (ms)
  private queue: { perf: Performance; start: number }[] = []; // later pieces of the same reply, waiting their turn
  private live: AvatarState = 'idle';
  private shownAt: number | null = null; // when the character walked in
  private forcedPresent = false;
  private seen = new Set<string>();
  private reading: { id: string; ms: number } | null = null; // expected length of a device-voice line
  private lipTrack: { id: string; track: LipTrack } | null = null;
  private mood: { emotion: Emotion; until: number } | null = null;

  /** True the first time a performance id is offered, so the same line arriving twice only plays once. */
  isNew(id: string) {
    if (this.seen.has(id)) return false;
    this.seen.add(id);
    return true;
  }

  /** Play a performance. `localStartMs` lets the caller align it with the moment the voice actually starts. */
  play(perf: Performance, localStartMs?: number) {
    this.perf = perf;
    this.localStart = localStartMs ?? this.clock.toLocal(perf.start_at_ms);
    this.queue = [];
    this.live = 'idle';
  }

  /** One piece of a streamed reply: plays when its start time comes, right after the previous piece. */
  queueSegment(perf: Performance, localStartMs?: number) {
    const start = localStartMs ?? this.clock.toLocal(perf.start_at_ms);
    this.live = 'idle';
    if (!this.perf) {
      this.perf = perf;
      this.localStart = start;
      return;
    }
    this.queue.push({ perf, start });
    this.queue.sort((a, b) => a.start - b.start);
  }

  /**
   * The sound of a line has really started: move its timeline to match. A phone takes a moment (sometimes half a second)
   * between "play" and sound, and the lips must follow the sound, not the request.
   */
  sync(perf: Performance, localStartMs: number) {
    const later = this.queue.filter((q) => q.perf.id !== perf.id && q.start > localStartMs);
    this.perf = perf;
    this.localStart = localStartMs;
    this.queue = later;
    this.live = 'idle';
  }

  /** A line spoken by the device's own voice, whose length we cannot know: talk until `finish` says it is over. */
  speakUntilDone(perf: Performance, localStartMs: number) {
    const events = [{ t: 0, state: 'speaking' }];
    this.sync({ ...perf, events, duration_ms: Math.max(perf.duration_ms, 600) * 3, mouth: { ...perf.mouth, values: [] }, audio_offset_ms: 0 }, localStartMs);
    this.reading = { id: perf.id, ms: Math.max(600, perf.duration_ms) };
  }

  finish(id: string) {
    if (this.perf?.id === id) this.perf = null;
  }

  /** The learner is talking or the character is thinking (not part of a performance). */
  setLive(state: AvatarState) {
    this.live = state;
    if (state !== 'idle' && this.perf) { this.perf = null; this.queue = []; } // a new turn starts: drop the finished line
  }

  /** With no welcome performance (offline), still show the character. */
  showNow() {
    this.forcedPresent = true;
  }

  get current() {
    return this.perf;
  }

  frame(nowMs: number): RigFrame {
    while (this.queue.length && nowMs >= this.queue[0].start) { // the next piece of the reply has begun
      const next = this.queue.shift()!;
      this.perf = next.perf;
      this.localStart = next.start;
    }
    const perf = this.perf;
    const t = perf ? nowMs - this.localStart : -1;
    const started = !!perf && t >= 0;
    const walkGesture = started && perf!.gestures.find((g) => g.gesture === 'walk_in');
    let walkIn = 1;
    let present = true;
    if (walkGesture) {
      walkIn = Math.min(1, Math.max(0, (t - walkGesture.t) / GESTURE_MS.walk_in));
      if (this.shownAt === null) this.shownAt = nowMs;
    } else if (this.shownAt === null) {
      // The very first line is a welcome that walks in; until it starts, the room is empty (or show him after a wait).
      const waitingForWelcome = !this.forcedPresent && (!perf || perf.gestures.some((g) => g.gesture === 'walk_in'));
      present = !waitingForWelcome;
      walkIn = present ? 1 : 0;
    }
    if (walkGesture) present = true;

    let state: AvatarState = this.live;
    let mouth = 0;
    const gestures: RigFrame['gestures'] = [];
    let speaking = false;
    let lips = SHAPES.rest;
    if (perf && started) {
      state = 'idle';
      for (const e of perf.events) if (t >= e.t) state = (['idle', 'listening', 'thinking', 'speaking'].includes(e.state) ? e.state : 'idle') as AvatarState;
      speaking = state === 'speaking';
      const m = perf.mouth;
      if (speaking && m.values.length) {
        const f = ((t - m.offset_ms) / 1000) * m.fps;
        if (f >= 0) {
          const i = Math.floor(f);
          const a = m.values[i] ?? 0;
          const b = m.values[i + 1] ?? a;
          mouth = (a + (b - a) * (f - i)) / 100;
        }
      } else if (speaking) {
        mouth = 0.35 + 0.3 * Math.abs(Math.sin(t / 120)); // no audio track: a plausible talking motion
      }
      if (speaking) {
        if (this.lipTrack?.id !== perf.id) this.lipTrack = { id: perf.id, track: new LipTrack(perf.text, perf.mouth.values) };
        const expected = this.reading?.id === perf.id ? this.reading.ms : perf.duration_ms;
        lips = this.lipTrack.track.at(((t - perf.mouth.offset_ms) / 1000) * perf.mouth.fps, t / Math.max(1, expected));
      }
      const e = perf.emotion;
      if (e && isEmotion(e.name)) this.mood = { emotion: { name: e.name, level: e.level }, until: this.localStart + perf.duration_ms + AFTERGLOW_MS };
      else this.mood = null;
      for (const g of perf.gestures) {
        if (!known(g.gesture)) continue;
        const p = (t - g.t) / GESTURE_MS[g.gesture];
        if (p >= 0 && p <= 1) gestures.push({ name: g.gesture, p });
      }
      if (t > perf.duration_ms + 400) this.perf = null;
    }
    // the feeling lingers a moment after the words, fading out
    let emotion = NEUTRAL;
    if (this.mood && nowMs < this.mood.until) {
      const fade = Math.min(1, (this.mood.until - nowMs) / 1200);
      emotion = { name: this.mood.emotion.name, level: this.mood.emotion.level * fade };
    }
    return { present, walkIn, state, mouth, gestures, speaking, emotion, lips };
  }
}
