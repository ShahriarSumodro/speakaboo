import { useEffect, useState } from 'react';
import { storage } from './storage';

/** Which character the learner is talking to. Persisted; every screen that cares subscribes. */
export const DEFAULT_CHARACTER = 'dr_theo';
let current = DEFAULT_CHARACTER;
let loaded = false;
const listeners = new Set<(id: string) => void>();

async function load() {
  if (loaded) return;
  loaded = true;
  const saved = await storage.get('character');
  if (saved && saved !== current) {
    current = saved;
    listeners.forEach((l) => l(current));
  }
}

let pendingWake = false;
/** True once after a character was chosen by calling their name: the new screen answers "I'm here" and starts listening. */
export function consumePendingWake(): boolean {
  const w = pendingWake;
  pendingWake = false;
  return w;
}

export interface PracticeClass {
  title: string;
  can_do: string[];
  words: string[];
}
let pendingPractice: PracticeClass | null = null;
/** Set by a finished class ("Practise this out loud"); the Talk screen reads it once and opens a conversation about that class. */
export function setPendingPractice(p: PracticeClass | null) {
  pendingPractice = p;
}
export function consumePendingPractice(): PracticeClass | null {
  const p = pendingPractice;
  pendingPractice = null;
  return p;
}

export async function selectCharacter(id: string, opts: { wake?: boolean } = {}) {
  pendingWake = !!opts.wake;
  current = id;
  await storage.set('character', id);
  listeners.forEach((l) => l(id));
}

export function useSelectedCharacter(): string {
  const [id, setId] = useState(current);
  useEffect(() => {
    listeners.add(setId);
    void load();
    setId(current);
    return () => { listeners.delete(setId); };
  }, []);
  return id;
}
