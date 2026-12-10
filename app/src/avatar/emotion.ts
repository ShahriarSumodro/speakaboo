/**
 * The five basic emotions (plus neutral) as numbers a character can draw. Pure data and maths (unit-tested), shared by
 * the 3D person and the pixel creature, so both feel the same thing at the same moment. The server picks the emotion.
 */
export type EmotionName = 'neutral' | 'happy' | 'sad' | 'angry' | 'surprised' | 'afraid';
export const EMOTIONS: EmotionName[] = ['neutral', 'happy', 'sad', 'angry', 'surprised', 'afraid'];

export interface Emotion {
  name: EmotionName;
  level: number; // 0..1 how strongly
}

export const NEUTRAL: Emotion = { name: 'neutral', level: 0 };

/** Face and body channels. All are offsets from a calm face, so they can be scaled by intensity and added up. */
export interface Feeling {
  browInner: number; // inner ends up (sad, afraid)
  browOuter: number; // outer ends up (surprised, happy)
  browLift: number; // whole brow up(+) / down(-)
  browPinch: number; // drawn together (angry, afraid)
  lidTop: number; // + droops, - opens wide
  lidLow: number; // lower lid raised: squint / smiling eyes
  pupil: number; // pupil size change
  corner: number; // mouth corners up(+) / down(-)
  wide: number; // lips stretched
  round: number; // lips rounded ("o")
  openBias: number; // jaw dropped even when silent
  teeth: number; // teeth shown
  blush: number;
  tears: number;
  headX: number; headZ: number; // + looks down / tilts
  lean: number; // + towards you, - away
  shoulders: number; // + up, - dropped
  tremble: number;
  bounce: number;
  armsOut: number; // hands away from the sides
  fists: number;
  gazeY: number; // - looks down
}

const ZERO: Feeling = {
  browInner: 0, browOuter: 0, browLift: 0, browPinch: 0, lidTop: 0, lidLow: 0, pupil: 0, corner: 0, wide: 0, round: 0, openBias: 0, teeth: 0,
  blush: 0, tears: 0, headX: 0, headZ: 0, lean: 0, shoulders: 0, tremble: 0, bounce: 0, armsOut: 0, fists: 0, gazeY: 0,
};

export const FEELINGS: Record<EmotionName, Feeling> = {
  neutral: ZERO,
  happy: { ...ZERO, browLift: 0.25, browOuter: 0.3, lidLow: 0.65, pupil: 0.15, corner: 1, wide: 0.55, openBias: 0.16, teeth: 0.9, blush: 0.6, headX: -0.04, headZ: 0.05, shoulders: 0.15, bounce: 1, armsOut: 0.35 },
  sad: { ...ZERO, browInner: 1, browOuter: -0.5, lidTop: 0.45, corner: -0.85, wide: -0.15, tears: 0.6, headX: 0.18, headZ: 0.08, lean: 0.04, shoulders: -1, gazeY: -0.6 },
  angry: { ...ZERO, browInner: -0.9, browOuter: 0.35, browLift: -0.55, browPinch: 1, lidTop: 0.25, lidLow: 0.5, pupil: -0.2, corner: -0.55, wide: 0.5, openBias: 0.17, teeth: 1, blush: 0.35, headX: 0.1, lean: 0.08, shoulders: 0.5, tremble: 0.3, armsOut: 0.45, fists: 1 },
  surprised: { ...ZERO, browInner: 0.6, browOuter: 0.8, browLift: 1, lidTop: -0.8, pupil: -0.1, round: 0.75, openBias: 0.5, headX: -0.08, lean: -0.07, shoulders: 0.6, bounce: 0.35, armsOut: 0.8 },
  afraid: { ...ZERO, browInner: 0.9, browLift: 0.5, browPinch: 0.6, lidTop: -0.65, lidLow: 0.15, pupil: -0.45, corner: -0.45, wide: 0.7, openBias: 0.2, teeth: 0.5, headX: 0.04, lean: -0.1, shoulders: 1, tremble: 1, armsOut: 0.2, fists: 0.4 },
};

export const isEmotion = (n: unknown): n is EmotionName => typeof n === 'string' && (EMOTIONS as string[]).includes(n);

/** The channels for one emotion at one intensity. */
export function feelingOf(e: Emotion | undefined): Feeling {
  const full = FEELINGS[e?.name ?? 'neutral'] ?? ZERO;
  const k = Math.max(0, Math.min(1, e?.level ?? 0));
  const out = { ...ZERO };
  for (const key of Object.keys(out) as (keyof Feeling)[]) out[key] = full[key] * k;
  return out;
}

/** Ease every channel toward the target, so one emotion melts into the next instead of snapping. */
export function blendFeeling(cur: Feeling, target: Feeling, dt: number, rate = 6): Feeling {
  const k = 1 - Math.exp(-rate * dt);
  for (const key of Object.keys(ZERO) as (keyof Feeling)[]) cur[key] += (target[key] - cur[key]) * k;
  return cur;
}

export const calmFeeling = (): Feeling => ({ ...ZERO });
