import type { Health } from '../api/types';

export interface AiCheck {
  ok: boolean;
  /** Plain-language problems, empty when the voice and marking AI is really connected. */
  problems: string[];
  lines: { label: string; value: string }[];
}

const REAL = ['stt', 'llm', 'tts'] as const;
const NAMES = { stt: 'Voice detection (speech to text)', llm: 'Marking and replies (AI examiner)', tts: 'Spoken voice' } as const;

/** Tell the learner (or the developer) whether the AI behind voice, marking and replies is real. */
export function checkAi(h: Health): AiCheck {
  const problems: string[] = [];
  const lines = REAL.map((k) => {
    const p = h.providers?.[k];
    const name = p ? `${p.provider}${p.model ? ` · ${p.model}` : ''}` : 'not configured';
    if (!p || p.provider === 'mock' || p.provider === 'none') problems.push(`${NAMES[k]} is not connected (${name}).`);
    return { label: NAMES[k], value: name };
  });
  if (h.environment === 'test') problems.unshift('The server is in offline test mode, so voice detection and marking are fake. Start it without the -Offline option.');
  return { ok: problems.length === 0, problems, lines };
}
