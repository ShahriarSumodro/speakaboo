import React from 'react';
import { Circle, G, Path } from 'react-native-svg';
import { elbowFor, Hand } from './animePose';
import { INK, LINE, line } from './animeInk';

/** Dr. Theo's body in picture units (400 x 640). The shoulders sit at y = 312 and move up and down with him. */
const n = (v: number) => v.toFixed(1);
type P = [number, number];

const TORSO = 'M176 268 C170 290 142 294 124 306 C110 318 112 350 122 384 C130 420 136 452 134 488 L130 520 L270 520 L266 488 C264 452 270 420 278 384 C288 350 290 318 276 306 C258 294 230 290 224 268 Z';
const VEST = 'M162 292 C142 298 128 306 126 322 C130 350 130 366 124 380 C132 420 138 452 136 488 L134 512 Q200 524 266 512 L264 488 C262 452 268 420 276 380 C270 366 270 350 274 322 C272 306 258 298 238 292 L200 388 Z';

function Torso() {
  return (
    <G>
      {/* trousers, belt */}
      <Path d="M134 506 L266 506 L274 640 L214 640 L200 566 L186 640 L126 640 Z" fill={INK.trousers} stroke={LINE} strokeWidth={2.4} strokeLinejoin="round" />
      <Path d="M200 566 L190 640 L168 640 Q190 590 188 548 Z M236 520 L262 640 L274 640 L264 524 Z" fill={INK.trousersShade} />
      <Path d="M158 540 q10 22 6 46 M244 536 q-8 20 -4 40 M200 522 v34" {...line(1.6)} />
      <Path d="M133 500 H267 L268 520 H132 Z" fill="#46302A" stroke={LINE} strokeWidth={2.2} />
      <Path d="M188 497 h26 v26 h-26 Z M194 503 h14 v14 h-14 Z" fill={INK.gold} fillRule="evenodd" stroke={LINE} strokeWidth={1.6} />
      {/* shirt */}
      <Path d={TORSO} fill={INK.shirt} stroke={LINE} strokeWidth={2.4} strokeLinejoin="round" />
      <Path d="M170 296 L200 388 L182 330 Z M230 296 L214 346 L236 308 Z" fill={INK.shirtShade} />
      {/* vest with cel shadow, ribbing, buttons, pocket */}
      <Path d={VEST} fill={INK.vest} stroke={LINE} strokeWidth={2.4} strokeLinejoin="round" />
      <Path d="M276 380 C270 366 270 350 274 322 C262 340 250 372 254 412 C258 452 246 490 240 516 Q256 516 266 512 L264 488 C262 452 268 420 276 380 Z" fill={INK.vestShade} />
      <Path d="M126 322 C130 350 130 366 124 380 C134 372 142 354 142 330 Z M162 292 L200 388 L190 388 L154 298 Z M238 292 L200 388 L212 380 L246 296 Z" fill={INK.vestShade} />
      <Path d="M134 360 C144 374 146 392 142 408 M144 440 q22 10 38 4 M150 470 q16 8 34 4 M256 436 q-14 12 -30 8" {...line(1.6, INK.vestShade)} />
      <Path d="M154 298 L200 394 L246 298" {...line(7, INK.vestShade)} />
      <Path d="M135 492 Q200 506 265 492" {...line(2, INK.vestShade)} />
      {Array.from({ length: 22 }, (_, i) => <Path key={i} d={`M${139 + i * 5.8} ${496 + 5 * Math.sin((i / 21) * Math.PI)} v14`} {...line(1.3, INK.vestShade)} />)}
      {[418, 446, 474].map((y) => (
        <G key={y}><Circle cx={200} cy={y} r={5.4} fill="#5A2C1C" stroke={LINE} strokeWidth={1.6} /><Circle cx={198.4} cy={y - 1.6} r={1.5} fill="#E7A27C" /></G>
      ))}
      <Path d="M222 366 q18 5 36 -2" {...line(3.4, INK.vestShade)} />
      <Path d="M232 344 v24 h7 v-24 q-3.5 -8 -7 0 Z" fill="#3A6FC4" stroke={LINE} strokeWidth={1.4} />
      <Path d="M244 348 v19 h7 v-19 q-3.5 -8 -7 0 Z" fill="#D2453A" stroke={LINE} strokeWidth={1.4} />
      {/* museum name badge with a tiny fossil */}
      <Path d="M140 344 h34 v20 h-34 Z" fill="#FBF3DC" stroke={LINE} strokeWidth={1.4} />
      <Path d="M147 354 a5 5 0 1 1 5 5 a3.2 3.2 0 1 1 -1.4 -6" {...line(1.4, '#8A6A3A')} />
      <Path d="M158 351 h12 M158 357 h9" {...line(1.6, '#6B5236')} />
      {/* tie */}
      <Path d="M192 300 L208 300 L212 312 L200 320 L188 312 Z" fill={INK.tie} stroke={LINE} strokeWidth={2} strokeLinejoin="round" />
      <Path d="M193 318 L207 318 L215 372 L200 392 L185 372 Z" fill={INK.tie} stroke={LINE} strokeWidth={2} strokeLinejoin="round" />
      <Path d="M207 318 L215 372 L200 392 L204 366 Z M200 320 L212 312 L207 322 Z" fill={INK.tieShade} />
      {[[198, 334], [203, 350], [195, 364], [205, 374]].map(([x, y]) => <Circle key={y} cx={x} cy={y} r={2.2} fill={INK.tieDot} />)}
    </G>
  );
}

