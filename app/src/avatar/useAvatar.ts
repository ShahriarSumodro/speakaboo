import { useCallback, useEffect, useRef, useState } from 'react';
import { api, client } from '../api';
import { useAuth } from '../auth';
import { PreparedClip, prepareWav, speakQueued, stopAudio, stopSpeaking, useRecorder } from '../lib/audio';
import { consumePendingPractice, consumePendingWake, selectCharacter } from '../lib/character';
import { storage } from '../lib/storage';
import { sfx } from '../lib/sound';
import { Director, Performance } from './performance';
import { Vad } from './vad';

const b64ToBytes = (b64: string) => Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));

/**
 * Connects a screen to the character: greets you when the app opens, keeps this screen's clock in step with the
 * server, plays every line (voice + lips + gestures) at the server's start time, and records your turns.
 * A physical display subscribes to the same stream, so both show the same thing at the same moment.
 */
/** Runs a background step (playing a segment, restarting the microphone) without letting a refusal from the phone escape as an uncaught error: it is logged and the conversation carries on. */
function safe(p: Promise<unknown>) {
  p.catch((e) => { console.warn('avatar: a background step failed', e); });
}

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
  const [phoneVoice, setPhoneVoice] = useState(false); // the server voice has run out: say so, so the change is not a mystery
  const [speaking, setSpeaking] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const conversation = useRef<string | null>(null);
  const socket = useRef<WebSocket | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const clip = useRef<PreparedClip | null>(null);
  const last = useRef<{ perf: Performance; audio: string[] } | null>(null);
  const alive = useRef(true);
  const endConversationRef = useRef<(() => void) | null>(null);
  const afterSpeakRef = useRef<((delayMs?: number) => void) | null>(null);

  const perform = useCallback(
    async (perf: Performance, audio?: string[]) => {
      if (!director.isNew(perf.id)) return; // the same line can arrive by two routes; it plays once
      last.current = { perf, audio: audio ?? [] };
      setCaption(perf.text);
      setThinking(false);
      if (timer.current) clearTimeout(timer.current);
      clip.current?.cancel();
      clip.current = null;
      if (!audio?.length && (perf as any).voice_fallback) {
        // The server voice is out of quota: this screen speaks the line with the device's own voice.
        setPhoneVoice(true);
        director.play(perf, Date.now());
        busy.current = true;
        setSpeaking(true);
        speakQueued(perf.text, (perf as any).device_voice, () => director.speakUntilDone(perf, Date.now()))
          .then(() => { director.finish(perf.id); afterSpeakRef.current?.(); });
        return;
      }
      if (!audio?.length) {
        director.play(perf); // another screen speaks (a device): animate silently on the shared clock
        busy.current = true;
        setSpeaking(true);
        timer.current = setTimeout(() => afterSpeakRef.current?.(), Math.max(0, perf.duration_ms + perf.start_at_ms - director.clock.serverNow(Date.now())) + 300);
        return;
      }
      try {
        const prepared = await prepareWav(b64ToBytes(audio[0]));
        clip.current = prepared;
        const voiceAt = director.clock.toLocal(perf.start_at_ms + perf.audio_offset_ms);
        const wait = voiceAt - Date.now();
        const begin = () => {
          if (!alive.current) return;
          director.play(perf, Date.now() - perf.audio_offset_ms);
          busy.current = true;
          setSpeaking(true);
          setPhoneVoice(false);
          prepared.start((at) => director.sync(perf, Date.now() - at - perf.audio_offset_ms)).then(() => afterSpeakRef.current?.()).catch((e) => {
            console.warn('voice blocked', e);
            setNeedsTap(true); // browsers need one tap before they allow sound
            afterSpeakRef.current?.();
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

  // ---- streamed replies: each piece is scheduled at its own start time and plays right after the previous one ----
  const segTimers = useRef<ReturnType<typeof setTimeout>[]>([]);
  const segClips = useRef<PreparedClip[]>([]);
  const pendingTurn = useRef<{ id: string; timeout: ReturnType<typeof setTimeout> } | null>(null);
  const deviceChain = useRef<Promise<void> | null>(null); // device-voice lines of the current reply, spoken in order

  const cancelSegments = () => {
    segTimers.current.forEach(clearTimeout);
    segTimers.current = [];
    segClips.current.forEach((c) => c.cancel());
    segClips.current = [];
    if (deviceChain.current) { stopSpeaking(); deviceChain.current = null; }
  };

  const performSegment = useCallback(async (perf: Performance & { segment?: number }, audio?: string[]) => {
    if (!director.isNew(perf.id)) return;
    setThinking(false);
    setSpeaking(true);
    busy.current = true;
    setCaption((c) => (perf.segment ? `${c} ${perf.text}` : perf.text));
    last.current = { perf, audio: audio ?? [] };
    const voiceAt = director.clock.toLocal(perf.start_at_ms + perf.audio_offset_ms);
    if (!audio?.length && (perf as any).voice_fallback) {
      const opts = (perf as any).device_voice;
      const prev = deviceChain.current ?? Promise.resolve();
      deviceChain.current = prev.then(() => {
        if (!alive.current) return;
        setPhoneVoice(true);
        director.play(perf, Date.now());
        // lips start when the phone's voice does and stop when it stops
        return speakQueued(perf.text, opts, () => director.speakUntilDone(perf, Date.now())).then(() => director.finish(perf.id));
      });
      return;
    }
    if (!audio?.length) { director.queueSegment(perf); return; }
    try {
      const prepared = await prepareWav(b64ToBytes(audio[0]));
      if (!alive.current) { prepared.cancel(); return; }
      segClips.current.push(prepared);
      const wait = Math.max(0, voiceAt - Date.now());
      director.queueSegment(perf, Date.now() + wait - perf.audio_offset_ms);
      segTimers.current.push(setTimeout(() => {
        setPhoneVoice(false);
        prepared.start((at) => director.sync(perf, Date.now() - at - perf.audio_offset_ms)).catch((e) => { console.warn('voice blocked', e); setNeedsTap(true); });
      }, wait));
    } catch (e) {
      console.warn('could not prepare a reply piece', e);
      director.queueSegment(perf);
    }
  }, [director]);

  /** The whole reply has been sent: listen again once its last piece has finished playing. */
  const finishTurn = useCallback((endsAtServerMs: number) => {
    if (pendingTurn.current) { clearTimeout(pendingTurn.current.timeout); pendingTurn.current = null; }
    if (deviceChain.current) { // spoken by the device voice: listen again when it has actually finished
      const chain = deviceChain.current;
      chain.then(() => { if (deviceChain.current === chain) { deviceChain.current = null; director.setLive('idle'); afterSpeakRef.current?.(); } });
      return;
    }
    const wait = Math.max(0, director.clock.toLocal(endsAtServerMs) - Date.now());
    segTimers.current.push(setTimeout(() => { segClips.current = []; afterSpeakRef.current?.(); }, wait + 250));
  }, [director]);

  // Open the app -> the character greets you (or picks up your last conversation).
  useEffect(() => {
    alive.current = true;
    let cancelled = false;
    (async () => {
      const t0 = Date.now();
      try {
        const saved = await storage.get(`avatar_conversation_${characterId}`);
        const woke = consumePendingWake();
        const practice = consumePendingPractice(); // "Practise this class out loud": a new conversation about the class just finished
        const res = await api.avatarWelcome({ character_id: characterId, conversation_id: practice ? undefined : saved ?? undefined, wake: woke, practice: practice ?? undefined });
        if (cancelled) return;
        director.clock.sample(t0, res.server_time_ms, Date.now());
        conversation.current = res.conversation_id;
        await storage.set(`avatar_conversation_${characterId}`, res.conversation_id);
        setName(res.character.name);
        setPhase('ready');
        connect(res.conversation_id);
        if (woke) { on.current = true; mutedRef.current = false; setMuted(false); setActive(true); lastActivity.current = Date.now(); } // called by name: carry on straight into the conversation
        const wakeSaved = await storage.get('wake_mode');
        if (wakeSaved === '1') { wakeRef.current = true; setWakeOn(true); }
        await perform(res.performance, res.performance.audio);
        if (!woke && wakeRef.current && !on.current) setTimeout(() => safe(listen('wake')), 600);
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
      endConversationRef.current?.();
      stopAudio();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [characterId, userId]);

  function connect(conversationId: string, attempt = 0) {
    if (!alive.current || !client.token) return;
    const url = `${client.baseUrl.replace(/^http/, 'ws')}/api/avatar/stream?token=${encodeURIComponent(client.token)}&conversation_id=${encodeURIComponent(conversationId)}&character_id=${encodeURIComponent(characterId)}&audio=1`;
    const ws = new WebSocket(url);
    socket.current = ws;
    let pings: ReturnType<typeof setInterval> | null = null;
    let sent = 0;
    let opened = false;
    const ping = () => {
      sent = Date.now();
      if (ws.readyState === 1) ws.send(JSON.stringify({ type: 'ping' }));
    };
    ws.onopen = () => {
      opened = true;
      ping();
      let n = 0;
      pings = setInterval(() => { ping(); if (++n === 4) { clearInterval(pings!); pings = setInterval(ping, 15000); } }, 400);
    };
    ws.onmessage = (ev) => {
      let m: any;
      try { m = JSON.parse(String(ev.data)); } catch { return; }
      if (m.type === 'pong') director.clock.sample(sent, m.server_time_ms, Date.now());
      else if (m.type === 'performance' && m.turn_id) safe(performSegment(m, m.audio));
      else if (m.type === 'performance') perform(m as Performance, m.audio);
      else if (m.type === 'transcript') setHeard(m.text || '');
      else if (m.type === 'turn_done') finishTurn(m.ends_at_ms ?? 0);
      else if (m.type === 'turn_error') {
        if (pendingTurn.current) { clearTimeout(pendingTurn.current.timeout); pendingTurn.current = null; }
        setThinking(false);
        director.setLive('idle');
        setError(new Error(m.message || 'Something went wrong.'));
        // The free AI quota needs minutes: stop the hands-free loop (tap the mic to try again) instead of listening
        // and failing again and again.
        if ((m.retry_after_s ?? 0) >= 45) endConversationRef.current?.();
        else afterSpeakRef.current?.(1200);
      }
      else if (m.type === 'state' && ['listening', 'thinking', 'idle'].includes(m.state)) {
        director.setLive(m.state);
        setThinking(m.state === 'thinking');
      }
    };
    ws.onclose = () => {
      if (pings) clearInterval(pings);
      // A connection that worked and then dropped (e.g. the server restarted) retries quickly; repeated failures back off.
      const next = opened ? 0 : attempt + 1;
      if (alive.current && socket.current === ws) setTimeout(() => connect(conversationId, next), Math.min(8000, 800 * 2 ** next));
    };
    ws.onerror = () => ws.close();
  }

  // ---- hands-free conversation (like the voice mode of ChatGPT or Claude) ----
  // Tap once to start. Then: you speak -> a pause ends your turn -> he answers -> he listens again, until you end it.
  // The microphone is off while he speaks (so he never hears himself); tap the screen to interrupt him.
  const [active, setActive] = useState(false);
  const [muted, setMuted] = useState(false);
  const [userSpeaking, setUserSpeaking] = useState(false);
  const [level, setLevel] = useState(0);
  const on = useRef(false);
  const mutedRef = useRef(false);
  const busy = useRef(false); // a turn is being sent or he is speaking
  const poll = useRef<ReturnType<typeof setInterval> | null>(null);
  const vad = useRef(new Vad()).current;
  const recRef = useRef(rec);
  recRef.current = rec;
  const listenSince = useRef(0);
  const modeRef = useRef<'conversation' | 'wake'>('conversation');
  const wakeRef = useRef(false);
  const [wakeOn, setWakeOn] = useState(false);
  const lastActivity = useRef(Date.now());
  const speechStartedAt = useRef(0);
  const IDLE_MS = 60_000;

  const stopPolling = () => {
    if (poll.current) clearInterval(poll.current);
    poll.current = null;
  };

  const fatal = (e: unknown) => {
    const status = (e as { status?: number })?.status;
    return status === 402 || status === 403 || status === 429 || status === 401;
  };

  const listen = useCallback(async (mode: 'conversation' | 'wake' = 'conversation') => {
    if (!alive.current || busy.current || poll.current) return;
    if (mode === 'conversation' && (!on.current || mutedRef.current)) return;
    if (mode === 'wake' && (on.current || !wakeRef.current)) return;
    modeRef.current = mode;
    try {
      await recRef.current.start();
    } catch (e) {
      setError(e);
      if (mode === 'wake') { wakeRef.current = false; setWakeOn(false); await storage.set('wake_mode', '0'); } else { on.current = false; setActive(false); }
      return;
    }
    vad.reset();
    listenSince.current = Date.now();
    director.setLive('listening');
    setUserSpeaking(false);
    poll.current = setInterval(() => {
      const r = recRef.current;
      const lv = r.level();
      if (lv === null) return;
      setLevel(Math.max(0, Math.min(1, (lv + 55) / 40)));
      const ev = vad.push(lv, Date.now());
      if (ev === 'speech_start') { setUserSpeaking(true); lastActivity.current = Date.now(); speechStartedAt.current = Date.now(); }
      else if (ev === 'speech_end') { if (modeRef.current === 'wake') safe(sendWake(Date.now() - speechStartedAt.current)); else safe(sendTurn()); }
      else if (ev === 'discard') safe(restartListening());
      else if (!vad.isSpeaking && Date.now() - listenSince.current > 20000) safe(restartListening()); // keep the file small while waiting
      else if (modeRef.current === 'conversation' && !vad.isSpeaking && Date.now() - lastActivity.current > IDLE_MS) endConversation(); // nobody is talking: go back to sleep (wake by name still works)
    }, 80);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [director]);

  const restartListening = useCallback(async () => {
    stopPolling();
    await recRef.current.abort();
    await listen(modeRef.current);
  }, [listen]);

  const sendTurn = useCallback(async () => {
    if (busy.current) return;
    busy.current = true;
    lastActivity.current = Date.now();
    stopPolling();
    setUserSpeaking(false);
    setLevel(0);
    try {
      const { uri } = await recRef.current.stop();
      sfx.recStop();
      director.setLive('thinking');
      setThinking(true);
      if (socket.current?.readyState === 1) {
        // Fast path: the reply streams back over the shared connection, piece by piece.
        await api.avatarTurn(conversation.current!, uri, characterId);
        const timeout = setTimeout(() => {
          pendingTurn.current = null;
          setThinking(false);
          director.setLive('idle');
          setError(new Error('That took too long. Please say it again.'));
          afterSpeakRef.current?.(500);
        }, 45000);
        pendingTurn.current = { id: 'live', timeout };
        return;
      }
      const res = await Promise.race([
        api.turn(conversation.current!, uri),
        new Promise<never>((_, reject) => setTimeout(() => reject(new Error('That took too long. Please say it again.')), 45000)),
      ]);
      setHeard(res.user_transcript);
      if (res.performance) await perform(res.performance, res.performance.audio);
      else { setThinking(false); afterSpeak(); }
    } catch (e) {
      setThinking(false);
      director.setLive('idle');
      if (fatal(e)) { setError(e); endConversation(); return; }
      setError(e);
      afterSpeak(1200); // e.g. "I did not hear anything": just listen again
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [characterId, director, perform]);

  // After he finishes speaking (or a turn fails), go back to listening.
  function afterSpeak(delayMs = 350) {
    busy.current = false;
    setSpeaking(false);
    lastActivity.current = Date.now();
    if (!alive.current) return;
    if (!on.current) {
      if (wakeRef.current) setTimeout(() => safe(listen('wake')), delayMs);
      return;
    }
    setTimeout(() => { if (on.current && !busy.current) { sfx.recStart(); safe(listen()); } }, delayMs);
  }
  afterSpeakRef.current = afterSpeak;
  endConversationRef.current = endConversation;

  const startConversation = useCallback(async () => {
    setError(null);
    on.current = true;
    mutedRef.current = false;
    setMuted(false);
    setActive(true);
    setNeedsTap(false);
    if (timer.current) clearTimeout(timer.current);
    clip.current?.cancel();
    stopAudio();
    busy.current = false;
    sfx.recStart();
    await listen();
  }, [listen]);

  function endConversation() {
    cancelSegments();
    if (pendingTurn.current) { clearTimeout(pendingTurn.current.timeout); pendingTurn.current = null; }
    on.current = false;
    busy.current = false;
    setSpeaking(false);
    stopPolling();
    setActive(false);
    setUserSpeaking(false);
    setLevel(0);
    if (timer.current) clearTimeout(timer.current);
    clip.current?.cancel();
    stopAudio();
    director.setLive('idle');
    safe(recRef.current.abort().then(() => { if (alive.current && wakeRef.current) safe(listen('wake')); }));
  }

  /** A short clip heard while waiting: was a character called by name? If so, they answer and the conversation starts. */
  const sendWake = useCallback(async (speechMs: number) => {
    if (busy.current) return;
    stopPolling();
    setUserSpeaking(false);
    setLevel(0);
    try {
      const { uri } = await recRef.current.stop();
      if (speechMs > 7000) { afterSpeak(0); return; } // a long stretch of talking is not someone calling a name
      const res = await api.avatarWake(uri);
      if (!res.character_id) { afterSpeak(0); return; }
      lastActivity.current = Date.now();
      if (res.character_id === characterId) {
        busy.current = true;
        on.current = true; mutedRef.current = false; setActive(true); setMuted(false); setError(null);
        director.setLive('thinking');
        const w = await api.avatarWelcome({ character_id: characterId, conversation_id: conversation.current ?? undefined, wake: true, in_place: true });
        await perform(w.performance, w.performance.audio);
      } else {
        await selectCharacter(res.character_id, { wake: true }); // the screen reloads with the character who was called
      }
    } catch (e) {
      console.warn('wake check failed', e);
      busy.current = false;
      afterSpeak(2000);
    }
  }, [characterId, director, perform]);

  const setWakeEnabled = useCallback(async (enabled: boolean) => {
    wakeRef.current = enabled;
    setWakeOn(enabled);
    await storage.set('wake_mode', enabled ? '1' : '0');
    if (enabled) { if (!on.current && !busy.current) await listen('wake'); }
    else if (modeRef.current === 'wake') { stopPolling(); await recRef.current.abort(); setUserSpeaking(false); setLevel(0); director.setLive('idle'); }
  }, [director, listen]);

  const toggleMute = useCallback(async () => {
    const next = !mutedRef.current;
    mutedRef.current = next;
    setMuted(next);
    if (next) { stopPolling(); await recRef.current.abort(); director.setLive('idle'); setUserSpeaking(false); setLevel(0); }
    else await listen();
  }, [director, listen]);

  /** Cut him off mid-sentence and start listening (a tap on the screen). */
  const interrupt = useCallback(async () => {
    if (!on.current) return;
    if (timer.current) clearTimeout(timer.current);
    clip.current?.cancel();
    cancelSegments();
    stopAudio();
    director.setLive('listening');
    busy.current = false;
    setSpeaking(false);
    mutedRef.current = false;
    setMuted(false);
    sfx.recStart();
    await listen();
  }, [director, listen]);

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

  return { director, phase, name, caption, heard, thinking, needsTap, phoneVoice, speaking, error, active, wakeOn, setWakeEnabled, muted, userSpeaking, level, startConversation, endConversation, toggleMute, interrupt, resumeSound };
}
