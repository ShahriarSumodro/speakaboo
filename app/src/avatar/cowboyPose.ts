/**
 * Movement for Sheriff Dusty, a wind-up toy cowboy. Face, mouth and feelings come from the block-world pose; arms have
 * elbows, and the hat, wind-up key and lasso act too. Pure maths (unit-tested). Angles in degrees: 0 = arm hanging;
 * on our left a positive angle lifts the arm outwards, on our right a negative one does.
 */
import { PixelPose, pixelPose } from './pixelPose';
import type { RigFrame } from './performance';

export interface Arm { shoulder: number; elbow: number } // elbow is added to the shoulder angle
export interface CowboyPose extends PixelPose {
  left: Arm; right: Arm; // as WE see them
  hand: 'open' | 'point' | 'fist';
  hatDy: number; hatRot: number; // hat above (-) or pulled down (+)
  key: number; // wind-up key rotation
  lasso: number; // 0..1 spinning overhead (right hand)
  legL: number; legR: number; // stiff toy legs swinging
}

const bell = (p: number) => Math.sin(Math.PI * Math.min(1, Math.max(0, p)));
const hold = (p: number) => Math.min(1, bell(p) * 1.7);
const mix = (a: Arm, shoulder: number, elbow: number, k: number): Arm => ({ shoulder: a.shoulder + (shoulder - a.shoulder) * k, elbow: a.elbow + (elbow - a.elbow) * k });

/** What he does with nothing to do: tips his hat, or twirls the rope. */
export function toyHabit(t: number): { name: 'none' | 'hat' | 'rope' | 'look'; k: number } {
  const slot = Math.floor(t / 10);
  const pick = Math.abs(Math.sin(slot * 57.3)) % 1;
  const p = (t - slot * 10 - 6) / 2.6;
  if (p < 0 || p > 1) return { name: 'none', k: 0 };
  return { name: pick < 0.34 ? 'hat' : pick < 0.7 ? 'rope' : 'look', k: hold(p) };
}

