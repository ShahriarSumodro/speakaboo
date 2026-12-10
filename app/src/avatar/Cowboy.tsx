import React from 'react';
import { G } from 'react-native-svg';
import type { Arm, CowboyPose } from './cowboyPose';
import { Brows, Eye, Mouth } from './pixelFace';
import { blob, R, sprite } from './pixels';
import { Effects } from './Zappo';

/**
 * Sheriff Dusty, an ORIGINAL wind-up toy cowboy, in the same blocky style and 40-wide grid as Zappo: a felt hat, a
 * stitched denim shirt, a fringed leather vest with a tin star, a green neckerchief, jeans, boots with spurs, a rope,
 * and the key in his back that gives him away as a toy.
 */
const LINE = '#33201A', SKIN = '#F7C9A0', SKIN2 = '#E0A478', SKINH = '#FFDFC0', HAIR = '#7A4A24';
const HAT = '#C08A4E', HATH = '#DBA766', HAT2 = '#94643A', BAND = '#B5392F', GOLD = '#F4C542', GOLD2 = '#C69220';
const SHIRT = '#4E7FC4', SHIRTH = '#6E9DDB', SHIRT2 = '#3B639C', VEST = '#7A4A2C', VESTH = '#95603B', VEST2 = '#5C351E';
const SCARF = '#2F9C6A', SCARF2 = '#217450', JEANS = '#3E5578', JEANS2 = '#2E4060', BOOT = '#6B3A20', BOOTH = '#8C5232', STITCH = '#F2E3C0';
const WH = '#FFFFFF', ROPE = '#E3C078';

const STAR = ['...k...', '..kyk..', 'kkkykkk', 'kyyyyyk', '.kyoyk.', 'kyykyyk', 'kkk.kkk'];

const HEAD: [number, number][] = [[14, 26], [12.5, 27.5], [11.5, 28.5], [11, 29], [11, 29], [11, 29], [11, 29], [11, 29], [11, 29], [11, 29], [11.5, 28.5], [12, 28], [13, 27], [14.5, 25.5], [16.5, 23.5]];
const TORSO: [number, number][] = [[15, 25], [13, 27], [12, 28], [11.5, 28.5], [12, 28], [12, 28], [12.5, 27.5], [12.5, 27.5], [12.5, 27.5], [13, 27], [13, 27]];

function WindKey({ angle }: { angle: number }) {
  const flat = Math.max(0.18, Math.abs(Math.cos((angle * Math.PI) / 180))); // turning, seen from the side
  return (
    <G>
      {R(27, 30, 6, 2.4, LINE, 'ks')}{R(27.5, 30.5, 5, 1.4, GOLD2, 'ks2')}
      <G transform={`translate(34.5 31.2) scale(1 ${flat.toFixed(2)}) translate(-34.5 -31.2)`}>
        {sprite(['.kkk.', 'kyyyk', 'ky.yk', 'kyyyk', '.kyk.', '.kyk.', 'kyyyk', 'ky.yk', 'kyyyk', '.kkk.'], 32, 26.2, 1, { k: LINE, y: GOLD }, 'key')}
      </G>
    </G>
  );
}

function Leg({ x, angle, side }: { x: number; angle: number; side: 'L' | 'R' }) {
  const out = side === 'L' ? -1 : 1;
  return (
    <G transform={`rotate(${angle.toFixed(1)} ${x + 3} 37)`}>
      {R(x - 0.7, 36, 7.4, 8.4, LINE, side + 'jo')}{R(x, 36, 6, 7.7, JEANS, side + 'j')}{R(side === 'L' ? x + 4.4 : x, 36, 1.6, 7.7, JEANS2, side + 'js')}
      {R(x + 2.6, 37, 0.5, 6, STITCH, side + 'st', 0.7)}
      {/* boot with a pointed toe turned out, stitching, heel and spur */}
      {R(x - 0.9 + (out < 0 ? -2.2 : 0), 42.4, 10, 5.6, LINE, side + 'bo')}
      {R(x - 0.2 + (out < 0 ? -2.2 : 0), 43.1, 8.6, 3.6, BOOT, side + 'b')}{R(x - 0.2 + (out < 0 ? -2.2 : 0), 43.1, 8.6, 1, BOOTH, side + 'bh')}
      {R(x, 42.4, 6, 1.2, BOOT, side + 'bt')}{R(x + 1, 43.8, 0.7, 0.7, STITCH, side + 's1')}{R(x + 2.7, 44.6, 0.7, 0.7, STITCH, side + 's2')}{R(x + 4.4, 43.8, 0.7, 0.7, STITCH, side + 's3')}
      {R(x - 0.2 + (out < 0 ? -2.2 : 0), 46.6, 8.6, 0.9, '#3A1E10', side + 'sole')}
      {sprite(['.k.', 'kyk', '.k.'], out < 0 ? x + 6.2 : x - 3.2, 44, 0.9, { k: GOLD2, y: GOLD }, side + 'spur')}
    </G>
  );
}

