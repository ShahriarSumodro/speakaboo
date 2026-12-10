/**
 * Lip shapes from the words being spoken. The server sends how LOUD the voice is 25 times a second; the text says WHICH
 * shape the lips make. We walk through the text only while there is sound, so pauses do not run the words ahead.
 * Pure maths (unit-tested).
 */
export interface LipShape {
  open: number; // how far this sound opens the mouth (multiplied by the loudness)
  wide: number; // spread lips ("ee")
  round: number; // rounded lips ("oo")
  press: number; // lips shut ("m b p")
  bite: number; // top teeth on lower lip ("f v")
  tongue: number; // tongue at the teeth ("l th")
}

const shape = (open: number, wide = 0, round = 0, press = 0, bite = 0, tongue = 0): LipShape => ({ open, wide, round, press, bite, tongue });

export const SHAPES = {
  rest: shape(1),
  a: shape(1.15, 0.2),
  e: shape(0.7, 0.8),
  i: shape(0.55, 1),
  o: shape(0.95, 0, 0.8),
  u: shape(0.6, 0, 1),
  mbp: shape(0.05, 0, 0, 1),
  fv: shape(0.25, 0.2, 0, 0, 1),
  lth: shape(0.65, 0.2, 0, 0, 0, 1),
  consonant: shape(0.5, 0.25),
};

export type ShapeName = keyof typeof SHAPES;

/** The sequence of lip shapes in a line of text; vowels are held longer than consonants. */
export function lipSequence(text: string): { name: ShapeName; weight: number }[] {
  const s = text.toLowerCase().replace(/[^a-z\s,.!?]/g, '');
  const out: { name: ShapeName; weight: number }[] = [];
  const push = (name: ShapeName, weight: number) => out.push({ name, weight });
  for (let i = 0; i < s.length; i++) {
    const two = s.slice(i, i + 2);
    if (two === 'th') { push('lth', 0.9); i++; continue; }
    if (two === 'oo' || two === 'ou' || two === 'wh') { push('u', 1.6); i++; continue; }
    if (two === 'ee' || two === 'ea') { push('i', 1.6); i++; continue; }
    const c = s[i];
    if (c === 'a') push('a', 1.4);
    else if (c === 'e') push(i === s.length - 1 || !/[a-z]/.test(s[i + 1]) ? 'consonant' : 'e', 1.1);
    else if (c === 'i' || c === 'y') push('i', 1.1);
    else if (c === 'o') push('o', 1.4);
    else if (c === 'u' || c === 'w') push('u', 1.1);
    else if ('mbp'.includes(c)) push('mbp', 0.8);
    else if ('fv'.includes(c)) push('fv', 0.8);
    else if (c === 'l') push('lth', 0.7);
    else if (/[a-z]/.test(c)) push('consonant', 0.6);
  }
  return out;
}

export class LipTrack {
  private seq: { name: ShapeName; end: number }[] = [];
  private voiced: number[] = []; // for each audio frame, the share of the voiced sound already heard
  private total = 0;

  constructor(text: string, loudness: number[]) {
    for (const s of lipSequence(text)) { this.total += s.weight; this.seq.push({ name: s.name, end: this.total }); }
    let sum = 0;
    const flags = loudness.map((v) => (v > 6 ? 1 : 0));
    const all = flags.reduce((a: number, b) => a + b, 0) || 1;
    for (const f of flags) { this.voiced.push(sum / all); sum += f; }
  }

  /** `frame` is the (fractional) audio frame; `fallback` is 0..1 progress when there is no loudness track. */
  at(frame: number, fallback = 0): LipShape {
    if (!this.seq.length) return SHAPES.rest;
    const progress = this.voiced.length ? this.voiced[Math.max(0, Math.min(this.voiced.length - 1, Math.floor(frame)))] : fallback;
    const pos = Math.max(0, Math.min(0.9999, progress)) * this.total;
    let lo = 0, hi = this.seq.length - 1;
    while (lo < hi) { const mid = (lo + hi) >> 1; if (this.seq[mid].end > pos) hi = mid; else lo = mid + 1; }
    return SHAPES[this.seq[lo].name];
  }
}
