import React from 'react';
import { G } from 'react-native-svg';
import { browOutline, mouthOutline } from './face';
import type { PixelPose } from './pixelPose';
import { R } from './pixels';

/** The block-world face shared by Zappo and Sheriff Dusty: eyes with lids, brows that bend, a mouth that makes the words. */
const Y = '#8E7CF0', LINE = '#2B2150', DK = '#241C38', WH = '#FFFFFF', TONGUE = '#F0707C', WATER = '#7FD0FF';

export function Eye({ cx, side, p, skin = Y, iris = '#5B3FB8' }: { cx: number; side: 1 | -1; p: PixelPose; skin?: string; iris?: string }) {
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
      {R(px, py, pw, ph, DK, k + 'p')}{R(px + 0.2, py + ph - 1.2, pw - 0.4, 1, iris, k + 'iris')}
      {R(px + 0.3, py + 0.3, 1.2, 1.2, WH, k + 'g1')}{R(px + pw - 1, py + ph - 1.1, 0.7, 0.7, WH, k + 'g2')}
      {Math.abs(slant) > 0.2 ? [0, 1, 2, 3, 4].map((i) => {
        const toMiddle = side === 1 ? i / 4 : 1 - i / 4; // left eye: its right edge is the inner one
        const cover = slant < 0 ? -slant * 2.6 * toMiddle : slant * 2 * (1 - toMiddle);
        return R(cx - 2.6 + i * 1.1, top - 0.7, 1.15, 0.6 + cover, skin, k + 'lid' + i);
      }) : null}
      {f.lidTop > 0.2 ? R(cx - 2.7, top - 0.7, 5.6, h * 0.22 * f.lidTop + 0.7, skin, k + 'droop') : null}
      {p.feel === 'sad' && p.level > 0.4 ? R(cx - 2.2, top + h - 1.3, 4.6, 1.2, WATER, k + 'wet', 0.85) : null}
    </G>
  );
}

export function Brows({ p, colour = LINE }: { p: PixelPose; colour?: string }) {
  const f = p.face;
  const [top, bottom] = browOutline({ lift: f.browLift, inner: f.browInner, outer: f.browOuter, pinch: f.browPinch }, 5);
  return (
    <G>
      {([1, -1] as const).map((side) => top.map(([x, y], i) => {
        const inner = side === 1 ? 17.6 : 22.4; // side 1 = the brow on the left of the screen
        const X = inner - side * x * 2.4;
        return R(X - 0.6, 12.2 - y * 2.2, 1.3, Math.max(0.7, (y - bottom[i][1]) * 3), colour, `brow${side}-${i}`);
      }))}
    </G>
  );
}

/** The mouth, rasterised into columns of blocks from the same outline both characters share. */
export function Mouth({ p }: { p: PixelPose }) {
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
