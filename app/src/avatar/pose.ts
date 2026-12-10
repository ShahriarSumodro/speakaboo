/**
 * Turns a RigFrame (what the server timeline says) into a body pose: head, face, arms, legs. Pure maths, no
 * three.js, so it is unit-tested. Conventions: the character faces +z; a shoulder's rotation.x NEGATIVE swings an
 * arm forward, rotation.z swings it sideways (positive = towards +x, the character's left).
 */
import { feelingOf } from './emotion';
import type { GestureName, RigFrame } from './performance';

export interface Arm {
  sx: number; sy: number; sz: number; // shoulder rotation
  ex: number; // elbow bend (negative = forearm up and forward)
  curl: number; // 0 open hand .. 1 fist
  point: number; // 0..1 index finger extended
}

export interface Pose {
  headX: number; headY: number; headZ: number;
  lean: number; // body leans forward (+)
  brow: number; // -1 furrowed .. +1 raised
  browTilt: number; // outer ends up/down
  smile: number; // 0..1
  open: number; // jaw open 0..1
  eyeX: number; eyeY: number;
  blink: number; // 0 open .. 1 closed
  shrug: number; // shoulders up (+) / down (-)
  bodyY: number; // bounce
  bodyZ: number; // walking in from the back of the room
  step: number; // leg swing phase (radians); stepAmp = how far
  stepAmp: number;
  armL: Arm; armR: Arm;
  // face
  browInner: number; browOuter: number; browPinch: number;
  lidTop: number; lidLow: number; pupil: number;
  corner: number; // mouth corners, -1 frown .. 1 smile
  wide: number; round: number; press: number; bite: number; tongue: number; teeth: number;
  blush: number; tears: number;
  // body
  sway: number; // hips side to side
  twist: number; // torso turns
}

const arm = (sx = 0.05, sz = 0.08, ex = -0.18, curl = 0.35, sy = 0, point = 0): Arm => ({ sx, sy, sz, ex, curl, point });

export const restPose = (): Pose => ({
  headX: 0, headY: 0, headZ: 0, lean: 0, brow: 0, browTilt: 0, smile: 0.25, open: 0, eyeX: 0, eyeY: 0, blink: 0, shrug: 0, bodyY: 0, bodyZ: 0, step: 0, stepAmp: 0,
  armL: arm(0.05, 0.08), armR: arm(0.05, -0.08),
  browInner: 0, browOuter: 0, browPinch: 0, lidTop: 0, lidLow: 0, pupil: 0, corner: 0.25, wide: 0, round: 0, press: 0, bite: 0, tongue: 0, teeth: 0, blush: 0, tears: 0, sway: 0, twist: 0,
});

const sin = Math.sin;
const bell = (p: number) => sin(Math.PI * Math.min(1, Math.max(0, p))); // 0 -> 1 -> 0 across a gesture
const ease = (x: number) => x * x * (3 - 2 * x);

type Apply = (pose: Pose, p: number, t: number) => void;

