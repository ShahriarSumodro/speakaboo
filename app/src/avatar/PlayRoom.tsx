import React from 'react';
import { R, sprite } from './pixels';
import { GROUND, H, W } from './BlockWorld';

/** Sheriff Dusty's world: a child's playroom, built of blocks, with a western playset. Same 160 x 300 frame as Zappo's. */
const LINE = '#4A2E1E';
const box = (x: number, y: number, w: number, h: number, fill: string, k: string) => [R(x - 0.8, y - 0.8, w + 1.6, h + 1.6, LINE, k + 'o'), R(x, y, w, h, fill, k), R(x, y, w, 1.4, '#FFFFFF55', k + 't'), R(x + w - 1.6, y, 1.6, h, '#00000030', k + 's')];

const LETTERS: Record<string, string[]> = { A: ['.w.', 'w.w', 'www', 'w.w'], B: ['ww.', 'www', 'w.w', 'ww.'], C: ['.ww', 'w..', 'w..', '.ww'] };
const toyBlock = (x: number, y: number, colour: string, letter: string, k: string) => [...box(x, y, 14, 14, colour, k), R(x + 2.5, y + 2.5, 9, 9, '#00000022', k + 'i'), ...sprite(LETTERS[letter], x + 4, y + 3.2, 2, { w: '#FFF6DC' }, k + 'l')];

const FLOOR = GROUND - 14; // where the wall meets the floorboards

