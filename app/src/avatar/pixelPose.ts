/** Body pose for the 2D block-world creature, from a RigFrame. Pure maths (unit-tested); angles in degrees, offsets in grid units. */
import type { RigFrame } from './performance';

export interface PixelPose {
  x: number; // sideways offset (walking in)
  y: number; // vertical offset (hops)
  squash: number; // 1 = normal; <1 squashed (landing), >1 stretched
  headDy: number; headRot: number;
  earL: number; earR: number;
  armL: number; armR: number; // 0 = hanging, negative = raised
  tail: number;
  mouth: number; // 0..1
  eye: number; // 0 closed .. 1 open
  look: number; // eyes look up (-1) / down (+1)
  sparks: number; // 0..1 electricity around the cheeks
}

const bell = (p: number) => Math.sin(Math.PI * Math.min(1, Math.max(0, p)));

export function pixelPose(f: RigFrame, t: number, blink: boolean): PixelPose {
  const p: PixelPose = {
    x: 0, y: Math.sin(t * 2.2) * 0.35, squash: 1, headDy: 0, headRot: 0, earL: Math.sin(t * 1.3) * 2, earR: Math.sin(t * 1.1 + 1) * 2,
    armL: 6 + Math.sin(t * 2) * 2, armR: -6 - Math.sin(t * 2) * 2, tail: Math.sin(t * 2.6) * 9, mouth: 0, eye: blink ? 0.1 : 1, look: 0, sparks: 0,
  };
  if (f.state === 'listening') { p.earL = -12; p.earR = 12; p.headRot = 5; p.headDy = 0.4; }
  if (f.state === 'thinking') { p.look = -1; p.headRot = -6; p.tail = Math.sin(t * 1.2) * 4; p.armR = -70; }
  if (f.speaking) {
    p.mouth = f.mouth;
    p.headDy = 0.5 * f.mouth;
    p.earL += Math.sin(t * 9) * 4 * f.mouth; p.earR -= Math.sin(t * 9) * 4 * f.mouth;
    p.armL = 14 + Math.sin(t * 5) * 18 * f.mouth; p.armR = -14 - Math.sin(t * 4.3) * 18 * f.mouth;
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
  if (f.walkIn < 1) { // hops in from the left
    p.x = -70 * (1 - f.walkIn);
    p.y = -Math.abs(Math.sin(f.walkIn * Math.PI * 7)) * 4;
    p.squash = 1 + 0.08 * Math.sin(f.walkIn * Math.PI * 14);
  }
  return p;
}
