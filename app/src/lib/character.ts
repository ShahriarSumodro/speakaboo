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

export async function selectCharacter(id: string) {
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
