/**
 * Movement for the drawn (anime) Dr. Theo. The face and head come from the same pose maths as before (feelings, lips,
 * gestures); the hands are placed directly in the picture, so a hand really reaches his chin, his glasses or his tie.
 * Pure maths (unit-tested). Picture units: 400 wide, 640 high; his right hand is on OUR left.
 */
import type { RigFrame } from './performance';
import { Pose, targetPose } from './pose';

export type HandShape = 'relax' | 'open' | 'point' | 'fist';

export interface Hand {
  x: number; y: number; // wrist
  angle: number; // degrees the fingers point: 0 down, 180 up
  shape: HandShape;
}

export interface AnimePose {
  face: Pose;
  yaw: number; pitch: number; roll: number; // head: radians
  x: number; y: number; // whole body
  lean: number; // + towards us (drawn slightly larger)
  shoulders: number; // + raised
  left: Hand; right: Hand; // left/right as WE see them
  glint: number; // 0..1 flash on the glasses
}

const bell = (p: number) => Math.sin(Math.PI * Math.min(1, Math.max(0, p)));
/** Fast up, hold, fast down: how a drawn gesture reads best. */
const hold = (p: number) => Math.min(1, bell(p) * 1.7);

const REST_LEFT: Hand = { x: 106, y: 530, angle: 5, shape: 'relax' };
const REST_RIGHT: Hand = { x: 294, y: 530, angle: -5, shape: 'relax' };

const toward = (h: Hand, to: Hand, k: number): Hand => ({
  x: h.x + (to.x - h.x) * k, y: h.y + (to.y - h.y) * k, angle: h.angle + (to.angle - h.angle) * k, shape: k > 0.45 ? to.shape : h.shape,
});
const hand = (x: number, y: number, angle: number, shape: HandShape): Hand => ({ x, y, angle, shape });

/** Small habits when nothing else is happening: touching his glasses, a hand on the tie, looking at the window. */
export function idleHabit(t: number): { name: 'none' | 'glasses' | 'tie' | 'look'; k: number } {
  const slot = Math.floor(t / 9);
  const pick = Math.abs(Math.sin(slot * 91.7)) % 1;
  const p = (t - slot * 9 - 5) / 2.4;
  if (p < 0 || p > 1) return { name: 'none', k: 0 };
  return { name: pick < 0.34 ? 'glasses' : pick < 0.67 ? 'tie' : 'look', k: hold(p) };
}