function Still() {
  const out: React.ReactNode[] = [];
  // wallpaper: warm stripes and little stars
  out.push(R(-1200, 0, W + 2400, FLOOR, '#F4D9A6', 'wall'));
  for (let x = -480; x < 640; x += 16) out.push(R(x, 0, 6, FLOOR - 40, '#EFCD92', 'st' + x));
  for (let i = 0; i < 90; i++) {
    const x = -300 + ((i * 47) % 760), y = 8 + ((i * 29) % 140);
    out.push(...sprite(['.s.', 'sss', '.s.'], x, y, 1.3, { s: i % 3 ? '#E0A85E' : '#C8784E' }, 'w' + i));
  }
  // wainscot and skirting
  out.push(R(-1200, FLOOR - 42, W + 2400, 42, '#B9774A', 'wain'), R(-1200, FLOOR - 44, W + 2400, 4, '#D89A66', 'rail'), R(-1200, FLOOR - 5, W + 2400, 5, '#7C4A2C', 'skirt'));
  for (let x = -480; x < 640; x += 26) out.push(R(x, FLOOR - 38, 1.4, 32, '#9A5E38', 'pl' + x), R(x + 4, FLOOR - 34, 16, 24, '#C28254', 'pp' + x));
  // window frame (the sky inside it moves)
  out.push(...box(96, 52, 58, 62, '#FFF1D6', 'win'), R(101, 57, 48, 52, '#8FD0F5', 'glass'));
  // a child's drawing of a horse, taped up
  out.push(...box(8, 56, 36, 28, '#FFFDF2', 'draw'), R(10, 76, 32, 4, '#7FBF5A', 'grass'), R(34, 59, 6, 6, '#FFD23F', 'dsun'),
    ...sprite(['........kk', '.......kkk', 'k.kkkkkk..', '.kkkkkkk..', '..k.k..k..', '..k.k..k..'], 15, 64, 2, { k: '#8A4A2A' }, 'horse'), R(22, 53, 8, 5, '#E9D58C', 'tape'));
  // shelf with a plush octopus, books and a drum
  out.push(...box(-6, 116, 64, 5, '#9A5E38', 'shelf'), R(4, 121, 4, 9, '#7C4A2C', 'br1'), R(44, 121, 4, 9, '#7C4A2C', 'br2'));
  out.push(...sprite(['...pppp...', '..pppppp..', '..pwkpwk..', '..pppppp..', '...pmmp...', '.pppppppp.', 'p.p.pp.p.p', 'p..p..p..p'], 2, 100, 2, { p: '#E8749A', w: '#FFFFFF', k: '#33201A', m: '#9A3A5E' }, 'octo'));
  ([[28, 22, '#4E7FC4'], [33, 19, '#2F9C6A'], [38, 24, '#B5392F']] as const).forEach(([x, h, c], i) => out.push(...box(x, 116 - h, 4, h, c, 'bk' + i), R(x, 116 - h + 3, 4, 1, '#F4C542', 'bkg' + i)));
  out.push(...box(46, 104, 11, 12, '#D8483E', 'drum'), R(45.2, 103, 12.6, 2.4, '#FFF1D6', 'drumtop'), R(47, 106, 1.4, 9, '#F4C542', 'dr1'), R(51, 106, 1.4, 9, '#F4C542', 'dr2'), R(55, 106, 1.4, 9, '#F4C542', 'dr3'));
  // toy saloon front made of blocks
  out.push(...box(112, 142, 46, 58, '#C98A56', 'saloon'), ...box(116, 132, 38, 11, '#A8643C', 'sign'), ...sprite(['...y...', '..yyy..', 'yyyyyyy', '.yyyyy.', '..yyy..', '.yy.yy.', '.y...y.'], 129.8, 133, 1.5, { y: '#F4C542' }, 'saloonstar'), R(119, 136, 7, 1.6, '#FFF1D6', 'signl'), R(144, 136, 7, 1.6, '#FFF1D6', 'signr'),
    R(117, 150, 10, 12, '#6FB6E8', 'sw1'), R(143, 150, 10, 12, '#6FB6E8', 'sw2'), R(121.5, 150, 1, 12, LINE, 'sw1b'), R(147.5, 150, 1, 12, LINE, 'sw2b'), R(129, 170, 6, 22, '#7C4A2C', 'sd1'), R(136, 170, 6, 22, '#7C4A2C', 'sd2'), ...box(110, 164, 50, 4, '#9A5E38', 'porch'));
  // alphabet blocks stacked on the floor
  out.push(...toyBlock(2, GROUND - 14, '#D8483E', 'A', 'a'), ...toyBlock(17, GROUND - 14, '#4E7FC4', 'B', 'b'), ...toyBlock(9, GROUND - 29, '#2F9C6A', 'C', 'c'));
  // cardboard cactus on a stand
  out.push(...box(32, GROUND - 38, 8, 36, '#4FA85E', 'cac'), ...box(25, GROUND - 28, 6, 5, '#4FA85E', 'arm1'), ...box(25, GROUND - 36, 5, 9, '#4FA85E', 'arm1b'), ...box(41, GROUND - 22, 6, 5, '#4FA85E', 'arm2'), ...box(42, GROUND - 31, 5, 10, '#4FA85E', 'arm2b'), ...box(28, GROUND - 3, 16, 4, '#9A5E38', 'stand'));
  [[34, GROUND - 32], [37, GROUND - 20], [33, GROUND - 12], [27, GROUND - 32], [44, GROUND - 27]].forEach(([x, y], i) => out.push(R(x, y, 1, 2.4, '#FFF6DC', 'spine' + i)));
  out.push(...sprite(['.p.', 'pyp', '.p.'], 34, GROUND - 42, 1.5, { p: '#FF8FB1', y: '#FFD23F' }, 'bloom'));
  // floor boards and a round desert-coloured play rug
  out.push(R(-1200, FLOOR, W + 2400, H - FLOOR, '#A9693E', 'floor'));
  for (let y = FLOOR + 12; y < H; y += 14) out.push(R(-1200, y, W + 2400, 1.2, '#86502E', 'fb' + y));
  for (let i = 0; i < 60; i++) out.push(R(-420 + ((i * 71) % 900), FLOOR + 2 + (i % 6) * 14, 1.2, 10, '#86502E', 'fj' + i));
  ([[GROUND + -10, 34, 126], [GROUND + -6, 18, 142], [GROUND + -2, 10, 150], [GROUND + 24, 10, 150], [GROUND + 28, 18, 142], [GROUND + 32, 34, 126]] as const).forEach(([y, a, b], i) => out.push(R(a, y, b - a, 5, '#B5392F', 'rg' + i)));
  out.push(R(10, GROUND + 2, 140, 22, '#B5392F', 'rgm'), R(18, GROUND + -2, 124, 30, '#E9C27A', 'rug'), R(26, GROUND + 2, 108, 22, '#F2D493', 'rug2'));
  for (let i = 0; i < 16; i++) out.push(...sprite(['.t.', 'ttt'], 22 + i * 7.4, GROUND + -1 + (i % 2) * 24, 1.4, { t: '#2F9C6A' }, 'zz' + i));
  [[40, 24], [66, 33], [104, 22], [120, 34], [88, 28]].forEach(([x, y], i) => out.push(R(x, GROUND + y - 16, 4, 2, '#D9AE66', 'peb' + i)));
  // a ball and a toy dice
  out.push(...sprite(['..kkkk..', '.krrwwk.', 'krrrwwwk', 'kbbrrwwk', 'kbbbrrrk', 'kwbbbrrk', '.kwbbrk.', '..kkkk..'], 138, GROUND + 36, 2.2, { k: LINE, r: '#D8483E', w: '#FFF6DC', b: '#4E7FC4' }, 'ball'));
  out.push(...box(8, GROUND + 52, 14, 14, '#FFF6DC', 'die'), R(11, GROUND + 55, 2.4, 2.4, LINE, 'p1'), R(14.2, GROUND + 58, 2.4, 2.4, LINE, 'p2'), R(17.4, GROUND + 61, 2.4, 2.4, LINE, 'p3'));
  return <>{out}</>;
}

export const PlayScene = React.memo(Still);