const GESTURES: Record<GestureName, Apply> = {
  walk_in: () => undefined, // handled by walkIn
  wave: (pose, p, t) => {
    const b = bell(p * 1.1);
    pose.armR = arm(-0.35 * b + 0.05, 0, -0.5 * b - 0.18, 0, -0.2);
    pose.armR.sz = -(0.08 + 1.8 * b);
    pose.armR.ex = -0.35 * b - 0.18 + 0.45 * b * sin(t * 11);
    pose.armR.curl = 0.05;
    pose.smile = Math.max(pose.smile, 0.9 * b);
    pose.brow = Math.max(pose.brow, 0.6 * b);
  },
  hold_on: (pose, p) => {
    const b = bell(p);
    for (const [a, s] of [[pose.armL, 1], [pose.armR, -1]] as const) {
      a.sx = 0.05 - 0.95 * b; a.sz = s * (0.08 + 0.3 * b); a.ex = -0.18 - 1.05 * b; a.curl = 0.05;
    }
    pose.brow = Math.max(pose.brow, 0.7 * b);
    pose.headZ += 0.06 * b;
  },
  fun_fact: (pose, p, t) => {
    const b = bell(p);
    pose.armR.sx = 0.05 - 0.95 * b; pose.armR.sz = -0.08 - 0.45 * b; pose.armR.ex = -0.18 - 1.7 * b + 0.12 * b * sin(t * 9);
    pose.armR.curl = 0.9; pose.armR.point = b;
    pose.brow = Math.max(pose.brow, 0.8 * b);
    pose.smile = Math.max(pose.smile, 0.7 * b);
  },
  excited: (pose, p, t) => {
    const b = bell(p);
    for (const [a, s] of [[pose.armL, 1], [pose.armR, -1]] as const) {
      a.sx = 0.05 - 0.45 * b; a.sz = s * (0.1 + 0.2 * b); a.ex = -0.18 - 1.35 * b + 0.2 * b * sin(t * 14 + s); a.curl = 0.2;
    }
    pose.brow = Math.max(pose.brow, 0.9 * b);
    pose.smile = Math.max(pose.smile, 0.85 * b);
    pose.bodyY += 0.015 * b * Math.abs(sin(t * 7));
  },
  celebrate: (pose, p, t) => {
    const b = bell(Math.min(1, p * 1.3));
    for (const [a, s] of [[pose.armL, 1], [pose.armR, -1]] as const) {
      a.sx = 0.05 - 2.4 * b; a.sz = s * (0.08 + 0.35 * b); a.ex = -0.18 - 0.7 * b + 0.18 * b * sin(t * 12); a.curl = 0.9 * b;
    }
    pose.smile = Math.max(pose.smile, 1 * b);
    pose.brow = Math.max(pose.brow, 0.8 * b);
    pose.bodyY += 0.03 * b * Math.abs(sin(t * 9));
    pose.headX -= 0.12 * b;
  },
  sigh: (pose, p) => {
    const b = bell(p);
    pose.shrug -= 0.03 * b; pose.headX += 0.2 * b; pose.lean -= 0.04 * b; pose.brow = Math.min(pose.brow, -0.2 * b); pose.browTilt += 0.5 * b;
    pose.smile = Math.min(pose.smile, 0.25 * (1 - b)); pose.blink = Math.max(pose.blink, 0.8 * bell(p * 1.4));
  },
  adjust_glasses: (pose, p, t) => {
    const b = bell(Math.min(1, p * 1.2));
    pose.armR.sx = 0.05 - 1.15 * b; pose.armR.sz = -0.08 - 0.05 * b; pose.armR.ex = -0.18 - 2.2 * b + 0.06 * b * sin(t * 8);
    pose.armR.curl = 0.6; pose.armR.point = 0.8 * b;
    pose.headX += 0.05 * b;
  },
  adjust_tie: (pose, p) => {
    const b = bell(p);
    pose.armR.sx = 0.05 - 0.55 * b; pose.armR.sz = -0.08 + 0.05 * b; pose.armR.ex = -0.18 - 1.75 * b; pose.armR.curl = 0.7;
    pose.headX += 0.06 * b; pose.smile = Math.max(pose.smile, 0.5 * b);
  },
  laugh: (pose, p, t) => {
    const b = bell(p);
    pose.smile = Math.max(pose.smile, b); pose.open = Math.max(pose.open, 0.55 * b * (0.7 + 0.3 * sin(t * 18)));
    pose.shrug += 0.012 * b * sin(t * 18); pose.headX -= 0.14 * b; pose.blink = Math.max(pose.blink, 0.5 * b);
    pose.bodyY += 0.006 * b * sin(t * 18);
  },
  tilt: (pose, p) => {
    const b = bell(Math.min(1, p * 1.4));
    pose.headZ += 0.2 * b; pose.brow = Math.max(pose.brow, 0.7 * b); pose.lean += 0.05 * b;
  },
  nod: (pose, p) => {
    pose.headX += 0.14 * sin(p * Math.PI * 2) * (1 - p * 0.3);
  },
};