function Hand({ shape, side }: { shape: CowboyPose['hand']; side: 'L' | 'R' }) {
  const toward = side === 'L' ? 1 : -1; // the thumb faces the body
  return (
    <G>
      {R(-2.6, 0, 5.2, 4.6, LINE, side + 'ho')}{R(-1.9, 0.3, 3.8, 3.6, SKIN, side + 'h')}
      {shape === 'open' ? <G>{R(-1.9, 3.9, 1, 1.4, SKIN, side + 'f1')}{R(-0.5, 3.9, 1, 1.9, SKIN, side + 'f2')}{R(0.9, 3.9, 1, 1.4, SKIN, side + 'f3')}{R(toward > 0 ? 1.9 : -3.3, 1, 1.4, 1.2, SKIN, side + 'th')}</G> : null}
      {shape === 'point' ? <G>{R(toward > 0 ? 0.5 : -2, 3.6, 2.1, 5, LINE, side + 'io')}{R(toward > 0 ? 0.9 : -1.6, 3.4, 1.3, 4.7, SKIN, side + 'i')}{R(toward > 0 ? 1.9 : -3.3, 1, 1.4, 1.2, SKIN, side + 'th')}</G> : null}
      {shape === 'fist' ? <G>{R(-1.9, 2.4, 3.8, 0.5, SKIN2, side + 'k1')}{R(-0.5, 2.4, 0.5, 1.5, SKIN2, side + 'k2')}{R(0.8, 2.4, 0.5, 1.5, SKIN2, side + 'k3')}</G> : null}
    </G>
  );
}

/** A sleeve in two stiff pieces with a stitched elbow joint, a cuff and a hand. */
function ArmDrawing({ x, arm, shape, side }: { x: number; arm: Arm; shape: CowboyPose['hand']; side: 'L' | 'R' }) {
  return (
    <G transform={`translate(${x} 27) rotate(${arm.shoulder.toFixed(1)})`}>
      {R(-2.8, -1.4, 5.6, 10.6, LINE, side + 'uo')}{R(-2.1, -0.7, 4.2, 9.2, SHIRT, side + 'u')}{R(-2.1, -0.7, 1.3, 7.8, SHIRTH, side + 'uh')}
      <G transform={`translate(0 8.2) rotate(${arm.elbow.toFixed(1)})`}>
        {R(-2.7, -1, 5.4, 8.6, LINE, side + 'lo')}{R(-2, -0.4, 4, 6.6, SHIRT, side + 'l')}{R(-2, -0.4, 4, 0.7, SHIRT2, side + 'joint')}
        {R(-2.4, 5.6, 4.8, 1.8, STITCH, side + 'cuff')}{R(-0.4, 6.1, 0.8, 0.8, BAND, side + 'btn')}
        <G transform="translate(0 7.4)"><Hand shape={shape} side={side} /></G>
      </G>
    </G>
  );
}

/** The rope he spins over his head when something is worth celebrating. */
function Lasso({ t, k }: { t: number; k: number }) {
  if (k < 0.15) return null;
  const out: React.ReactNode[] = [];
  const cx = 30 + 3 * Math.cos(t * 9), cy = -9 + Math.sin(t * 9);
  for (let i = 0; i < 26; i++) {
    const a = (i / 26) * Math.PI * 2 + t * 9;
    out.push(R(cx + 13 * k * Math.cos(a) - 0.7, cy + 3.6 * k * Math.sin(a) - 0.7, 1.5, 1.5, i % 3 ? ROPE : '#B8904C', 'rope' + i));
  }
  for (let i = 1; i < 9; i++) out.push(R(cx + (39 - cx) * (i / 9), cy + 3.6 + (9 - cy) * (i / 9), 1.1, 1.3, ROPE, 'line' + i));
  return <G>{out}</G>;
}

