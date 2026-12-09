import { useCallback, useEffect, useRef, useState } from 'react';
import { api, client } from '../api';
import { useAuth } from '../auth';
import { PreparedClip, prepareWav, stopAudio, useRecorder } from '../lib/audio';
import { storage } from '../lib/storage';
import { Director, Performance } from './performance';

const b64ToBytes = (b64: string) => Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));

/**
 * Connects a screen to the character: greets you when the app opens, keeps this screen's clock in step with the
 * server, plays every line (voice + lips + gestures) at the server's start time, and records your turns.
 * A physical display subscribes to the same stream, so both show the same thing at the same moment.
 */
export function useAvatar(characterId = 'dr_theo') {
  const { userId } = useAuth();
  const director = useRef(new Director()).current;
  const rec = useRecorder();
  const [phase, setPhase] = useState<'starting' | 'ready' | 'offline'>('starting');
  const [name, setName] = useState('');
  const [caption, setCaption] = useState('');
  const [heard, setHeard] = useState('');
  const [thinking, setThinking] = useState(false);
  const [needsTap, setNeedsTap] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const conversation = useRef<string | null>(null);
  const socket = useRef<WebSocket | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const clip = useRef<PreparedClip | null>(null);
  const last = useRef<{ perf: Performance; audio: string[] } | null>(null);
  const alive = useRef(true);

  const perform = useCallback(
    async (perf: Performance, audio?: string[]) => {
      if (!director.isNew(perf.id)) return; // the same line can arrive by two routes; it plays once
      last.current = { perf, audio: audio ?? [] };
      setCaption(perf.text);
      setThinking(false);
      if (timer.current) clearTimeout(timer.current);
      clip.current?.cancel();
      clip.current = null;
      if (!audio?.length) {
        director.play(perf); // another screen speaks (a device): animate silently on the shared clock
        return;
      }
      try {
        const prepared = await prepareWav(b64ToBytes(audio[0]));
        clip.current = prepared;
        const voiceAt = director.clock.toLocal(perf.start_at_ms + perf.audio_offset_ms);
        const wait = voiceAt - Date.now();
        const begin = () => {
          if (!alive.current) return;
          director.play(perf, Date.now() - perf.audio_offset_ms); // lips start the instant the voice does
          prepared.start().catch((e) => {
            console.warn('voice blocked', e);
            setNeedsTap(true); // browsers need one tap before they allow sound
          });
        };
        if (wait > 0) {
          director.play(perf, voiceAt - perf.audio_offset_ms);
          timer.current = setTimeout(begin, wait);
        } else begin();
      } catch (e) {
        console.warn('could not prepare the voice', e);
        director.play(perf);
      }
    },
    [director],
  );

  // Open the app -> the character greets you (or picks up your last conversation).
  useEffect(() => {
    alive.current = true;
    let cancelled = false;
    (async () => {
      const t0 = Date.now();
      try {
        const saved = await storage.get(`avatar_conversation_${characterId}`);
        const res = await api.avatarWelcome({ character_id: characterId, conversation_id: saved ?? undefined });
        if (cancelled) return;
        director.clock.sample(t0, res.server_time_ms, Date.now());
        conversation.current = res.conversation_id;
        await storage.set(`avatar_conversation_${characterId}`, res.conversation_id);
        setName(res.character.name);
        setPhase('ready');
        connect(res.conversation_id);
        await perform(res.performance, res.performance.audio);
      } catch (e) {
        if (cancelled) return;
        console.warn('avatar welcome failed', e);
        setError(e);
        setPhase('offline');
        director.showNow();
      }
    })();
    return () => {
      cancelled = true;
      alive.current = false;
      if (timer.current) clearTimeout(timer.current);
      clip.current?.cancel();
      socket.current?.close();
      stopAudio();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [characterId, userId]);

  function connect(conversationId: string, attempt = 0) {
    if (!alive.current || !client.token) return;
    const url = `${client.baseUrl.replace(/^http/, 'ws')}/api/avatar/stream?token=${encodeURIComponent(client.token)}&conversation_id=${encodeURIComponent(conversationId)}&audio=1`;
    const ws = new WebSocket(url);
    socket.current = ws;
    let pings: ReturnType<typeof setInterval> | null = null;
    let sent = 0;
    const ping = () => {
      sent = Date.now();
      if (ws.readyState === 1) ws.send(JSON.stringify({ type: 'ping' }));
    };
    ws.onopen = () => {
      ping();
      let n = 0;
      pings = setInterval(() => { ping(); if (++n === 4) { clearInterval(pings!); pings = setInterval(ping, 15000); } }, 400);
    };
    ws.onmessage = (ev) => {
      let m: any;
      try { m = JSON.parse(String(ev.data)); } catch { return; }
      if (m.type === 'pong') director.clock.sample(sent, m.server_time_ms, Date.now());
      else if (m.type === 'performance') perform(m as Performance, m.audio);
      else if (m.type === 'state' && ['listening', 'thinking', 'idle'].includes(m.state)) {
        director.setLive(m.state);
        setThinking(m.state === 'thinking');
      }
    };
    ws.onclose = () => {
      if (pings) clearInterval(pings);
      if (alive.current && socket.current === ws) setTimeout(() => connect(conversationId, attempt + 1), Math.min(8000, 800 * 2 ** attempt));
    };
    ws.onerror = () => ws.close();
  }

  const toggleTalk = useCallback(async () => {
    setError(null);
    try {
      if (!rec.recording) {
        if (timer.current) clearTimeout(timer.current);
        clip.current?.cancel();
        stopAudio();
        director.setLive('listening');
        await rec.start();
        return;
      }
      const { uri } = await rec.stop();
      director.setLive('thinking');
      setThinking(true);
      const res = await api.turn(conversation.current!, uri);
      setHeard(res.user_transcript);
      if (res.performance) await perform(res.performance, res.performance.audio);
      else setThinking(false);
    } catch (e) {
      setError(e);
      setThinking(false);
      director.setLive('idle');
    }
  }, [rec, director, perform]);

  /** Browsers block sound until a tap; this replays the greeting after one. */
  const resumeSound = useCallback(() => {
    setNeedsTap(false);
    const l = last.current;
    if (!l) return;
    director.isNew(l.perf.id); // keep it marked as seen
    (async () => {
      const prepared = await prepareWav(b64ToBytes(l.audio[0]));
      clip.current = prepared;
      director.play(l.perf, Date.now() - l.perf.audio_offset_ms);
      prepared.start().catch((e) => console.warn('voice blocked again', e));
    })().catch((e) => console.warn('resume failed', e));
  }, [director]);

  return { director, phase, name, caption, heard, thinking, needsTap, error, recording: rec.recording, seconds: rec.seconds, toggleTalk, resumeSound };
}