/** Neck and collar, drawn after the head's shadow so the chin sits over them. */
function Collar() {
  return (
    <G>
      <Path d="M180 240 L180 288 Q200 306 220 288 L220 240 Z" fill={INK.skin} stroke={LINE} strokeWidth={2.2} />
      <Path d="M181 246 Q200 280 219 246 L219 268 Q200 290 181 268 Z" fill={INK.skinShade} />
      <Path d="M180 272 L199 300 L180 318 L164 288 Z" fill={INK.shirt} stroke={LINE} strokeWidth={2.2} strokeLinejoin="round" />
      <Path d="M220 272 L201 300 L220 318 L236 288 Z" fill={INK.shirt} stroke={LINE} strokeWidth={2.2} strokeLinejoin="round" />
      <Path d="M180 272 L170 288 L180 308 Z M220 272 L230 288 L220 308 Z" fill={INK.shirtShade} />
    </G>
  );
}

const HANDS = {
  // wrist at (0,0), fingers towards +y, thumb on +x
  relax: ['M-10 -2 C-14 10 -14 22 -10 30 C-9 36 -4 36 -3 31 C-2 37 4 37 4 31 C6 36 11 34 10 28 C14 24 12 16 14 14 C20 20 24 18 20 10 C18 4 12 0 10 -2 Z', 'M-4 18 L-3 30 M3 18 L4 30 M9 17 L10 27 M10 6 Q13 10 14 14'],
  open: ['M-11 -2 C-16 8 -18 16 -24 26 C-27 32 -21 35 -18 30 L-12 22 L-14 39 C-15 45 -8 46 -7 40 L-4 24 L-3 44 C-3 50 5 50 5 44 L5 24 L9 40 C11 46 17 43 15 37 L12 18 C20 18 28 12 25 8 C22 4 18 10 12 6 L10 -2 Z', 'M-6 14 q8 6 16 -1 M-8 8 q6 -4 14 0'],
  // the INDEX finger, at the thumb's side of the hand (a middle-finger-looking drawing must never happen); thumb held out
  point: ['M-11 -2 C-16 6 -16 18 -11 23 C-8 27 -3 26 -2 23 C0 27 4 26 5 23 L5 46 C5 52 14 52 14 46 L13 18 C16 14 18 12 22 16 C26 20 31 16 27 10 C23 3 15 1 10 -2 Z', 'M-8 14 q3 5 6 3 M-1 16 q2 5 6 3 M13 18 q-2 -6 -7 -7'],
  fist: ['M-11 -2 C-17 6 -17 18 -11 24 C-8 29 -3 28 -2 25 C0 29 6 29 7 25 C10 27 14 24 13 20 C19 18 20 10 15 5 L10 -2 Z', 'M-8 15 q3 6 6 3 M-1 17 q3 6 7 2 M13 7 q-6 2 -8 8'],
} as const;

function HandShapeDrawing({ at, hand, side }: { at: P; hand: Hand; side: 1 | -1 }) {
  const [outline, creases] = HANDS[hand.shape];
  return (
    <G transform={`translate(${n(at[0])} ${n(at[1])}) rotate(${n(hand.angle)}) scale(${-side * 1.12} 1.12)`}>
      <Path d={outline} fill={INK.skin} stroke={LINE} strokeWidth={2} strokeLinejoin="round" />
      <Path d={creases} {...line(1.3, INK.skinLine)} />
    </G>
  );
}