/** Everything that moves: the sky outside, curtains, bunting, a hanging mobile, a wooden train and a wind-up mouse. */
export function PlayLife({ t }: { t: number }) {
  const out: React.ReactNode[] = [];
  // outside the window
  out.push(R(137, 61, 8, 8, '#FFE066', 'sun'));
  for (let i = 0; i < 2; i++) {
    const x = 101 + ((t * (2 + i) + i * 21) % 36);
    out.push(R(x + 3, 68 + i * 14, 7, 3, '#FFFFFF', 'cla' + i), R(x, 71 + i * 14, 12, 4, '#FFFFFF', 'clb' + i));
  }
  out.push(R(101, 96, 48, 13, '#7FBF5A', 'hill'), R(108, 91, 14, 6, '#7FBF5A', 'hill2'), R(124, 57, 2, 52, '#FFF1D6', 'm1'), R(101, 82, 48, 2, '#FFF1D6', 'm2'));
  const breeze = Math.sin(t * 1.1) * 1.6;
  for (const [x, s] of [[91, 1], [150, -1]] as const) {
    for (let i = 0; i < 8; i++) out.push(R(x + breeze * s * (i / 7), 50 + i * 9, 9 - (i === 5 ? 3 : 0), 9.4, i % 2 ? '#B5392F' : '#C8473C', `cur${x}-${i}`));
  }
  out.push(R(88, 47, 74, 3.4, '#7C4A2C', 'rod'));
  // bunting
  const flags = ['#D8483E', '#F4C542', '#2F9C6A', '#4E7FC4', '#E8749A'];
  for (let i = -6; i < 18; i++) {
    const x = i * 13 + 2, sag = 5 * Math.sin((((i % 6) + 6) % 6) / 6 * Math.PI), y = 22 + sag + Math.sin(t * 2 + i) * 0.7;
    out.push(R(x - 2, y - 1, 15, 1.2, LINE, 'str' + i), ...sprite(['fffff', '.fff.', '..f..'], x, y, 1.8, { f: flags[(i + 10) % 5] }, 'flag' + i));
  }
  // a mobile of a moon and stars turning
  const turn = Math.cos(t * 0.8) * 11;
  out.push(R(72, 28, 1, 12, LINE, 'mob0'), R(72 - Math.abs(turn), 40, Math.abs(turn) * 2 + 1, 1, LINE, 'mob1'), R(72 - turn, 40, 1, 7, LINE, 'mob2'), R(72 + turn, 40, 1, 11, LINE, 'mob3'));
  out.push(...sprite(['.mm', 'mm.', 'mm.', '.mm'], 69.5 - turn, 47, 2, { m: '#FFE066' }, 'moon'), ...sprite(['..y..', 'yyyyy', '.yyy.', '.y.y.'], 67.5 + turn, 51, 2, { y: '#F4A93D' }, 'star'));
  // wooden train along the skirting
  const tx = ((t * 9) % 320) - 100, y = FLOOR - 6;
  const wheel = (x: number, k: string) => [R(x, y + 5, 5, 5, LINE, k), R(x + 1.8 + Math.cos(t * 9) * 1.2, y + 6.8 + Math.sin(t * 9) * 1.2, 1.4, 1.4, '#F4C542', k + 's')];
  out.push(...box(tx + 22, y - 6, 16, 11, '#D8483E', 'loco'), ...box(tx + 30, y - 13, 8, 8, '#4E7FC4', 'cab'), R(tx + 23, y - 11, 4, 5, '#33201A', 'funnel'), R(tx + 32, y - 11, 4, 4, '#FFF6DC', 'cabw'),
    ...box(tx + 4, y - 3, 14, 8, '#2F9C6A', 'car1'), ...box(tx - 14, y - 3, 14, 8, '#F4C542', 'car2'), R(tx + 18, y + 2, 4, 1.4, LINE, 'link1'), R(tx, y + 2, 4, 1.4, LINE, 'link2'),
    ...wheel(tx + 23, 'w1'), ...wheel(tx + 32, 'w2'), ...wheel(tx + 5, 'w3'), ...wheel(tx + 12, 'w4'), ...wheel(tx - 13, 'w5'), ...wheel(tx - 6, 'w6'));
  for (let i = 0; i < 3; i++) {
    const q = (t * 0.8 + i / 3) % 1;
    out.push(R(tx + 23 - 10 * q, y - 14 - 12 * q, 3 + 4 * q, 3 + 4 * q, '#FFFFFF', 'puff' + i, 0.8 * (1 - q)));
  }
  // a wind-up mouse scurrying across the front
  const mx = 220 - ((t * 17) % 300);
  out.push(R(mx, GROUND + 74, 12, 6, '#9AA0AE', 'mouse'), R(mx - 3, GROUND + 76, 3, 3, '#9AA0AE', 'snout'), R(mx - 3.6, GROUND + 76.5, 1.2, 1.2, '#E8749A', 'nose'), R(mx + 1, GROUND + 71, 4, 4, '#E8749A', 'mear'), R(mx + 1, GROUND + 75, 1.2, 1.2, LINE, 'meye'),
    R(mx + 12, GROUND + 77 + Math.sin(t * 20), 7, 1, '#E8749A', 'tail'), R(mx + 7, GROUND + 70 + Math.abs(Math.sin(t * 12)), 1.4, 4, '#F4C542', 'mkey'), R(mx + 2, GROUND + 80, 2, 1.4, LINE, 'mw1'), R(mx + 8, GROUND + 80, 2, 1.4, LINE, 'mw2'));
  return <>{out}</>;
}