/** Idle/listening/thinking/speaking behaviour plus any gestures in progress, as target values. `t` is seconds. */
export function targetPose(frame: RigFrame, t: number): Pose {
  const pose = restPose();
  pose.shrug = 0.004 * sin(t * 1.5);
  pose.headY = 0.05 * sin(t * 0.37);
  pose.headZ = 0.015 * sin(t * 0.5);
  pose.eyeX = 0.12 * sin(t * 0.43); pose.eyeY = 0.05 * sin(t * 0.61);

  if (frame.state === 'listening') {
    pose.lean = 0.07; pose.brow = 0.4; pose.smile = 0.35; pose.headZ += 0.08;
    pose.headX += 0.05 * Math.max(0, sin(t * 1.9)) ; // small encouraging nods
  } else if (frame.state === 'thinking') {
    pose.eyeX = -0.35; pose.eyeY = 0.35; pose.brow = 0.25; pose.browTilt = 0.4; pose.headZ += 0.07; pose.smile = 0.1;
    pose.armR.sx = -0.95; pose.armR.sz = -0.05; pose.armR.ex = -2.15; pose.armR.curl = 0.8; // a hand to the chin
  } else if (frame.speaking) {
    const m = frame.mouth;
    pose.open = Math.min(1, m * 1.15);
    pose.smile = 0.3 + 0.25 * (1 - m);
    pose.headX += 0.05 * m * sin(t * 6) - 0.02; pose.headY += 0.05 * sin(t * 1.3);
    pose.brow = 0.15 + 0.35 * m;
    // "talking hands": small beats that follow the voice
    const energy = Math.min(1, m * 1.4);
    pose.armL.sx = 0.05 - (0.35 + 0.35 * sin(t * 1.7)) * energy; pose.armL.sz = 0.1 + 0.15 * energy; pose.armL.ex = -0.2 - (0.8 + 0.4 * sin(t * 2.3 + 1)) * energy;
    pose.armR.sx = 0.05 - (0.3 + 0.35 * sin(t * 1.4 + 2)) * energy; pose.armR.sz = -0.1 - 0.15 * energy; pose.armR.ex = -0.2 - (0.8 + 0.4 * sin(t * 2.1)) * energy;
  }

  pose.sway = 0.012 * sin(t * 0.45); pose.twist = 0.03 * sin(t * 0.31);
  // eyes make small quick jumps, as real eyes do
  const jump = Math.floor(t * 1.4);
  pose.eyeX += 0.07 * sin(jump * 12.9898); pose.eyeY += 0.04 * sin(jump * 78.233);

  // what he feels: face first, then the whole body
  const f = feelingOf(frame.emotion);
  pose.browInner = f.browInner; pose.browOuter = f.browOuter; pose.browPinch = f.browPinch;
  pose.brow += f.browLift; pose.lidTop = f.lidTop; pose.lidLow = f.lidLow; pose.pupil = f.pupil;
  pose.blush = f.blush; pose.tears = f.tears;
  pose.headX += f.headX; pose.headZ += f.headZ; pose.lean += f.lean; pose.shrug += 0.028 * f.shoulders;
  pose.eyeY += 0.5 * f.gazeY;
  pose.bodyY += 0.012 * f.bounce * Math.abs(sin(t * 5.2));
  pose.sway += 0.025 * f.bounce * sin(t * 2.6);
  if (f.tremble > 0) { pose.headY += 0.025 * f.tremble * sin(t * 37); pose.sway += 0.004 * f.tremble * sin(t * 43); }
  for (const [a, s] of [[pose.armL, 1], [pose.armR, -1]] as const) {
    a.sz += s * 0.28 * f.armsOut; a.ex -= 0.75 * f.armsOut; a.curl = a.curl * (1 - f.fists) + f.fists;
    a.sx -= 0.2 * f.armsOut;
    a.sz += s * 0.012 * f.tremble * sin(t * 31 + s);
  }
  if (frame.emotion?.name === 'afraid') { // hands drawn in to the chest
    const k = frame.emotion.level;
    for (const [a, s] of [[pose.armL, 1], [pose.armR, -1]] as const) { a.sx -= 0.55 * k; a.sz -= s * 0.2 * k; a.ex -= 1.0 * k; }
  }

  for (const g of frame.gestures) GESTURES[g.name](pose, g.p, t);

  // the mouth: smile or frown from the feeling and gestures, lip shape from the word being said
  pose.corner = Math.max(-1, Math.min(1, pose.smile + f.corner - 0.15 * (f.corner < 0 ? 1 : 0)));
  const lips = frame.speaking ? frame.lips : undefined;
  if (lips) {
    pose.open = Math.min(1, pose.open * lips.open);
    pose.press = lips.press; pose.bite = lips.bite; pose.tongue = lips.tongue;
  }
  pose.wide = Math.min(1, (lips?.wide ?? 0) * 0.7 + f.wide);
  pose.round = Math.min(1, (lips?.round ?? 0) + (frame.speaking ? 0.35 : 1) * f.round);
  if (!frame.speaking) pose.open = Math.max(pose.open, f.openBias);
  pose.teeth = Math.min(1, Math.max(f.teeth, pose.open * 1.6));

  if (frame.walkIn < 1) {
    const w = ease(frame.walkIn);
    pose.bodyZ = -2.6 * (1 - w);
    pose.stepAmp = 0.6 * (1 - w * 0.4);
    pose.step = frame.walkIn * 14;
    pose.armL.sx = 0.05 + 0.5 * sin(pose.step + Math.PI); pose.armR.sx = 0.05 + 0.5 * sin(pose.step);
    pose.bodyY = 0.02 * Math.abs(sin(pose.step));
  }
  return pose;
}

const numericKeys: (keyof Pose)[] = ['headX', 'headY', 'headZ', 'lean', 'brow', 'browTilt', 'smile', 'open', 'eyeX', 'eyeY', 'blink', 'shrug', 'bodyY', 'bodyZ', 'step', 'stepAmp',
  'browInner', 'browOuter', 'browPinch', 'lidTop', 'lidLow', 'pupil', 'corner', 'wide', 'round', 'press', 'bite', 'tongue', 'teeth', 'blush', 'tears', 'sway', 'twist'];
const armKeys: (keyof Arm)[] = ['sx', 'sy', 'sz', 'ex', 'curl', 'point'];

/** Move `cur` toward `target`. `rate` is how fast (per second); the mouth follows quickly so lips stay locked to the voice. */
export function approach(cur: Pose, target: Pose, dt: number): Pose {
  const k = (rate: number) => 1 - Math.exp(-rate * dt);
  for (const key of numericKeys) {
    const rate = key === 'open' || key === 'press' ? 38 : key === 'wide' || key === 'round' || key === 'bite' || key === 'tongue' ? 22 : key === 'eyeX' || key === 'eyeY' ? 25 : key === 'blink' ? 30 : key === 'bodyZ' || key === 'step' || key === 'stepAmp' ? 60 : 9;
    (cur[key] as number) += ((target[key] as number) - (cur[key] as number)) * k(rate);
  }
  for (const side of ['armL', 'armR'] as const) {
    for (const key of armKeys) cur[side][key] += (target[side][key] - cur[side][key]) * k(8);
  }
  return cur;
}
