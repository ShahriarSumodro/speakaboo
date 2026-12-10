import React from 'react';
import { G } from 'react-native-svg';
import { browOutline, mouthOutline } from './face';
import type { PixelPose } from './pixelPose';
import { blob, R, sprite } from './pixels';

/** Zappo, an ORIGINAL small electric creature, drawn in a 40 x 47 grid. */
const Y = '#8E7CF0', Y2 = '#6F5FD0', HI = '#AE9FFF', LINE = '#2B2150', BELLY = '#DAD3FF', BELLY2 = '#C3B8F7', DK = '#241C38';
const RED = '#E5483E', TONGUE = '#F0707C', WH = '#FFFFFF', BOLT = '#FFD23F', BOLT2 = '#F2A81D', PINK = '#FF8FB1', WATER = '#7FD0FF';

const HEAD: [number, number][] = [[14, 26], [12, 28], [10.5, 29.5], [9.5, 30.5], [9, 31], [8.5, 31.5], [8.5, 31.5], [8.5, 31.5], [8.5, 31.5], [8.5, 31.5], [8, 32], [8, 32], [8.5, 31.5], [9, 31], [10, 30], [11.5, 28.5], [14, 26]];
const BODY: [number, number][] = [[14, 26], [13, 27], [12.5, 27.5], [12, 28], [11.5, 28.5], [11.5, 28.5], [11.5, 28.5], [11.5, 28.5], [12, 28], [12.5, 27.5], [13, 27], [14.5, 25.5]];

const SPARK = ['.y.', 'ywy', '.y.'];
const STAR = ['..y..', '..y..', 'yywyy', '.yyy.', '.y.y.'];
const HEART = ['pp.pp', 'pwppp', 'ppppp', '.ppp.', '..p..'];
const VEIN = ['r...r', 'rr.rr', '.....', 'rr.rr', 'r...r'];
const BANG = ['kyyk', 'kyyk', 'kyyk', '.kk.', '....', 'kyyk', '.kk.'];
const DROP = ['.b.', '.b.', 'bwb', 'bbb', '.b.'];
const INK = { y: BOLT, w: WH, p: PINK, r: RED, k: DK, b: WATER };

function Tail({ angle }: { angle: number }) {
  return (
    <G transform={`rotate(${angle} 28 36)`}>
      {R(27, 34, 5, 4, LINE, 't0o')}{R(28, 35, 4, 2, Y2, 't0')}
      <G transform={`rotate(${angle * 0.5} 32 35)`}>
        {sprite(['......kkkk.', '.....kyyyk.', '....kyyyk..', '...kyyykkkk', '..kyyyyyyk.', '..kkkkyyk..', '....kyyk...', '...kyyk....', '..kyyk.....', '.kyyk......', 'kyyk.......', 'kkk........'], 29.5, 23.5, 1, { k: LINE, y: BOLT }, 'bolt')}
        {R(35, 28, 2, 1, WH, 't-shine')}
      </G>
    </G>
  );
}

function Ear({ x, angle, k }: { x: number; angle: number; k: string }) {
  return (
    <G transform={`rotate(${angle} ${x + 2.5} 11)`}>
      {blob([[x + 1.5, x + 3.5], [x + 1, x + 4], [x + 0.5, x + 4.5], [x, x + 5], [x, x + 5], [x, x + 5], [x, x + 5], [x, x + 5], [x + 0.5, x + 4.5], [x + 0.5, x + 4.5], [x + 0.5, x + 4.5], [x + 1, x + 4], [x + 1, x + 4]], -3, Y, LINE, HI, Y2, k)}
      {R(x + 1.5, -3, 2, 1, BOLT, k + 't0')}{R(x + 1, -2, 3, 1, BOLT, k + 't1')}{R(x + 0.5, -1, 4, 1, BOLT, k + 't2')}{R(x, 0, 5, 2, BOLT, k + 't3')}{R(x, 2, 2, 1, BOLT2, k + 't4')}
      {R(x + 1.7, 3.5, 1.6, 6, PINK, k + 'in', 0.75)}
    </G>
  );
}