export function cowboyPose(f: RigFrame, t: number, blink: boolean): CowboyPose {
  const base = pixelPose(f, t, blink);
  const feel = base.feel, k = base.level;
  const p: CowboyPose = {
    ...base,
    left: { shoulder: 10 + 2 * Math.sin(t * 1.8), elbow: -4 }, right: { shoulder: -10 - 2 * Math.sin(t * 1.8), elbow: 4 },
    hand: 'open', hatDy: 0, hatRot: Math.sin(t * 0.7) * 1.2, key: 0, lasso: 0, legL: 0, legR: 0,
    corner: base.corner,
  };

  if (f.state === 'listening') { p.left = { shoulder: 18, elbow: -95 }; p.right = { shoulder: -18, elbow: 95 }; p.hatRot += 3; } // thumbs near his belt
  if (f.state === 'thinking') { p.right = { shoulder: -38, elbow: 196 }; p.left = { shoulder: 12, elbow: -90 }; p.hand = 'fist'; p.hatDy = 0.8; }
  if (f.speaking) {
    const m = f.mouth, phase = Math.floor(t / 2.6) % 3;
    const beat = Math.sin(t * 5) * 14 * m;
    if (phase !== 1) p.right = { shoulder: -38 - 14 * m, elbow: -60 - beat };
    if (phase !== 0) p.left = { shoulder: 38 + 14 * m, elbow: 60 + beat };
    p.hatDy -= 0.5 * m;
    p.key = (t * 160) % 360; // the key turns while he talks
  }

  if (feel === 'happy') {
    p.left = mix(p.left, 60, 62 + 12 * Math.sin(t * 7), k); p.right = mix(p.right, -60, -62 + 12 * Math.sin(t * 7), k);
    p.hatDy -= 1.6 * k * Math.abs(Math.sin(t * 5)); p.key = (t * 320) % 360; p.legL = 10 * k * Math.max(0, Math.sin(t * 5)); p.legR = -10 * k * Math.max(0, -Math.sin(t * 5));
  } else if (feel === 'sad') {
    p.left = mix(p.left, 2, -24, k); p.right = mix(p.right, -2, 24, k); p.hatDy += 2.6 * k; p.hatRot += 8 * k; p.legL = -3 * k; p.legR = 3 * k;
  } else if (feel === 'angry') {
    const shake = Math.sin(t * 30) * 4 * k;
    p.left = mix(p.left, 50 + shake, -112, k); p.right = mix(p.right, -50 - shake, 112, k); p.hand = 'fist'; p.hatDy += 1.8 * k;
  } else if (feel === 'surprised') {
    p.left = mix(p.left, 112, 52, k); p.right = mix(p.right, -112, -52, k); p.hatDy -= 5.5 * k * Math.abs(Math.sin(t * 2.4)) + 1.5 * k; p.hatRot -= 7 * k;
    p.legL = 9 * k; p.legR = -9 * k;
  } else if (feel === 'afraid') {
    const shake = Math.sin(t * 38) * 5 * k;
    p.left = mix(p.left, 30 + shake, -185, k); p.right = mix(p.right, -30 + shake, 185, k); p.hand = 'fist'; p.hatRot += 6 * k * Math.sin(t * 23); p.legL = -6 * k; p.legR = 6 * k;
  }

  for (const g of f.gestures) {
    const h = hold(g.p);
    switch (g.name) {
      case 'wave': p.right = mix(p.right, -112, -50 + 26 * Math.sin(t * 11), h); p.hand = 'open'; break;
      case 'fun_fact': p.right = mix(p.right, -88, -88 + 6 * Math.sin(t * 8), h); p.hand = 'point'; break;
      case 'hold_on': p.left = mix(p.left, 55, 120, h); p.right = mix(p.right, -55, -120, h); p.hand = 'open'; break;
      case 'adjust_glasses': p.right = mix(p.right, -155, -50, h); p.hand = 'fist'; p.hatDy -= 2.2 * bell((g.p - 0.2) * 1.6); p.hatRot -= 12 * bell((g.p - 0.2) * 1.6); break; // tips his hat
      case 'adjust_tie': p.right = mix(p.right, -22, 150, h); p.hand = 'fist'; break; // straightens the neckerchief
      case 'excited': p.right = mix(p.right, -128, -34, h); p.hand = 'fist'; p.lasso = h; p.y -= Math.abs(Math.sin(g.p * Math.PI * 3)) * 3 * h; break;
      case 'celebrate': p.right = mix(p.right, -128, -34, h); p.left = mix(p.left, 128, 34, h); p.hand = 'fist'; p.lasso = h; p.hatDy -= 9 * bell(g.p); p.hatRot += 30 * Math.sin(g.p * Math.PI * 2); p.y -= Math.abs(Math.sin(g.p * Math.PI * 4)) * 5 * h; p.key = (t * 500) % 360; break;
      case 'laugh': p.left = mix(p.left, 30, -118, h); p.right = mix(p.right, -30, 118, h); p.hatRot += 4 * Math.sin(t * 16) * h; break; // holds his belly
      case 'sigh': p.hatDy += 1.5 * bell(g.p); break;
      case 'tilt': p.right = mix(p.right, -70, -30, h * 0.9); break; // "your turn, partner"
      default: break;
    }
  }

  if (!f.speaking && f.state === 'idle' && f.gestures.length === 0 && feel === 'neutral') {
    const habit = toyHabit(t);
    if (habit.name === 'hat') { p.right = mix(p.right, -155, -50, habit.k); p.hatDy -= 2 * habit.k; p.hatRot -= 10 * habit.k; }
    if (habit.name === 'rope') { p.right = mix(p.right, -128, -34, habit.k); p.lasso = habit.k; p.hand = 'fist'; }
    if (habit.name === 'look') { p.lookX = habit.k; p.headRot += 5 * habit.k; }
  }

  if (f.walkIn < 1) { // waddles in on stiff toy legs
    const step = Math.sin(f.walkIn * Math.PI * 9);
    p.x = -70 * (1 - f.walkIn); p.y = -Math.abs(step) * 2; p.squash = 1; p.lean = step * 5;
    p.legL = step * 18; p.legR = -step * 18; p.left = { shoulder: 10 - step * 25, elbow: -4 }; p.right = { shoulder: -10 - step * 25, elbow: 4 };
    p.key = (f.walkIn * 1400) % 360;
  }
  return p;
}