/** One sleeve as a single smooth shape from shoulder through elbow to wrist, then the cuff and the hand. */
export function AnimeArm({ side, hand, shoulderY }: { side: 1 | -1; hand: Hand; shoulderY: number }) {
  const s: P = [200 + side * 72, shoulderY];
  const { elbow: e, wrist: w } = elbowFor(s, [hand.x, hand.y], 112, 106, side);
  const norm = (a: P, b: P): P => { const dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1; return [-dy / l, dx / l]; };
  const a = norm(s, e), b = norm(e, w);
  const m: P = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
  const ml = Math.max(0.55, Math.hypot(m[0], m[1]));
  const mid: P = [m[0] / ml, m[1] / ml];
  const at = (p: P, v: P, k: number) => `${n(p[0] + v[0] * k)} ${n(p[1] + v[1] * k)}`;
  // straight upper arm and forearm with only the elbow rounded, so he has bones and not noodles
  const along = (from: P, to: P, k: number): P => [from[0] + (to[0] - from[0]) * k, from[1] + (to[1] - from[1]) * k];
  const e1 = along(e, s, 0.2), e2 = along(e, w, 0.2);
  const cap = along(s, e, -0.13);
  const sleeve = `M${at(s, a, 21)} L${at(e1, a, 17)} Q${at(e, mid, 19)} ${at(e2, b, 16)} L${at(w, b, 12.5)} L${at(w, b, -12.5)} L${at(e2, b, -16)} Q${at(e, mid, -17)} ${at(e1, a, -17)} L${at(s, a, -21)} C${at(cap, a, -18)} ${at(cap, a, 18)} ${at(s, a, 21)} Z`;
  const inner = side; // which edge faces the body, for the shadow
  const foreLength = Math.hypot(w[0] - e[0], w[1] - e[1]) || 1;
  const dir: P = [(w[0] - e[0]) / foreLength, (w[1] - e[1]) / foreLength];
  const cuffBase: P = [w[0] - dir[0] * 16, w[1] - dir[1] * 16];
  return (
    <G>
      <Path d={sleeve} fill={INK.shirt} stroke={LINE} strokeWidth={2.4} strokeLinejoin="round" />
      <Path d={`M${at(s, a, 16 * inner)} L${at(e, mid, 13 * inner)} L${at(w, b, 9 * inner)} L${at(w, b, 3 * inner)} L${at(e, mid, 4 * inner)} L${at(s, a, 8 * inner)} Z`} fill={INK.shirtShade} />
      {/* cloth bunching at the elbow */}
      <Path d={`M${at(e, mid, 13)} L${at([e[0] + dir[0] * 7, e[1] + dir[1] * 7], mid, 2)} M${at([e[0] + dir[0] * 15, e[1] + dir[1] * 15], b, -11)} L${at([e[0] + dir[0] * 20, e[1] + dir[1] * 20], b, -2)}`} {...line(1.5, '#8E9CC0')} />
      <Path d={`M${at(cuffBase, b, 14)} L${at(w, b, 14.5)} L${at(w, b, -14.5)} L${at(cuffBase, b, -14)} Z`} fill={INK.shirt} stroke={LINE} strokeWidth={2.2} strokeLinejoin="round" />
      <Circle cx={w[0] - dir[0] * 8 + b[0] * 9 * side} cy={w[1] - dir[1] * 8 + b[1] * 9 * side} r={2.6} fill={INK.gold} stroke={LINE} strokeWidth={1} />
      <HandShapeDrawing at={w} hand={hand} side={side} />
      {side === 1 ? (
        <G>
          <Path d={`M${at([w[0] - dir[0] * 1, w[1] - dir[1] * 1], b, 13)} L${at([w[0] - dir[0] * 1, w[1] - dir[1] * 1], b, -13)}`} {...line(6, '#3B2A24')} />
          <Circle cx={w[0] - dir[0]} cy={w[1] - dir[1]} r={7} fill={INK.gold} stroke={LINE} strokeWidth={1.4} />
          <Circle cx={w[0] - dir[0]} cy={w[1] - dir[1]} r={4.4} fill="#FDFBF2" />
          <Path d={`M${n(w[0] - dir[0])} ${n(w[1] - dir[1])} v-3.4 M${n(w[0] - dir[0])} ${n(w[1] - dir[1])} h2.6`} {...line(1)} />
        </G>
      ) : null}
    </G>
  );
}

export const AnimeTorso = React.memo(Torso);
export const AnimeCollar = React.memo(Collar);
