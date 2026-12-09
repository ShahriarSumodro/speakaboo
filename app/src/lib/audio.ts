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

let current: { stop: () => void } | null = null;
export function stopAudio() {
  current?.stop();
  current = null;
}

/** Play WAV bytes from the server. Resolves when playback ends. */
export async function playWav(bytes: Uint8Array): Promise<void> {
  stopAudio();
  if (Platform.OS === 'web') {
    const url = URL.createObjectURL(new Blob([bytes as BlobPart], { type: 'audio/wav' }));
    const el = new Audio(url);
    await new Promise<void>((resolve, reject) => {
      current = { stop: () => { el.pause(); resolve(); } };
      el.onended = () => resolve();
      el.onerror = () => reject(new Error('The browser could not play this audio.'));
      el.play().catch(reject);
    });
    URL.revokeObjectURL(url);
    return;
  }
  await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: false });
  const file = new File(Paths.cache, `speakaboo-${Date.now()}.wav`);
  await file.write(bytes);
  const player = createAudioPlayer({ uri: file.uri });
  await new Promise<void>((resolve) => {
    current = { stop: () => { player.pause(); resolve(); } };
    const sub = player.addListener('playbackStatusUpdate', (s: any) => {
      if (s.didJustFinish) {
        sub.remove();
        resolve();
      }
    });
    player.play();
  });
  player.release();
  file.delete();
}

/** Microphone recording that works in the browser and on phones. */
export function useRecorder() {
  const recorder = useAudioRecorder(RecordingPresets.HIGH_QUALITY);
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

  return { recording, seconds, start, stop };
}
