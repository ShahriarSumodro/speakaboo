import React from 'react';
import { R, sprite } from './pixels';

/** Zappo's world, 160 x 300: layered sky and mountains, a pond, a little house, trees, ground with ores. */
export const W = 160, H = 300, GROUND = 208;

const tree = (x: number, k: string, tall = 0) => [
  R(x + 8, 164 - tall, 8, 44 + tall, '#6B4423', k + 't'), R(x + 8, 164 - tall, 3, 44 + tall, '#7E522C', k + 'th'),
  R(x, 138 - tall, 24, 26, '#2F8F3A', k + 'l1'), R(x - 4, 146 - tall, 32, 12, '#2F8F3A', k + 'l0'), R(x + 4, 128 - tall, 16, 12, '#3AA546', k + 'l2'),
  R(x + 8, 122 - tall, 8, 6, '#4AB856', k + 'l3'), R(x + 2, 140 - tall, 8, 4, '#4AB856', k + 'l4'), R(x + 16, 152 - tall, 6, 6, '#247530', k + 'l5'),
  R(x + 6, 154 - tall, 4, 4, '#247530', k + 'l6'), R(x + 18, 142 - tall, 3, 3, '#E5483E', k + 'a1'), R(x + 3, 150 - tall, 3, 3, '#E5483E', k + 'a2'),
];

const cube = (x: number, y: number, s: number, top: string, front: string, k: string) => [R(x, y, s, s, front, k), R(x, y, s, 2, top, k + 't'), R(x + s - 2, y + 2, 2, s - 2, '#00000022', k + 's')];

function Still() {
  const out: React.ReactNode[] = [];
  out.push(R(-1200, 0, W + 2400, 80, '#6FBDEF', 'sky0'), R(-1200, 80, W + 2400, 50, '#86CBF3', 'sky1'), R(-1200, 130, W + 2400, 40, '#9FD7F6', 'sky2'), R(-1200, 170, W + 2400, 40, '#BCE4F8', 'sky3'));
  // far mountains with snow
  ([[-30, 118], [48, 100], [118, 124], [190, 106], [-110, 108]] as const).forEach(([x, y], m) => {
    for (let i = 0; i < 11; i++) out.push(R(x - i * 4, y + i * 8, 8 + i * 8, 8.5, i < 2 ? '#F2F8FF' : i < 3 ? '#C6D6EE' : m % 2 ? '#8FA9D2' : '#7F9AC6', `m${m}-${i}`));
  });
  // near hills, stepped
  ([[-1200, 178, 1230, 32], [-10, 172, 46, 38], [36, 182, 34, 28], [66, 170, 44, 40], [106, 180, 54, 32], [160, 174, 1200, 36]] as const).forEach(([x, y, w, h], i) => {
    out.push(R(x, y, w, h, i % 2 ? '#6DB35A' : '#5FA64E', 'h' + i), R(x, y, w, 3, '#83C96C', 'ht' + i));
  });
  // a little block house
  out.push(R(100, 168, 26, 22, '#E8C99A', 'house'), R(96, 162, 34, 7, '#B5493C', 'roof1'), R(101, 156, 24, 6, '#C8584A', 'roof2'), R(107, 151, 12, 5, '#D96A5A', 'roof3'),
    R(110, 177, 8, 13, '#7A4B28', 'door'), R(115, 183, 2, 2, '#FFD23F', 'knob'), R(102, 173, 6, 6, '#9FE0FF', 'win1'), R(104.5, 173, 1, 6, '#6B4423', 'win1b'), R(120, 173, 5, 6, '#9FE0FF', 'win2'), R(119, 148, 5, 10, '#8A5A34', 'chimney'));
  out.push(...tree(2, 'tr1'), ...tree(136, 'tr2', 6), ...tree(-38, 'tr3', 10), ...tree(178, 'tr4'));
  // ground: grass, dirt blocks, stone, ores
  out.push(R(-1200, GROUND, W + 2400, 8, '#5DB84A', 'g1'), R(-1200, GROUND + 8, W + 2400, 4, '#4DA03C', 'g2'), R(-1200, GROUND + 12, W + 2400, 46, '#8A5A34', 'dirt'), R(-1200, GROUND + 58, W + 2400, H - GROUND - 58, '#777B84', 'stone'));
  for (let i = 0; i < 46; i++) out.push(...cube(((i * 37) % 160), GROUND + 14 + ((i * 53) % 38), 8, '#A8774A', i % 2 ? '#7A4B28' : '#9A6A40', 'd' + i));
  for (let i = 0; i < 40; i++) out.push(...cube(((i * 29) % 160), GROUND + 60 + ((i * 41) % 30), 10, '#9094A0', i % 2 ? '#686C76' : '#80848E', 's' + i));
  [[18, 272, '#FFD23F'], [66, 288, '#7FE0FF'], [128, 276, '#E5483E'], [96, 266, '#8E7CF0']].forEach(([x, y, c], i) => out.push(R(x as number, y as number, 3, 3, c as string, 'o' + i), R((x as number) + 5, (y as number) + 3, 3, 3, c as string, 'oo' + i), R((x as number) + 1, (y as number) + 6, 2, 2, c as string, 'ooo' + i)));
  for (let i = 0; i < 40; i++) out.push(R((i * 13) % 160, GROUND - 2 + (i % 3), 1.5, 3, '#6BCB57', 'blade' + i), R((i * 8) % 160, GROUND + 4, 4, 4, '#6BCB57', 'gt' + i));
  // pond
  out.push(R(38, GROUND + 1, 30, 7, '#4FA8E0', 'pond'), R(42, GROUND + 3, 8, 1.5, '#A9DCFF', 'pond1'), R(55, GROUND + 5, 9, 1.5, '#A9DCFF', 'pond2'), R(36, GROUND, 3, 4, '#8A8E98', 'rock1'), R(67, GROUND - 1, 4, 5, '#9094A0', 'rock2'));
  // flowers, mushrooms, a signpost, a torch post and a treasure chest
  ([[22, '#E5483E'], [32, '#FFFFFF'], [114, '#B07BFF'], [152, '#FF8FB1'], [74, '#FFD23F']] as const).forEach(([x, c], i) => out.push(R(x + 2, GROUND - 6, 1.5, 6, '#2F8F3A', 'fs' + i), R(x, GROUND - 10, 6, 4, c, 'ff' + i), R(x + 2, GROUND - 9, 2, 2, '#FFE066', 'fc' + i)));
  out.push(...sprite(['..rrr..', '.rwrrr.', 'rrrrwrr', '..sss..', '..sss..'], 140, GROUND - 8, 1.6, { r: '#E5483E', w: '#FFFFFF', s: '#F1E3C6' }, 'mush'));
  out.push(R(122, GROUND - 24, 3, 24, '#6B4423', 'post'), R(110, GROUND - 30, 26, 12, '#B07B38', 'sign'), R(110, GROUND - 30, 26, 2, '#C98F46', 'signt'), R(114, GROUND - 26, 18, 1.6, '#4A2E14', 'w1'), R(114, GROUND - 22, 12, 1.6, '#4A2E14', 'w2'));
  out.push(R(10, GROUND - 22, 4, 22, '#6B4423', 'torch'), R(8, GROUND - 23, 8, 3, '#4A2E14', 'torchc'));
  out.push(R(134, GROUND + 0, 22, 14, '#9B6A2F', 'ch1'), R(134, GROUND + 0, 22, 4, '#B07B38', 'ch2'), R(134, GROUND + 4, 22, 1, '#4A2E14', 'ch4'), R(143, GROUND + 3, 4, 5, '#E8C547', 'ch3'));
  return <>{out}</>;
}

