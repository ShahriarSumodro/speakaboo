import React from 'react';
import { G } from 'react-native-svg';
import { Brows, Eye, Mouth } from './pixelFace';
import type { PixelPose } from './pixelPose';
import { blob, R, sprite } from './pixels';

/** Zappo, an ORIGINAL small electric creature, drawn in a 40 x 47 grid. */
const Y = '#8E7CF0', Y2 = '#6F5FD0', HI = '#AE9FFF', LINE = '#2B2150', BELLY = '#DAD3FF', BELLY2 = '#C3B8F7', DK = '#241C38';
const RED = '#E5483E', WH = '#FFFFFF', BOLT = '#FFD23F', BOLT2 = '#F2A81D', PINK = '#FF8FB1', WATER = '#7FD0FF';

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

/** The little signs that float around him for each feeling. */
export function Effects({ p, t }: { p: PixelPose; t: number }) {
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