function Hat({ dy, rot }: { dy: number; rot: number }) {
  return (
    <G transform={`translate(0 ${(dy - 0.3).toFixed(2)}) rotate(${rot.toFixed(1)} 20 9)`}>
      {/* crown with a pinch in the top */}
      {blob([[13.5, 18], [12.5, 27.5], [12, 28], [12, 28], [12, 28], [11.5, 28.5], [11.5, 28.5], [11.5, 28.5], [11, 29]], -5, HAT, LINE, HATH, HAT2, 'crown')}
      {R(22, -5.8, 4.5, 1.6, LINE, 'pk')}{R(22, -5, 4.5, 1.2, HAT, 'pk2')}{R(18, -4.9, 4, 1.4, HAT2, 'dent')}
      {R(11, 1.6, 18, 2.8, BAND, 'band')}{R(11, 1.6, 18, 0.7, '#D4574B', 'bandh')}
      {sprite(['.k.', 'kyk', '.k.'], 18.5, 1.4, 1, { k: GOLD2, y: GOLD }, 'concho')}
      {/* wide brim, curled up at the ends */}
      {R(3.3, 4.2, 33.4, 4.9, LINE, 'brimo')}{R(2, 2.4, 5, 4.4, LINE, 'curlLo')}{R(33, 2.4, 5, 4.4, LINE, 'curlRo')}
      {R(4, 4.9, 32, 3.4, HAT, 'brim')}{R(2.8, 3.1, 3.5, 3.2, HAT, 'curlL')}{R(33.7, 3.1, 3.5, 3.2, HAT, 'curlR')}
      {R(6, 4.9, 28, 0.9, HATH, 'brimh')}{R(7, 7.4, 26, 0.9, HAT2, 'brims')}
      {[8, 12, 16, 20, 24, 28, 31].map((x) => R(x, 6.4, 1.3, 0.55, STITCH, 'bst' + x, 0.8))}
    </G>
  );
}

