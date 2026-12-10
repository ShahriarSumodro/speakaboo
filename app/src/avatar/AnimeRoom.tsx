import React from 'react';
import { Circle, Defs, Ellipse, G, LinearGradient, Path, RadialGradient, Rect, Stop } from 'react-native-svg';
import { line } from './animeInk';

/** Dr. Theo's study at golden hour, painted soft so he stands out in front of it. Picture units: 400 x 640, plus wide sides. */
const INK = '#4A2E22';
const rect = (x: number, y: number, w: number, h: number, fill: string, key?: string, stroke?: string) => (
  <Rect key={key ?? `${x},${y},${w},${h}`} x={x} y={y} width={w} height={h} fill={fill} stroke={stroke} strokeWidth={stroke ? 1.6 : 0} />
);
const SPINES = ['#7A9BB8', '#C77B62', '#8EAE78', '#DDB65E', '#9C7FAE', '#5E9C97', '#C99269', '#7C86A8', '#B5606A', '#E8DCC0'];

function books(x: number, base: number, width: number, seed: number, key: string) {
  const out: React.ReactNode[] = [];
  let at = x, i = 0;
  while (at < x + width - 7) {
    const w = 7 + ((i * 5 + seed) % 4) * 2, h = 38 + ((i * 13 + seed * 3) % 6) * 4;
    const colour = SPINES[(i * 7 + seed) % SPINES.length];
    if ((i + seed) % 11 === 5) { // one leaning, then a small gap
      out.push(<Path key={`${key}l${i}`} d={`M${at + 4} ${base} l11 ${-h + 6} l${w} 3 l-11 ${h - 6} Z`} fill={colour} stroke={INK} strokeWidth={1.3} />);
      at += w + 17;
    } else {
      out.push(rect(at, base - h, w, h, colour, `${key}${i}`, INK));
      out.push(rect(at + 1.5, base - h + 7, w - 3, 2.2, '#F7E9B8', `${key}a${i}`), rect(at + 1.5, base - 10, w - 3, 2.2, '#F7E9B8', `${key}b${i}`));
      out.push(rect(at + w - 2.6, base - h + 1, 2, h - 2, '#00000026', `${key}s${i}`));
      at += w + 0.6;
    }
    i++;
  }
  return out;
}

function bookcase(x: number, w: number, seed: number, key: string) {
  const out: React.ReactNode[] = [rect(x, 40, w, 480, '#7C5038', `${key}c`, INK), rect(x + 7, 48, w - 14, 466, '#4F3126', `${key}i`)];
  [116, 186, 256, 326, 396, 466].forEach((y, i) => {
    out.push(...books(x + 11, y, w - 22, seed + i * 3, `${key}${i}-`));
    out.push(rect(x + 5, y, w - 10, 8, '#97684A', `${key}sh${i}`, INK), rect(x + 7, y + 8, w - 14, 7, '#00000040', `${key}sd${i}`));
  });
  out.push(rect(x - 6, 32, w + 12, 14, '#97684A', `${key}top`, INK));
  return out;
}

const SKULL = 'M0 40 C-2 18 18 2 46 2 C60 -4 86 0 96 14 C122 18 146 28 150 40 C152 48 146 52 136 52 L130 60 L124 52 L116 62 L109 52 L101 63 L94 52 L86 62 L80 50 C70 52 66 62 68 70 C46 74 14 66 0 40 Z';
const JAW = 'M34 70 C56 82 100 78 140 66 L134 62 L128 70 L121 62 L112 72 L105 64 L96 73 L89 65 L80 73 C66 74 48 70 40 60 Z';

