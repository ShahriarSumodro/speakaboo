import { Platform } from 'react-native';
import { createAudioPlayer, setAudioModeAsync } from 'expo-audio';
import { storage } from './storage';

/** Tiny UI sounds (made by scripts/make_sounds.py). Quiet by design: a tick for taps, a rising ding for right,
 * a soft low note for wrong, and a short fanfare when a class or session is finished. */
export type SoundName = 'tap' | 'select' | 'flip' | 'reveal' | 'correct' | 'wrong' | 'locked' | 'recStart' | 'recStop' | 'complete';
type Name = SoundName;

const files: Record<Name, number> = {
  tap: require('../../assets/sounds/tap.wav'),
  select: require('../../assets/sounds/select.wav'),
  flip: require('../../assets/sounds/flip.wav'),
  reveal: require('../../assets/sounds/reveal.wav'),
  correct: require('../../assets/sounds/correct.wav'),
  wrong: require('../../assets/sounds/wrong.wav'),
  locked: require('../../assets/sounds/locked.wav'),
  recStart: require('../../assets/sounds/rec_start.wav'),
  recStop: require('../../assets/sounds/rec_stop.wav'),
  complete: require('../../assets/sounds/complete.wav'),
};
const volume: Record<Name, number> = { tap: 0.5, select: 0.5, flip: 0.5, reveal: 0.55, correct: 0.8, wrong: 0.6, locked: 0.6, recStart: 0.6, recStop: 0.6, complete: 0.9 };

let enabled = true;
let ready = false;
const players: Partial<Record<Name, ReturnType<typeof createAudioPlayer>>> = {};

storage.get('sound_off').then((v) => { enabled = v !== '1'; });

export const soundEnabled = () => enabled;
export async function setSoundEnabled(on: boolean) {
  enabled = on;
  await storage.set('sound_off', on ? '0' : '1');
}

function play(name: Name) {
  if (!enabled) return;
  try {
    if (!ready) {
      ready = true;
      if (Platform.OS !== 'web') setAudioModeAsync({ playsInSilentMode: true, interruptionMode: 'mixWithOthers' }).catch((e) => console.warn('sound mode', e));
    }
    let p = players[name];
    if (!p) {
      p = createAudioPlayer(files[name]);
      p.volume = volume[name];
      players[name] = p;
    }
    p.seekTo(0).catch(() => undefined);
    p.play();
  } catch (e) {
    console.warn('sound failed', name, e); // a missing sound must never break learning
  }
}

export const sfx = {
  tap: () => play('tap'),
  select: () => play('select'),
  flip: () => play('flip'),
  reveal: () => play('reveal'),
  correct: () => play('correct'),
  wrong: () => play('wrong'),
  locked: () => play('locked'),
  recStart: () => play('recStart'),
  recStop: () => play('recStop'),
  complete: () => play('complete'),
  /** Play a sound even when sounds are switched off (for the preview buttons in Me). */
  preview: (name: Name) => { const was = enabled; enabled = true; play(name); enabled = was; },
};