export function Cowboy({ p, t, ground }: { p: CowboyPose; t: number; ground: number }) {
  const f = p.face;
  const shadow = Math.max(0.4, 1 + p.y / 14);
  return (
    <G>
      {R(80 + p.x * 3 - 34 * shadow, ground - 1, 68 * shadow, 6, '#2A1608', 'shadow', 0.28)}
      <G transform={`translate(${20 + p.x * 3} ${ground - 142 + p.y * 3}) scale(3) translate(20 48) rotate(${p.lean}) scale(${2 - p.squash} ${p.squash}) translate(-20 -48)`}>
        <WindKey angle={p.key} />
        <Leg x={13} angle={p.legL} side="L" />
        <Leg x={21} angle={p.legR} side="R" />
        {/* shirt */}
        {blob(TORSO, 25, SHIRT, LINE, SHIRTH, SHIRT2, 'torso')}
        {R(19.6, 27, 0.8, 8, SHIRT2, 'placket')}{[28.4, 31, 33.6].map((y) => R(19.3, y, 1.4, 1.1, STITCH, 'sbtn' + y))}
        {/* leather vest with fringe and seams */}
        {R(12, 26.5, 5.5, 9, VEST, 'vl')}{R(22.5, 26.5, 5.5, 9, VEST, 'vr')}{R(12, 26.5, 1.4, 8, VESTH, 'vlh')}{R(26.4, 28, 1.6, 7.5, VEST2, 'vrs')}
        {R(16.8, 28.5, 0.7, 7, LINE, 'vle')}{R(22.5, 28.5, 0.7, 7, LINE, 'vre')}
        {[12.2, 13.6, 15, 16.4, 22.8, 24.2, 25.6, 27].map((x, i) => R(x, 35.4, 0.8, 1.9 + (i % 2) * 0.7 + 0.4 * Math.sin(t * 6 + i) * Math.min(1, Math.abs(p.y) + p.mouth), VESTH, 'fr' + x))}
        {[28, 30.4, 32.8].map((y) => R(15.8, y, 0.5, 1.2, STITCH, 'vst' + y, 0.8))}
        {sprite(STAR, 23, 28, 0.82, { k: GOLD2, y: GOLD, o: WH }, 'badge')}
        {/* belt, buckle and a coiled rope on the hip */}
        {R(12.4, 35.6, 15.2, 2.4, '#3A2214', 'belt')}{R(17.4, 35, 5.2, 3.6, LINE, 'bk0')}{R(18, 35.6, 4, 2.4, GOLD, 'bk1')}{R(19.2, 36.3, 1.6, 1, GOLD2, 'bk2')}
        {p.lasso < 0.15 ? sprite(['.rrrr.', 'r....r', 'r.rr.r', 'r....r', '.rrrr.'], 8.6, 35.5, 0.85, { r: ROPE }, 'coil') : null}
        {/* head */}
        <G transform={`translate(0 ${p.headDy}) rotate(${p.headRot} 20 24)`}>
          {R(8.8, 13.4, 3.6, 5.6, LINE, 'earLo')}{R(9.5, 14, 2.4, 4.4, SKIN, 'earL')}{R(10.3, 15.2, 0.8, 2, SKIN2, 'earLi')}
          {R(27.6, 13.4, 3.6, 5.6, LINE, 'earRo')}{R(28.1, 14, 2.4, 4.4, SKIN, 'earR')}{R(28.9, 15.2, 0.8, 2, SKIN2, 'earRi')}
          {blob(HEAD, 8.5, SKIN, LINE, SKINH, SKIN2, 'head')}
          {/* hair: fringe under the hat, sideburns */}
          {R(11, 8.2, 18, 1.6, HAIR, 'fringe')}{R(12.4, 9.6, 2, 0.9, HAIR, 'lock1')}{R(11, 10.5, 1.6, 6, HAIR, 'sbL')}{R(27.4, 10.5, 1.6, 6, HAIR, 'sbR')}
          {/* rosy cheeks and freckles */}
          {R(11.8, 19.2, 3.4, 2.4, '#F0907A', 'chl', 0.35 + 0.6 * f.blush)}{R(24.8, 19.2, 3.4, 2.4, '#F0907A', 'chr', 0.35 + 0.6 * f.blush)}
          {[[13, 18.8], [14.4, 19.8], [12.4, 20.4], [26.4, 18.8], [25, 19.8], [27, 20.4]].map(([x, y]) => R(x, y, 0.55, 0.55, '#B5714A', 'fk' + x + y))}
          <G transform="translate(0 -0.5)">
            <Eye cx={16} side={1} p={p} skin={SKIN} iris="#8A5A24" />
            <Eye cx={24} side={-1} p={p} skin={SKIN} iris="#8A5A24" />
          </G>
          <G transform="translate(0 -0.2)"><Brows p={p} colour="#5A3416" /></G>
          {R(19.1, 18.4, 1.8, 1.8, SKIN2, 'nose')}{R(19.3, 18.6, 0.7, 0.7, SKINH, 'noseh')}
          <G transform="translate(0 -0.9)"><Mouth p={p} /></G>
          {/* a stitched seam on the chin: he is a toy */}
          {[18.2, 19.6, 21].map((x) => R(x, 25.6, 0.7, 0.5, '#B5714A', 'seam' + x))}
          <Hat dy={p.hatDy} rot={p.hatRot} />
        </G>
        {/* neckerchief tied over the collar */}
        {R(13.6, 23.8, 12.8, 3.4, LINE, 'sco')}{R(14.3, 24.4, 11.4, 2.2, SCARF, 'sc')}
        {sprite(['kssssssdk', '.kssssdk.', '..kssdk..', '...ksk...', '....k....'], 15.5, 26.4, 1, { k: LINE, s: SCARF, d: SCARF2 }, 'tie')}
        {R(17.4, 27.4, 0.8, 0.8, WH, 'dot1')}{R(20.8, 27, 0.8, 0.8, WH, 'dot2')}{R(19.4, 29, 0.8, 0.8, WH, 'dot3')}
        <ArmDrawing x={10.6} arm={p.left} shape={p.hand === 'point' ? 'open' : p.hand} side="L" />
        <ArmDrawing x={29.4} arm={p.right} shape={p.hand} side="R" />
        <Lasso t={t} k={p.lasso} />
        <G transform="translate(0 -3)"><Effects p={p} t={t} /></G>
      </G>
    </G>
  );
}