function Still() {
  const out: React.ReactNode[] = [];
  // wall, wainscot, floor
  out.push(<Rect key="wall" x={-900} y={0} width={2200} height={640} fill="url(#wall)" />);
  for (let x = -900; x < 1300; x += 34) out.push(rect(x, 0, 10, 430, '#FFFFFF14', `st${x}`));
  for (let x = -880; x < 1300; x += 68) out.push(<Path key={`dm${x}`} d={`M${x} 90 l7 10 -7 10 -7 -10 Z M${x + 34} 170 l7 10 -7 10 -7 -10 Z M${x} 250 l7 10 -7 10 -7 -10 Z M${x + 34} 330 l7 10 -7 10 -7 -10 Z`} fill="#C99A6A30" />);
  out.push(rect(-900, 430, 2200, 210, '#8E6045'), rect(-900, 424, 2200, 12, '#A97A58', 'rail', INK));
  for (let x = -890; x < 1300; x += 92) out.push(rect(x, 452, 70, 108, '#7E5239', `pn${x}`, INK), rect(x + 8, 460, 54, 92, '#8A5C42', `pi${x}`));
  out.push(rect(-900, 576, 2200, 64, '#5E3A2A'));
  for (let x = -900; x < 1300; x += 58) out.push(<Path key={`fl${x}`} d={`M${x} 576 L${x - 22} 640`} {...line(1.4, '#45281D')} />);

  // tall arched window on our right, evening sky, town and trees
  out.push(<Path key="frame" d="M254 330 V120 C254 40 392 40 392 120 V330 Z" fill="#F4E4C8" stroke={INK} strokeWidth={2.4} />);
  out.push(<Path key="sky" d="M264 320 V122 C264 52 382 52 382 122 V320 Z" fill="url(#sky)" />);
  out.push(<Circle key="sun" cx={352} cy={206} r={44} fill="url(#sunGlow)" />, <Circle key="sun2" cx={352} cy={206} r={15} fill="#FFF3C4" />);
  out.push(<Path key="far" d="M264 262 h14 v-18 h12 v12 h10 v-30 l8 -10 8 10 v30 h12 v-14 h16 v20 h14 v-26 h12 v18 h12 v52 H264 Z" fill="#9C84B4" />);
  out.push(<Path key="near" d="M264 290 q10 -28 28 -14 q8 -24 30 -10 q14 -20 30 0 q18 -12 30 10 v44 H264 Z" fill="#5F7B63" />);
  out.push(<Path key="near2" d="M264 308 q22 -20 46 -4 q24 -18 46 0 q14 -8 26 0 v16 H264 Z" fill="#445E4B" />);
  out.push(<Path key="bars" d="M323 54 V320 M264 130 H382 M264 226 H382 M323 130 L282 76 M323 130 L364 76" {...line(4.4, '#F4E4C8')} />);
  out.push(rect(246, 322, 154, 14, '#F4E4C8', 'sill', INK));

  // bookcases to the sides
  out.push(...bookcase(-34, 126, 2, 'bl'), ...bookcase(-330, 200, 7, 'bll'), ...bookcase(500, 200, 4, 'br'));

  // a small fossil skull on a shelf, left of him
  out.push(rect(78, 196, 100, 9, '#97684A', 'sk-shelf', INK), <Path key="br1" d="M90 205 v14 l14 -14 Z M166 205 v14 l-14 -14 Z" fill="#6E4630" stroke={INK} strokeWidth={1.4} />);
  out.push(
    <G key="skull" transform="translate(90 141) scale(0.56)">
      <Path d={SKULL} fill="#F1E5C8" stroke={INK} strokeWidth={3} strokeLinejoin="round" />
      <Path d="M0 40 C14 66 46 74 68 70 C66 62 70 52 80 50 C50 56 20 56 0 40 Z" fill="#D2BF98" />
      <Ellipse cx={52} cy={26} rx={13} ry={11} fill="#5A3E2C" />
      <Ellipse cx={86} cy={30} rx={9} ry={8} fill="#7A5A40" />
      <Circle cx={134} cy={36} r={4} fill="#7A5A40" />
      <Path d="M20 14 q10 10 6 24 M64 8 l8 12 M100 30 q14 2 22 10" {...line(1.8, '#A88E66')} />
      <Path d={JAW} fill="#E5D5B2" stroke={INK} strokeWidth={3} strokeLinejoin="round" />
    </G>,
  );
  out.push(rect(108, 186, 44, 10, '#5E3A2A', 'sk-stand', INK));

  // framed skeleton chart
  out.push(rect(76, 64, 150, 96, '#6E4630', 'ch-f', INK), rect(83, 71, 136, 82, '#F3E6C6', 'ch-p'));
  out.push(<Path key="spine" d="M96 92 Q106 82 112 94 Q122 118 142 112 Q166 108 180 120 Q194 130 210 126" {...line(3.4, '#7A5E3E')} />);
  out.push(<Ellipse key="head" cx={95} cy={90} rx={7} ry={4.6} fill="#7A5E3E" />);
  out.push(<Path key="ribs" d="M134 114 q-2 14 2 20 M142 112 q0 16 4 22 M150 111 q2 15 6 20 M158 111 q4 12 8 17 M130 118 l-4 24 h-5 M146 122 l2 20 h5 M164 118 l-3 24 h-5 M176 120 l5 22 h5" {...line(2, '#7A5E3E')} />);
  out.push(<Path key="cap" d="M164 80 h46 M172 87 h34 M92 148 h70" {...line(1.8, '#B4806A')} />);

  // desk with lamp, globe, papers on our right
  out.push(rect(264, 452, 190, 14, '#A97A58', 'desk-top', INK), rect(272, 466, 174, 110, '#6E4630', 'desk', INK));
  out.push(rect(284, 478, 70, 40, '#7E5239', 'dr1', INK), rect(364, 478, 70, 40, '#7E5239', 'dr2', INK), <Circle key="k1" cx={319} cy={498} r={4} fill="#E8B84E" />, <Circle key="k2" cx={399} cy={498} r={4} fill="#E8B84E" />);
  out.push(<Circle key="lampglow" cx={372} cy={392} r={76} fill="url(#lampGlow)" />);
  out.push(<Path key="lamp" d="M360 452 q16 -10 32 0 Z M376 448 L388 416 L370 388" {...line(4, '#3F6E5C')} />, <Path key="shade" d="M344 396 q8 -30 38 -26 l8 14 q-22 18 -46 12 Z" fill="#4C8A6E" stroke={INK} strokeWidth={2} />, <Ellipse key="bulb" cx={366} cy={394} rx={18} ry={5} fill="#FFF0B8" />);
  out.push(<Path key="papers" d="M292 452 l6 -8 h40 l4 8 Z M298 444 l4 -5 h36 l2 5 Z" fill="#FDF7E6" stroke={INK} strokeWidth={1.4} />);
  out.push(<Path key="pen" d="M330 440 l22 -26 l4 3 l-20 27 Z" fill="#4E6FB0" stroke={INK} strokeWidth={1.2} />);

  // potted fern, bottom left
  out.push(<Path key="pot" d="M28 520 h64 l-9 58 h-46 Z" fill="#C06C4C" stroke={INK} strokeWidth={2} />, rect(22, 510, 76, 14, '#D07E5C', 'pot-rim', INK));
  for (let i = 0; i < 11; i++) {
    const a = -1.5 + i * 0.3, len = 62 + (i % 3) * 18;
    const tx = 60 + Math.sin(a) * len, ty = 510 - Math.cos(a) * len;
    out.push(<Path key={`leaf${i}`} d={`M60 510 Q${60 + Math.sin(a - 0.35) * len * 0.7} ${510 - Math.cos(a - 0.35) * len * 0.7} ${tx} ${ty} Q${60 + Math.sin(a + 0.35) * len * 0.6} ${510 - Math.cos(a + 0.35) * len * 0.6} 60 510 Z`} fill={['#4F8A58', '#63A264', '#3E7048'][i % 3]} stroke="#2C4A32" strokeWidth={1.3} />);
  }
  // the whole room sits a little back: a soft warm veil
  out.push(rect(-900, 0, 2200, 640, '#FFE7C81F', 'veil'));
  return (
    <>
      <Defs>
        <LinearGradient id="wall" x1="0" y1="0" x2="0" y2="1"><Stop offset="0" stopColor="#D9B98F" /><Stop offset="0.7" stopColor="#F2DDBA" /><Stop offset="1" stopColor="#E3C59C" /></LinearGradient>
        <LinearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><Stop offset="0" stopColor="#7FA6E0" /><Stop offset="0.55" stopColor="#F6C8B4" /><Stop offset="1" stopColor="#FFDF9E" /></LinearGradient>
        <RadialGradient id="sunGlow" cx="0.5" cy="0.5" r="0.5"><Stop offset="0" stopColor="#FFF3C4" stopOpacity="0.95" /><Stop offset="1" stopColor="#FFD58A" stopOpacity="0" /></RadialGradient>
        <RadialGradient id="lampGlow" cx="0.5" cy="0.5" r="0.5"><Stop offset="0" stopColor="#FFE6A0" stopOpacity="0.75" /><Stop offset="1" stopColor="#FFE6A0" stopOpacity="0" /></RadialGradient>
        <LinearGradient id="shaft" x1="1" y1="0" x2="0" y2="1"><Stop offset="0" stopColor="#FFF1C8" stopOpacity="0.5" /><Stop offset="1" stopColor="#FFF1C8" stopOpacity="0" /></LinearGradient>
      </Defs>
      {out}
    </>
  );
}