function Eye({ cx, side, p }: { cx: number; side: 1 | -1; p: PixelPose }) {
  const f = p.face;
  const open = Math.max(0, Math.min(1.3, p.eye * (1 - 0.45 * Math.max(0, f.lidTop) + 0.3 * Math.max(0, -f.lidTop))));
  const k = `eye${side}`;
  const cy = 17.2;
  if (p.feel === 'happy' && f.lidLow > 0.4 && p.eye > 0.5) { // smiling eyes ^ ^
    return <G>{R(cx - 2.5, cy + 0.2, 1.2, 1.4, DK, k + 'a')}{R(cx - 1.5, cy - 0.8, 1.2, 1.4, DK, k + 'b')}{R(cx - 0.5, cy - 1.4, 1.4, 1.4, DK, k + 'c')}{R(cx + 0.7, cy - 0.8, 1.2, 1.4, DK, k + 'd')}{R(cx + 1.7, cy + 0.2, 1.2, 1.4, DK, k + 'e')}</G>;
  }
  if (open < 0.22) return <G>{R(cx - 2.5, cy + 0.4, 5.4, 1.1, DK, k + 'shut')}</G>;
  const h = 6.4 * open, top = cy - h / 2 + 0.2;
  const small = 1 + 0.45 * f.pupil;
  const pw = 3 * small, ph = Math.min(h - 0.6, 3.8 * small);
  const px = cx - pw / 2 + 0.7 * p.lookX, py = Math.max(top + 0.3, Math.min(top + h - ph - 0.3, cy - ph / 2 + 0.2 + 0.9 * p.look));
  const slant = f.browInner; // the lid slopes: down to the middle when cross, up when worried
  return (
    <G>
      {R(cx - 2, top - 0.7, 4.2, h + 1.4, LINE, k + 'o1')}{R(cx - 2.8, top + 0.2, 5.8, h - 0.4, LINE, k + 'o2')}
      {R(cx - 2, top, 4.2, h, WH, k + 'w1')}{R(cx - 2.4, top + 0.8, 5, Math.max(0.4, h - 1.6), WH, k + 'w2')}
      {R(px, py, pw, ph, DK, k + 'p')}{R(px + 0.2, py + ph - 1.2, pw - 0.4, 1, '#5B3FB8', k + 'iris')}
      {R(px + 0.3, py + 0.3, 1.2, 1.2, WH, k + 'g1')}{R(px + pw - 1, py + ph - 1.1, 0.7, 0.7, WH, k + 'g2')}
      {Math.abs(slant) > 0.2 ? [0, 1, 2, 3, 4].map((i) => {
        const toMiddle = side === 1 ? i / 4 : 1 - i / 4; // left eye: its right edge is the inner one
        const cover = slant < 0 ? -slant * 2.6 * toMiddle : slant * 2 * (1 - toMiddle);
        return R(cx - 2.6 + i * 1.1, top - 0.7, 1.15, 0.6 + cover, Y, k + 'lid' + i);
      }) : null}
      {f.lidTop > 0.2 ? R(cx - 2.7, top - 0.7, 5.6, h * 0.22 * f.lidTop + 0.7, Y, k + 'droop') : null}
      {p.feel === 'sad' && p.level > 0.4 ? R(cx - 2.2, top + h - 1.3, 4.6, 1.2, WATER, k + 'wet', 0.85) : null}
    </G>
  );
}

function Brows({ p }: { p: PixelPose }) {
  const f = p.face;
  const [top, bottom] = browOutline({ lift: f.browLift, inner: f.browInner, outer: f.browOuter, pinch: f.browPinch }, 5);
  return (
    <G>
      {([1, -1] as const).map((side) => top.map(([x, y], i) => {
        const inner = side === 1 ? 17.6 : 22.4; // side 1 = the brow on the left of the screen
        const X = inner - side * x * 2.4;
        return R(X - 0.6, 12.2 - y * 2.2, 1.3, Math.max(0.7, (y - bottom[i][1]) * 3), LINE, `brow${side}-${i}`);
      }))}
    </G>
  );
}

/** The mouth, rasterised into columns of blocks from the same outline Theo uses. */
function Mouth({ p }: { p: PixelPose }) {
  const o = mouthOutline({ open: p.mouth, corner: p.corner, wide: p.wide, round: p.round, press: p.press, bite: p.bite }, 10);
  const U = 3.7, cx = 20, cy = 23.4;
  const out: React.ReactNode[] = [];
  const step = (o.width * 2 * U) / 11;
  o.innerTop.forEach(([x, t], i) => {
    const X = cx + x * U - step / 2, topY = cy - t * U, botY = cy - o.innerBottom[i][1] * U;
    const h = botY - topY;
    if (h > 0.7) {
      out.push(R(X, topY, step + 0.12, h, '#4A1230', 'mc' + i));
      if (h > 1.6 && i > 1 && i < 9) out.push(R(X, topY, step + 0.12, Math.min(0.9, h * 0.3), WH, 'mt' + i));
      if (h > 2 && i > 2 && i < 8) out.push(R(X, botY - h * 0.34, step + 0.12, h * 0.34, TONGUE, 'mg' + i));
    }
    out.push(R(X, topY - 0.55, step + 0.12, 0.85, DK, 'ml' + i));
    if (h > 0.7) out.push(R(X, botY - 0.25, step + 0.12, 0.85, DK, 'mb' + i));
  });
  if (p.bite > 0.5) out.push(R(cx - 1.6, cy - 0.4, 1.4, 1.2, WH, 'bt1'), R(cx + 0.2, cy - 0.4, 1.4, 1.2, WH, 'bt2'));
  if (p.corner > 0.6 && p.mouth > 0.1) out.push(R(cx + 1.2, cy - 0.5, 1, 1.3, WH, 'fang'));
  return <G>{out}</G>;
}