/** The part of the world that never moves is drawn once. */
export const BlockScene = React.memo(Still);

/** Everything that moves: sun rays, drifting clouds, birds, a butterfly, the torch flame, chimney smoke, water glints. */
export function BlockLife({ t }: { t: number }) {
  const out: React.ReactNode[] = [];
  out.push(R(118, 22, 22, 22, '#FFE066', 'sun'), R(122, 26, 8, 6, '#FFF3A8', 'sunh'));
  const ray = 4 + 1.5 * Math.sin(t * 2);
  out.push(R(127, 18 - ray, 4, ray, '#FFE066', 'r1'), R(127, 46, 4, ray, '#FFE066', 'r2'), R(114 - ray, 31, ray, 4, '#FFE066', 'r3'), R(142, 31, ray, 4, '#FFE066', 'r4'));
  ([[40, 1.8, 'c1'], [72, 3, 'c2'], [102, 1.1, 'c3']] as const).forEach(([y, speed, k], i) => {
    const x = (((t * speed + i * 83) % 260) + 260) % 260 - 50;
    out.push(R(x + 6, y, 18, 6, '#FFFFFF', k + 'a'), R(x, y + 6, 32, 8, '#FFFFFF', k + 'b'), R(x + 22, y + 2, 8, 5, '#FFFFFF', k + 'd'), R(x + 8, y + 14, 16, 4, '#E0F0FB', k + 'c'));
  });
  for (let i = 0; i < 3; i++) {
    const x = (t * 7 + i * 14) % 230 - 30, y = 58 + i * 5 + 3 * Math.sin(t * 1.3 + i), flap = Math.sin(t * 8 + i) > 0 ? -1.5 : 1;
    out.push(R(x - 3, y + flap, 3, 1.2, '#3C4A66', 'bl' + i), R(x, y, 2, 1.5, '#3C4A66', 'bb' + i), R(x + 2, y + flap, 3, 1.2, '#3C4A66', 'br' + i));
  }
  const bx = 36 + 22 * Math.sin(t * 0.7), by = 150 + 14 * Math.sin(t * 1.9), wing = 2 + 2 * Math.abs(Math.sin(t * 14));
  out.push(R(bx - wing, by, wing, 4, '#FF9A2E', 'bfl'), R(bx + 1.2, by, wing, 4, '#FF9A2E', 'bfr'), R(bx, by, 1.2, 5, '#3A2A20', 'bfb'));
  const f = Math.sin(t * 17) + Math.sin(t * 29);
  out.push(R(8, GROUND - 31 - f * 0.6, 8, 9 + f * 0.6, '#FF9A2E', 'f1'), R(10, GROUND - 35 - f, 4, 7, '#FFE066', 'f2'), R(2, GROUND - 38, 20, 22, '#FFB347', 'glow', 0.12 + 0.04 * f));
  for (let i = 0; i < 3; i++) {
    const q = (t * 0.35 + i / 3) % 1;
    out.push(R(119 + 8 * q, 146 - 28 * q, 4 + 4 * q, 4 + 4 * q, '#EEF3F8', 'smoke' + i, 0.8 * (1 - q)));
  }
  out.push(R(45 + 4 * Math.sin(t * 1.7), GROUND + 4, 6, 1, '#FFFFFF', 'glint', 0.5 + 0.4 * Math.sin(t * 3)));
  return <>{out}</>;
}
