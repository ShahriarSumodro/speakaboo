/** Body pose for the 2D block-world creature, from a RigFrame. Pure maths (unit-tested); angles in degrees, offsets in grid units. */
import { calmFeeling, EmotionName, Feeling, feelingOf } from './emotion';
import type { RigFrame } from './performance';

export interface PixelPose {
  x: number; // sideways offset (walking in)
  y: number; // vertical offset (hops)
  squash: number; // 1 = normal; <1 squashed (landing), >1 stretched
  lean: number; // whole body tilt
  headDy: number; headRot: number;
  earL: number; earR: number;
  armL: number; armR: number; // 0 = hanging, negative = raised (right arm), positive = raised (left arm)
  footL: number; footR: number; // lifted
  tail: number;
  mouth: number; // 0..1
  corner: number; wide: number; round: number; press: number; bite: number;
  eye: number; // 0 closed .. 1 open
  lookX: number; look: number; // pupils: sideways, up (-1) / down (+1)
  sparks: number; // 0..1 electricity around the cheeks
  feel: EmotionName; level: number;
  face: Feeling;
}

const bell = (p: number) => Math.sin(Math.PI * Math.min(1, Math.max(0, p)));

export function pixelPose(f: RigFrame, t: number, blink: boolean): PixelPose {
  const face = f.emotion ? feelingOf(f.emotion) : calmFeeling();
  const feel = f.emotion?.name ?? 'neutral';
  const k = f.emotion?.level ?? 0;
  const jump = Math.floor(t * 1.3);
  const p: PixelPose = {
    x: 0, y: Math.sin(t * 2.2) * 0.35, squash: 1 + 0.012 * Math.sin(t * 2.2), lean: 0, headDy: 0, headRot: Math.sin(t * 0.6) * 1.5,
    earL: Math.sin(t * 1.3) * 2, earR: Math.sin(t * 1.1 + 1) * 2, armL: 6 + Math.sin(t * 2) * 2, armR: -6 - Math.sin(t * 2) * 2, footL: 0, footR: 0,
    tail: Math.sin(t * 2.6) * 9, mouth: 0, corner: 0.5, wide: 0, round: 0, press: 0, bite: 0, eye: blink ? 0.1 : 1,
    lookX: 0.5 * Math.sin(jump * 12.9898), look: 0.3 * Math.sin(jump * 78.233), sparks: 0, feel, level: k, face,
  };
  if (f.state === 'listening') { p.earL = -12; p.earR = 12; p.headRot = 5; p.headDy = 0.4; p.lean = 2; }
  if (f.state === 'thinking') { p.look = -1; p.lookX = -0.8; p.headRot = -6; p.tail = Math.sin(t * 1.2) * 4; p.armR = -70; p.footR = Math.max(0, Math.sin(t * 5)) * 0.8; }
  if (f.speaking) {
    p.mouth = f.mouth;
    p.headDy = 0.5 * f.mouth;
    p.headRot += 3 * Math.sin(t * 2.7) * f.mouth;
    p.earL += Math.sin(t * 9) * 4 * f.mouth; p.earR -= Math.sin(t * 9) * 4 * f.mouth;
    p.armL = 14 + Math.sin(t * 5) * 18 * f.mouth; p.armR = -14 - Math.sin(t * 4.3) * 18 * f.mouth;
  }

  // the whole body shows the feeling
  if (feel === 'happy') {
    const hop = Math.abs(Math.sin(t * 5));
    p.y -= 2.4 * k * hop; p.squash += 0.05 * k * (hop - 0.5); p.tail += 22 * k * Math.sin(t * 11);
    p.armL += 45 * k; p.armR -= 45 * k; p.earL -= 6 * k * Math.sin(t * 5); p.earR += 6 * k * Math.sin(t * 5); p.sparks = 0.35 * k;
  } else if (feel === 'sad') {
    p.earL = p.earL * (1 - k) - 62 * k; p.earR = p.earR * (1 - k) + 62 * k; p.headDy += 2 * k; p.headRot += 5 * k; p.squash -= 0.07 * k;
    p.tail = p.tail * (1 - k) + 38 * k; p.armL *= 1 - 0.7 * k; p.armR *= 1 - 0.7 * k; p.look = k;
  } else if (feel === 'angry') {
    const stomp = Math.max(0, Math.sin(t * 9));
    p.earL = p.earL * (1 - k) - 34 * k; p.earR = p.earR * (1 - k) + 34 * k; p.footL = 2.2 * k * stomp; p.headDy += 1 * k;
    p.x += 0.5 * k * Math.sin(t * 40); p.armL = p.armL * (1 - k) + 55 * k; p.armR = p.armR * (1 - k) - 55 * k; p.tail = -30 * k + 8 * Math.sin(t * 18); p.sparks = 0.7 * k;
  } else if (feel === 'surprised') {
    p.earL = p.earL * (1 - k) + 4 * k; p.earR = p.earR * (1 - k) - 4 * k; p.y -= 3.5 * k * Math.abs(Math.sin(t * 2.4)); p.squash += 0.07 * k;
    p.armL = p.armL * (1 - k) + 105 * k; p.armR = p.armR * (1 - k) - 105 * k; p.tail = -22 * k; p.lean -= 3 * k; p.footL = p.footR = 1 * k;
  } else if (feel === 'afraid') {
    p.earL = p.earL * (1 - k) - 78 * k; p.earR = p.earR * (1 - k) + 78 * k; p.squash -= 0.1 * k; p.x += 0.7 * k * Math.sin(t * 47);
    p.armL = p.armL * (1 - k) + 128 * k; p.armR = p.armR * (1 - k) - 128 * k; p.tail = 48 * k + 4 * Math.sin(t * 30); p.headDy += 1.4 * k; p.lookX = Math.sin(t * 4) * k;
  }

  for (const g of f.gestures) {
    const b = bell(g.p);
    switch (g.name) {
      case 'wave': p.armR = -20 + (-130 - 25 * Math.sin(t * 12)) * b; break;
      case 'hold_on': p.armL = 100 * b; p.armR = -100 * b; break;
      case 'fun_fact': p.armR = -170 * b; p.earL -= 10 * b; p.earR += 10 * b; break;
      case 'excited': p.y -= Math.abs(Math.sin(g.p * Math.PI * 3)) * 5 * b; p.sparks = Math.max(p.sparks, b); p.armL = 70 * b; p.armR = -70 * b; break;
      case 'celebrate': p.y -= Math.abs(Math.sin(g.p * Math.PI * 4)) * 7 * b; p.sparks = 1 * b; p.armL = 150 * b; p.armR = -150 * b; p.tail += 20 * Math.sin(t * 14) * b; break;
      case 'sigh': p.headDy += 1.6 * b; p.headRot += 4 * b; p.earL = 22 * b; p.earR = -22 * b; p.eye = Math.min(p.eye, 1 - 0.8 * b); break;
      case 'adjust_glasses': case 'adjust_tie': p.armR = -125 * b; p.headRot -= 4 * b; break; // a scratch behind the ear
      case 'laugh': p.y -= Math.abs(Math.sin(t * 16)) * 1.1 * b; p.mouth = Math.max(p.mouth, 0.8 * b); p.eye = Math.min(p.eye, 1 - 0.7 * b); p.sparks = Math.max(p.sparks, 0.5 * b); break;
      case 'tilt': p.headRot += 11 * b; p.earL -= 8 * b; break;
      case 'nod': p.headDy += 1.3 * Math.sin(g.p * Math.PI * 2); break;
      default: break;
    }
  }

  const lips = f.speaking ? f.lips : undefined;
  p.corner = Math.max(-1, Math.min(1, 0.5 + face.corner * 1.2 - (face.corner < 0 ? 0.5 * k : 0)));
  p.wide = (lips?.wide ?? 0) * 0.7 + face.wide;
  p.round = Math.min(1, (lips?.round ?? 0) + (f.speaking ? 0.35 : 1) * face.round);
  p.press = lips?.press ?? 0;
  p.bite = lips?.bite ?? 0;
  if (lips) p.mouth = Math.min(1, p.mouth * lips.open);
  else if (!f.speaking) p.mouth = Math.max(p.mouth, face.openBias);

  if (f.walkIn < 1) { // hops in from the left
    p.x = -70 * (1 - f.walkIn);
    p.y = -Math.abs(Math.sin(f.walkIn * Math.PI * 7)) * 4;
    p.squash = 1 + 0.08 * Math.sin(f.walkIn * Math.PI * 14);
  }
  return p;
}