/** The little signs that float around him for each feeling. */
function Effects({ p, t }: { p: PixelPose; t: number }) {
  const k = p.level;
  const out: React.ReactNode[] = [];
  if (p.feel === 'happy') {
    for (let i = 0; i < 4; i++) {
      const q = (t * 0.55 + i / 4) % 1;
      const x = [0, 34, 4, 33][i] + Math.sin(q * 6 + i) * 2, y = 24 - q * 28;
      out.push(...sprite(i % 2 ? HEART : STAR, x, y, 1, INK, 'joy' + i, k * Math.sin(Math.PI * q)));
    }
  }
  if (p.feel === 'sad') {
    out.push(...sprite(['....cccc....', '..ccccccccc.', '.ccccccccccc', 'cccccccccccc', '.dddddddddd.'], 8, -17, 2, { c: '#9AA8BC', d: '#7C8AA0' }, 'rain', k));
    for (let i = 0; i < 6; i++) {
      const q = (t * 1.1 + i * 0.17) % 1;
      out.push(R(10 + i * 4, -6 + q * 9, 0.7, 2, WATER, 'rd' + i, k * (1 - q)));
    }
    for (const [i, x] of [11.5, 27].entries()) {
      const q = (t * 0.75 + i * 0.5) % 1;
      out.push(...sprite(DROP, x, 20 + q * 11, 0.8, INK, 'tear' + i, k * (1 - q * q)));
    }
  }
  if (p.feel === 'angry') {
    const pulse = 1 + 0.15 * Math.sin(t * 10);
    out.push(...sprite(VEIN, 31, 3, pulse, INK, 'vein', k));
    for (let i = 0; i < 3; i++) {
      const q = (t * 1.4 + i / 3) % 1;
      for (const s of [-1, 1]) out.push(R(20 + s * (13 + q * 7) - 1.5, 8 - q * 8, 2 + q * 3, 2 + q * 3, '#F2F2F7', `steam${s}${i}`, k * (1 - q)));
    }
  }
  if (p.feel === 'surprised') {
    const pop = Math.abs(Math.sin(t * 4.8));
    out.push(...sprite(BANG, 34, 0 - pop * 2, 1.4, INK, 'bang', k));
    for (const [i, [x, y]] of [[3, 8], [1, 15], [5, 2]].entries()) out.push(R(x, y, 4, 1.2, WH, 'line' + i, k * pop));
  }
  if (p.feel === 'afraid') {
    for (let i = 0; i < 3; i++) {
      const q = (t * 1.2 + i / 3) % 1;
      out.push(...sprite(DROP, i === 1 ? 6 - q * 4 : 31 + q * 4 + i, 7 + q * 8, 0.8, INK, 'sweat' + i, k * (1 - q)));
    }
    for (let i = 0; i < 4; i++) out.push(R(i < 2 ? 3 + Math.sin(t * 40 + i) : 36 + Math.sin(t * 40 + i), 22 + (i % 2) * 9, 0.9, 5, WH, 'shake' + i, k * 0.8));
  }
  return <G>{out}</G>;
}

