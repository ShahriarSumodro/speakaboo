import React from 'react';
import { Rect } from 'react-native-svg';

/** One crisp block. Everything in the block world is made of these. */
export const R = (x: number, y: number, w: number, h: number, fill: string, key?: string | number, o?: number) => (
  <Rect {...({ shapeRendering: 'crispEdges' } as any)} key={key ?? `${x},${y},${w},${h},${fill}`} x={x} y={y} width={w} height={h} fill={fill} opacity={o} />
);

/** A picture drawn as text: each letter is a colour from `ink`, '.' is empty. Runs of one letter become one block. */
export function sprite(rows: string[], x: number, y: number, size: number, ink: Record<string, string>, key: string, opacity?: number) {
  const out: React.ReactNode[] = [];
  rows.forEach((row, j) => {
    for (let i = 0; i < row.length; i++) {
      const c = row[i];
      if (c === '.') continue;
      let n = 1;
      while (row[i + n] === c) n++;
      out.push(R(x + i * size, y + j * size, n * size, size, ink[c], `${key}-${j}-${i}`, opacity));
      i += n - 1;
    }
  });
  return out;
}

/**
 * A rounded block shape from rows of [left, right] edges, with a dark outline: how the creature gets a smooth pixel
 * silhouette instead of plain rectangles. `light` and `shade` give the top-left shine and bottom shadow.
 */
export function blob(rows: [number, number][], top: number, fill: string, line: string, light: string, shade: string, key: string, step = 1) {
  const out: React.ReactNode[] = [];
  const o = 0.8;
  rows.forEach(([l, r], i) => out.push(R(l - o, top + i * step - o, r - l + 2 * o, step + 2 * o, line, `${key}o${i}`)));
  rows.forEach(([l, r], i) => out.push(R(l, top + i * step, r - l, step + 0.05, i >= rows.length - 2 ? shade : fill, `${key}f${i}`)));
  rows.slice(1, 5).forEach(([l], i) => out.push(R(l + 0.8, top + (i + 1) * step, i < 2 ? 2.4 : 1.2, step, light, `${key}l${i}`)));
  rows.slice(3, -2).forEach(([, r], i) => out.push(R(r - 1.2, top + (i + 3) * step, 1.2, step + 0.05, shade, `${key}s${i}`)));
  return out;
}