export const AnimeRoom = React.memo(Still);

/** What moves behind him: clouds and birds outside, the curtain, a hanging pterosaur model, the clock, steam, dust and light. */
export function AnimeRoomLife({ t }: { t: number }) {
  const sway = Math.sin(t * 0.8), out: React.ReactNode[] = [];
  for (const [i, y] of [104, 160].entries()) {
    const x = 268 + ((t * (2.4 + i) + i * 60) % 86);
    out.push(<Path key={`cl${i}`} d={`M${x} ${y} q4 -9 13 -6 q6 -10 17 -2 q10 -1 9 8 Z`} fill="#FFF2EC" opacity={0.85 * Math.sin(Math.PI * ((x - 268) / 86))} />);
  }
  for (let i = 0; i < 3; i++) {
    const x = 270 + ((t * 9 + i * 12) % 100), y = 176 + i * 6 + 3 * Math.sin(t * 2 + i), f = Math.sin(t * 9 + i) * 2.5;
    out.push(<Path key={`bd${i}`} d={`M${x} ${y + f} q3 -3 5 0 q2 -3 5 0`} {...line(1.2, '#5A4468')} />);
  }
  // curtain
  out.push(<Path key="curtain" d={`M388 70 H430 V344 Q${414 + 5 * sway} 336 ${392 + 7 * sway} 346 Q${372 + 4 * sway} 300 ${386 + 2 * sway} 226 Q404 190 388 150 Z`} fill="#B4503F" stroke={INK} strokeWidth={2} />);
  out.push(<Path key="folds" d={`M410 74 Q400 200 ${398 + 5 * sway} 340 M424 76 Q420 200 ${420 + 3 * sway} 338`} {...line(3, '#8E3B30')} />);
  out.push(<Path key="rod" d="M240 64 H430" {...line(5, '#5E3A2A')} />, <Circle key="rodend" cx={240} cy={64} r={6} fill="#E8B84E" stroke={INK} strokeWidth={1.4} />);
  // a flying-reptile model hanging from the ceiling, turning slowly
  const turn = 0.75 + 0.25 * Math.cos(t * 0.35), px = 190 + 4 * sway;
  out.push(<Path key="string" d={`M190 -10 L${px} 22`} {...line(1, '#6E5040')} />);
  out.push(
    <G key="ptero" transform={`translate(${px} 30) scale(${turn} 1) rotate(${2 * sway})`}>
      <Path d={`M-6 0 Q-34 ${-16 - 3 * sway} -66 -4 Q-48 0 -40 8 Q-28 2 -22 10 Q-14 4 -6 9 Z M6 0 Q34 ${-16 - 3 * sway} 66 -4 Q48 0 40 8 Q28 2 22 10 Q14 4 6 9 Z`} fill="#E4CFA4" stroke={INK} strokeWidth={1.4} />
      <Path d="M-7 -2 Q0 -8 7 -2 L4 14 L0 20 L-4 14 Z M0 -5 L-3 -14 L14 -20 L3 -9 Z" fill="#CBB184" stroke={INK} strokeWidth={1.4} />
    </G>,
  );
  // wall clock
  const now = new Date();
  const hand = (deg: number, len: number, w: number, colour: string, key: string) => <Path key={key} d={`M44 20 l${(Math.sin(deg) * len).toFixed(1)} ${(-Math.cos(deg) * len).toFixed(1)}`} {...line(w, colour)} />;
  out.push(<Circle key="clk" cx={44} cy={20} r={17} fill="#FBF3DC" stroke="#6E4630" strokeWidth={5} />);
  out.push(hand(((now.getHours() % 12) + now.getMinutes() / 60) * 0.5236, 8, 2.4, INK, 'h'), hand(now.getMinutes() * 0.1047, 12, 1.8, INK, 'm'), hand(now.getSeconds() * 0.1047, 13, 0.9, '#C0392B', 's'));
  // mug and its steam
  out.push(rect(274, 428, 18, 24, '#3F7EA8', 'mug', INK), <Path key="handle" d="M292 434 q10 2 0 12" {...line(3, '#3F7EA8')} />);
  for (let i = 0; i < 2; i++) {
    const q = (t / 2.6 + i / 2) % 1, y = 424 - q * 30;
    out.push(<Path key={`stm${i}`} d={`M${281 + i * 5} ${y} q-7 -7 0 -13 q7 -6 0 -13`} {...line(2.4, '#FFFFFF')} opacity={0.6 * Math.sin(Math.PI * q)} />);
  }
  // light from the window, and dust drifting in it
  out.push(<Path key="shaft" d="M276 90 L382 150 L190 640 L20 640 Z" fill="url(#shaft)" opacity={0.45 + 0.08 * Math.sin(t * 0.6)} />);
  for (let i = 0; i < 18; i++) {
    const x = 90 + ((i * 53) % 250) + 14 * Math.sin(t * 0.3 + i), y = 110 + ((i * 97 + t * (4 + (i % 4))) % 400);
    out.push(<Circle key={`du${i}`} cx={x} cy={y} r={0.8 + (i % 3) * 0.55} fill="#FFF6D8" opacity={0.35 + 0.35 * Math.sin(t * 1.4 + i)} />);
  }
  return <>{out}</>;
}