export function Zappo({ p, t, ground }: { p: PixelPose; t: number; ground: number }) {
  const flick = 0.6 + 0.4 * Math.sin(t * 40);
  const f = p.face;
  const cheek = p.feel === 'angry' ? RED : p.feel === 'happy' ? PINK : BOLT;
  const shadow = Math.max(0.35, 1 + p.y / 14);
  return (
    <G>
      {R(80 + p.x * 3 - 33 * shadow, ground - 2, 66 * shadow, 5, '#1E3A16', 'shadow', 0.3)}
      <G transform={`translate(${20 + p.x * 3} ${ground - 132 + p.y * 3}) scale(3) translate(20 44) rotate(${p.lean}) scale(${2 - p.squash} ${p.squash}) translate(-20 -44)`}>
        <Tail angle={p.tail} />
        {/* legs and feet with toes */}
        {([[13, p.footL, 'L'], [22, p.footR, 'R']] as const).map(([x, lift, k]) => (
          <G key={k} transform={`translate(0 ${-lift})`}>
            {R(x - 0.8, 36, 6.6, 6, LINE, k + 'lo')}{R(x, 36, 5, 5, Y2, k + 'l')}
            {R(x - 1.8, 40.2, 8.6, 4.4, LINE, k + 'fo')}{R(x - 1, 41, 7, 2.8, Y, k + 'f')}{R(x - 1, 41, 3, 0.9, HI, k + 'fh')}
            {R(x + 1, 42.4, 0.7, 1.4, LINE, k + 't1')}{R(x + 3.4, 42.4, 0.7, 1.4, LINE, k + 't2')}
          </G>
        ))}
        {/* body, belly with a bolt, side stripes */}
        {blob(BODY, 26.5, Y, LINE, HI, Y2, 'body')}
        {R(16, 29, 8, 1, BELLY, 'b0')}{R(15, 30, 10, 5.5, BELLY, 'b1')}{R(16, 35.5, 8, 1.2, BELLY2, 'b2')}
        {sprite(['..yy', '.yy.', 'yyyy', '.yy.', 'yy..'], 18, 30.2, 1, INK, 'emblem')}
        {R(12, 31, 2.4, 1.2, BOLT, 'st1')}{R(12, 33.4, 1.8, 1.2, BOLT, 'st2')}{R(25.6, 31, 2.4, 1.2, BOLT, 'st3')}{R(26.2, 33.4, 1.8, 1.2, BOLT, 'st4')}
        {/* head */}
        <G transform={`translate(0 ${p.headDy}) rotate(${p.headRot} 20 25)`}>
          <Ear x={8.5} angle={p.earL - 6} k="el" />
          <Ear x={26.5} angle={p.earR + 6} k="er" />
          {blob(HEAD, 9, Y, LINE, HI, Y2, 'head')}
          {/* tuft */}
          {sprite(['...yy', '..yy.', '.yyyy', '...y.', '..y..'], 17, 6, 1.1, INK, 'tuft')}
          {/* cheeks that colour with the feeling */}
          {R(9.5, 20.5, 4, 3, cheek, 'chl')}{R(26.5, 20.5, 4, 3, cheek, 'chr')}{R(10, 20.9, 1.4, 0.9, WH, 'chls', 0.7)}{R(27, 20.9, 1.4, 0.9, WH, 'chrs', 0.7)}
          {f.blush > 0.1 ? <G>{[10, 11.4, 12.8, 26.6, 28, 29.4].map((x) => R(x, 24, 0.6, 1.6, RED, 'bl' + x, f.blush))}</G> : null}
          <Eye cx={15} side={1} p={p} />
          <Eye cx={25} side={-1} p={p} />
          <Brows p={p} />
          {R(19.3, 20.4, 1.5, 1.1, DK, 'nose')}{R(19.5, 20.5, 0.5, 0.4, WH, 'noseh')}
          <Mouth p={p} />
        </G>
        {/* arms with paws, in front of the body */}
        {([[10.5, p.armL, 'al'], [29.5, p.armR, 'ar']] as const).map(([x, angle, k]) => (
          <G key={k} transform={`rotate(${angle} ${x} 29)`}>
            {R(x - 2.8, 27.4, 5.6, 9.4, LINE, k + 'o')}{R(x - 2, 28, 4, 7, Y, k + 'a')}{R(x - 2, 28, 1.2, 5, HI, k + 'h')}
            {R(x - 2.2, 33.4, 4.4, 2.8, Y2, k + 'p')}{R(x - 1, 35, 0.6, 1.2, LINE, k + 't1')}{R(x + 0.6, 35, 0.6, 1.2, LINE, k + 't2')}
          </G>
        ))}
        {p.sparks > 0.05 ? (
          <G opacity={p.sparks * flick}>
            {sprite(SPARK, 3, 15, 1.2, INK, 'sp1')}{sprite(SPARK, 34, 17, 1.2, INK, 'sp2')}{sprite(SPARK, 4, 31, 1, INK, 'sp3')}{sprite(SPARK, 33, 8 + 3 * Math.sin(t * 7), 1, INK, 'sp4')}
          </G>
        ) : null}
        <Effects p={p} t={t} />
      </G>
    </G>
  );
}
