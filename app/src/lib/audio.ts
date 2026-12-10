import { useCallback, useEffect, useRef, useState } from 'react';
import { Platform } from 'react-native';
import * as Speech from 'expo-speech';
import { AudioModule, RecordingPresets, createAudioPlayer, setAudioModeAsync, useAudioRecorder } from 'expo-audio';
import { File, Paths } from 'expo-file-system';
import { sfx } from './sound';

/** Speak text with the device's own voice (works offline, on the web and on phones). */
export function speak(text: string, opts: { rate?: number } = {}): Promise<void> {
  return new Promise((resolve) => {
    Speech.stop();
    Speech.speak(text, {
      language: 'en-GB',
      rate: opts.rate ?? 0.95,
      onDone: () => resolve(),
      onStopped: () => resolve(),
      onError: () => resolve(),
    });
  });
}
export const stopSpeaking = () => Speech.stop();

/** The most natural English voice this device offers (phones often default to the flattest one). */
let bestVoice: string | undefined;
Speech.getAvailableVoicesAsync()
  .then((voices) => {
    const english = voices.filter((v) => /^en[-_](GB|US)/i.test(v.language));
    const score = (v: (typeof voices)[number]) => (v.quality === 'Enhanced' ? 4 : 0) + (/natural|neural|premium|enhanced|network/i.test(`${v.identifier} ${v.name}`) ? 2 : 0) + (/GB/i.test(v.language) ? 1 : 0);
    bestVoice = english.sort((a, b) => score(b) - score(a))[0]?.identifier;
  })
  .catch((e) => console.warn('could not list device voices', e));

/** Speak with the device's own voice WITHOUT cutting off what is already being said (lines queue up). Free and offline:
 * the backup when the server voice is out of quota. Resolves when this line has been spoken (or stopped). */
export function speakQueued(text: string, opts: { pitch?: number; rate?: number } = {}, onSound?: () => void): Promise<void> {
  return new Promise((resolve) => {
    Speech.speak(text, {
      language: 'en-GB',
      voice: bestVoice,
      onStart: () => { onSound?.(); },
      pitch: opts.pitch ?? 1,
      rate: (opts.rate ?? 1) * 0.95,
      onDone: () => resolve(),
      onStopped: () => resolve(),
      onError: () => resolve(),
    });
  });
}

let current: { stop: () => void } | null = null;
export function stopAudio() {
  current?.stop();
  current = null;
}

/** A WAV clip that is loaded and ready, so `start()` begins playback at an exact moment (used to sync the character's lips). */
export interface PreparedClip {
  /** Resolves when playback ends; rejects if the browser blocks sound until the user taps. `onSound` fires once, when
   * sound is really coming out, with how far into the clip it already is. */
  start: (onSound?: (positionMs: number) => void) => Promise<void>;
  cancel: () => void;
}

export async function prepareWav(bytes: Uint8Array): Promise<PreparedClip> {
  if (Platform.OS === 'web') {
    const url = URL.createObjectURL(new Blob([bytes as BlobPart], { type: 'audio/wav' }));
    const el = new Audio(url);
    el.preload = 'auto';
    let finish: (() => void) | null = null;
    const done = () => { URL.revokeObjectURL(url); finish?.(); };
    return {
      start: (onSound) =>
        new Promise<void>((resolve, reject) => {
          finish = resolve;
          el.onplaying = () => { el.onplaying = null; onSound?.(el.currentTime * 1000); };
          el.onended = done;
          el.onerror = () => reject(new Error('The browser could not play this audio.'));
          current = { stop: () => { el.pause(); done(); } };
          el.play().catch(reject);
        }),
      cancel: () => { el.pause(); URL.revokeObjectURL(url); },
    };
  }
  await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: false });
  const file = new File(Paths.cache, `speakaboo-${Date.now()}-${Math.floor(Math.random() * 1e6)}.wav`);
  await file.write(bytes);
  const player = createAudioPlayer({ uri: file.uri }, { updateInterval: 40 }); // frequent, to catch the moment sound starts
  let resolveEnd: (() => void) | null = null;
  let released = false;
  const handle = { stop: () => { if (!released) { try { player.pause(); } catch (e) { console.warn('audio stop', e); } } resolveEnd?.(); } };
  const cleanup = () => {
    if (released) return; // cancel() and the end of playback both call this: release and delete only once
    released = true;
    if (current === handle) current = null; // stopAudio must never touch a player that has been released
    try { player.release(); } catch (e) { console.warn('audio release', e); }
    try { if (file.exists) file.delete(); } catch (e) { console.warn('audio cleanup', e); }
  };
  return {
    start: (onSound) =>
      new Promise<void>((resolve) => {
        resolveEnd = resolve;
        let heard = false;
        current = handle;
        const sub = player.addListener('playbackStatusUpdate', (st: any) => {
          if (!heard && st.playing && st.currentTime > 0) { heard = true; onSound?.(st.currentTime * 1000); }
          if (st.didJustFinish) { sub.remove(); resolve(); }
        });
        player.play();
      }).then(cleanup),
    cancel: () => { resolveEnd?.(); cleanup(); },
  };
}

/** Play WAV bytes from the server. Resolves when playback ends. */
export async function playWav(bytes: Uint8Array): Promise<void> {
  stopAudio();
  const clip = await prepareWav(bytes);
  await clip.start();
}

/** Microphone recording that works in the browser and on phones. */
export function useRecorder() {
  const recorder = useAudioRecorder({ ...RecordingPresets.HIGH_QUALITY, isMeteringEnabled: true });
  const [recording, setRecording] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => () => { if (timer.current) clearInterval(timer.current); }, []);

  const start = useCallback(async () => {
    stopAudio();
    stopSpeaking();
    const perm = await AudioModule.requestRecordingPermissionsAsync();
    if (!perm.granted) throw new Error('Microphone permission is off. Allow the microphone for Speakaboo in your browser or phone settings, then try again.');
    await setAudioModeAsync({ allowsRecording: true, playsInSilentMode: true });
    await recorder.prepareToRecordAsync();
    recorder.record();
    sfx.recStart();
    setSeconds(0);
    setRecording(true);
    timer.current = setInterval(() => setSeconds((s) => s + 1), 1000);
  }, [recorder]);

  const stop = useCallback(async (): Promise<{ uri: string; seconds: number }> => {
    if (timer.current) clearInterval(timer.current);
    await recorder.stop();
    sfx.recStop();
    setRecording(false);
    await setAudioModeAsync({ allowsRecording: false });
    const uri = recorder.uri;
    if (!uri) throw new Error('The recording was empty. Please try again.');
    return { uri, seconds };
  }, [recorder, seconds]);

  /** Live microphone level in dB (about -60 quiet room, -20 normal speech); null until recording. */
  const level = useCallback((): number | null => {
    if (!recording) return null;
    try {
      const m = recorder.getStatus().metering;
      return typeof m === 'number' ? m : null;
    } catch (e) {
      console.warn('metering unavailable', e);
      return null;
    }
  }, [recorder, recording]);

  /** Stop and throw the recording away (leaving the screen, ending the conversation). */
  const abort = useCallback(async () => {
    if (timer.current) clearInterval(timer.current);
    setRecording(false);
    try {
      await recorder.stop();
    } catch (e) {
      console.warn('recorder stop', e);
    }
  }, [recorder]);

  return { recording, seconds, start, stop, level, abort };
}