export function animePose(frame: RigFrame, t: number): AnimePose {
  const face = targetPose(frame, t);
  let left = { ...REST_LEFT, y: REST_LEFT.y + 3 * Math.sin(t * 1.6) };
  let right = { ...REST_RIGHT, y: REST_RIGHT.y + 3 * Math.sin(t * 1.6 + 0.4) };
  let glint = 0;
  let x = 0, y = 0;
  let yaw = face.headY, pitch = face.headX;

  const feel = frame.emotion?.name ?? 'neutral';
  const k = frame.emotion?.level ?? 0;

  if (frame.speaking) {
    // conversational beats: the leading hand changes every few seconds, rising with the voice
    const energy = Math.min(1, frame.mouth * 1.3);
    const phase = Math.floor(t / 2.7) % 4;
    const lift = 0.55 + 0.45 * energy;
    const bob = Math.sin(t * 5.3) * 9 * energy;
    if (phase === 0) right = toward(right, hand(285, 400 + bob, 150, 'open'), lift);
    if (phase === 1) left = toward(left, hand(112, 396 + bob, -148, 'open'), lift);
    if (phase === 2) { left = toward(left, hand(128, 430 + bob, -115, 'open'), lift); right = toward(right, hand(272, 430 - bob, 115, 'open'), lift); }
    if (phase === 3) right = toward(right, hand(284, 372 + bob, 170, 'relax'), lift * 0.8);
  } else if (frame.state === 'thinking') {
    left = hand(182, 296, 196, 'fist'); // knuckles under his chin
    right = hand(232, 452, 80, 'relax'); // the other arm across his middle
  } else if (frame.state === 'listening') {
    left = hand(180, 462, -62, 'relax'); right = hand(220, 468, 62, 'relax'); // hands together, attentive
  }

  // what he feels
  if (feel === 'happy' && !frame.speaking) { left = toward(left, hand(168, 385, -165, 'relax'), k); right = toward(right, hand(232, 385, 165, 'relax'), k); }
  if (feel === 'sad') { left = toward(left, hand(188, 512, -35, 'relax'), k); right = toward(right, hand(214, 516, 35, 'relax'), k); }
  if (feel === 'angry') {
    const shake = Math.sin(t * 34) * 2.5 * k;
    left = toward(left, hand(112 + shake, 402, 178, 'fist'), k); right = toward(right, hand(288 - shake, 402, 182, 'fist'), k);
  }
  if (feel === 'surprised') { left = toward(left, hand(86, 344, -168, 'open'), k); right = toward(right, hand(314, 344, 168, 'open'), k); y -= 6 * k * bell((t % 1.2) / 1.2); }
  if (feel === 'afraid') {
    const shake = Math.sin(t * 41) * 3 * k;
    left = toward(left, hand(170 + shake, 352, 172, 'fist'), k); right = toward(right, hand(232 + shake, 356, 188, 'fist'), k);
    x += shake * 0.6;
  }

  for (const g of frame.gestures) {
    const h = hold(g.p);
    switch (g.name) {
      case 'wave': left = toward(left, hand(74 + 16 * Math.sin(t * 11), 246, 180 + 22 * Math.sin(t * 11), 'open'), h); break;
      case 'fun_fact': left = toward(left, hand(98, 306 + 5 * Math.sin(t * 8), 180, 'point'), h); glint = Math.max(glint, bell((g.p - 0.15) * 2.2)); break;
      case 'hold_on': left = toward(left, hand(84, 368, 184, 'open'), h); right = toward(right, hand(316, 368, 176, 'open'), h); break;
      case 'excited': left = toward(left, hand(122, 340 + 10 * Math.sin(t * 15), 180, 'fist'), h); right = toward(right, hand(278, 340 - 10 * Math.sin(t * 15), 180, 'fist'), h); y -= 7 * h * Math.abs(Math.sin(t * 8)); break;
      case 'celebrate': left = toward(left, hand(66, 150 + 9 * Math.sin(t * 12), 195, 'fist'), h); right = toward(right, hand(334, 150 - 9 * Math.sin(t * 12), 165, 'fist'), h); y -= 12 * h * Math.abs(Math.sin(t * 9)); break;
      case 'adjust_glasses': left = toward(left, hand(120, 270 + 2 * Math.sin(t * 9), 128, 'point'), h); glint = Math.max(glint, bell((g.p - 0.5) * 2.6)); break;
      case 'adjust_tie': left = toward(left, hand(182 + 5 * Math.sin(t * 7), 366, 128, 'fist'), h); break;
      case 'laugh': right = toward(right, hand(228, 452, 100, 'open'), h); y -= 3 * h * Math.abs(Math.sin(t * 16)); pitch -= 0.06 * h; break;
      case 'sigh': y += 6 * bell(g.p); break;
      case 'tilt': right = toward(right, hand(318, 400, 140, 'open'), h * 0.85); break; // "your turn"
      default: break;
    }
  }

  if (!frame.speaking && frame.state === 'idle' && frame.gestures.length === 0 && feel === 'neutral') {
    const habit = idleHabit(t);
    if (habit.name === 'glasses') { left = toward(left, hand(120, 270, 128, 'point'), habit.k); glint = Math.max(glint, habit.k > 0.9 ? 0.8 : 0); }
    if (habit.name === 'tie') left = toward(left, hand(184, 366, 128, 'fist'), habit.k);
    if (habit.name === 'look') { yaw += 0.28 * habit.k; face.eyeX += 0.6 * habit.k; face.eyeY += 0.2 * habit.k; }
  }

  if (frame.walkIn < 1) { // strides in from the side
    const w = frame.walkIn * frame.walkIn * (3 - 2 * frame.walkIn);
    x = -300 * (1 - w);
    y = -Math.abs(Math.sin(frame.walkIn * Math.PI * 6)) * 12 * (1 - 0.6 * w);
    const swing = Math.sin(frame.walkIn * Math.PI * 6) * 30 * (1 - w);
    left = { ...REST_LEFT, x: REST_LEFT.x + swing }; right = { ...REST_RIGHT, x: REST_RIGHT.x + swing };
    yaw += 0.18 * (1 - w);
  }

  return { face, yaw, pitch, roll: face.headZ, x, y, lean: face.lean, shoulders: face.shrug, left, right, glint };
}

/** Where the elbow goes for a wrist position: two bones, bent outwards and down. */
export function elbowFor(shoulder: [number, number], wrist: [number, number], upper: number, fore: number, side: 1 | -1): { elbow: [number, number]; wrist: [number, number] } {
  const dx = wrist[0] - shoulder[0], dy = wrist[1] - shoulder[1];
  const raw = Math.hypot(dx, dy) || 1;
  // a hand held near the shoulder means the arm points towards us: draw the bones shorter, as an artist would
  const short = Math.max(0.56, Math.min(1, raw / 170));
  upper *= short; fore *= short;
  const d = Math.min(upper + fore - 0.5, Math.max(Math.abs(upper - fore) + 0.5, raw));
  const ux = dx / raw, uy = dy / raw;
  const a = (upper * upper - fore * fore + d * d) / (2 * d);
  const h = Math.sqrt(Math.max(0, upper * upper - a * a));
  const mx = shoulder[0] + ux * a, my = shoulder[1] + uy * a;
  const one: [number, number] = [mx - uy * h, my + ux * h], two: [number, number] = [mx + uy * h, my - ux * h];
  // side -1 is our left: prefer the elbow that sticks further out and hangs lower
  const score = (e: [number, number]) => 0.55 * side * (e[0] - shoulder[0]) + (e[1] - shoulder[1]);
  return { elbow: score(one) >= score(two) ? one : two, wrist: [shoulder[0] + ux * d, shoulder[1] + uy * d] };
}
