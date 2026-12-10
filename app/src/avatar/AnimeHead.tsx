import React from 'react';
import { ClipPath, Defs, Ellipse, G, LinearGradient, Path, Stop, Circle } from 'react-native-svg';
import { browOutline, mouthOutline, Point } from './face';
import type { AnimePose } from './animePose';
import { INK, LINE, line } from './animeInk';

/** Dr. Theo's head, drawn around (0,0) = middle of the face: x about +-56, y from -88 (hair) to 70 (chin). */

const d = (pts: Point[]) => pts.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`).join(' ');

const FACE = 'M-55 -18 C-57 -62 -30 -78 0 -78 C30 -78 57 -62 55 -18 C55 6 52 22 45 36 C36 52 20 66 5 71 Q0 73 -5 71 C-20 66 -36 52 -45 36 C-52 22 -55 6 -55 -18 Z';
const BACK_HAIR = 'M-62 -20 C-74 -66 -42 -96 -4 -96 C14 -104 36 -96 44 -84 C66 -74 72 -44 62 -14 L66 8 L54 0 L58 26 L46 14 C48 -10 44 -30 38 -40 L-40 -40 C-46 -28 -50 -10 -48 14 L-58 28 L-55 2 L-68 10 Z';
// the fringe: swept to our right, in pointed locks
const FRINGE = 'M-56 -10 C-66 -52 -46 -86 -10 -90 C4 -100 30 -98 38 -86 C60 -78 66 -48 57 -8 C54 -22 50 -30 45 -36 C46 -24 44 -16 41 -10 C38 -26 32 -36 25 -42 C26 -32 22 -22 16 -16 C16 -30 10 -40 2 -46 C-4 -32 -14 -24 -28 -20 C-22 -28 -20 -36 -20 -42 C-28 -34 -36 -26 -42 -22 C-40 -30 -40 -36 -39 -40 C-48 -32 -52 -22 -56 -10 Z';
const FRINGE_SHADE = 'M2 -46 C8 -64 22 -76 40 -78 C26 -70 16 -58 16 -40 Z M-20 -42 C-22 -60 -12 -78 4 -86 C-8 -74 -12 -60 -12 -48 Z M38 -52 C44 -48 48 -40 47 -28 C44 -38 40 -44 34 -48 Z';
const FRINGE_LIGHT = 'M-42 -66 C-30 -80 -12 -86 2 -84 C-8 -82 -18 -78 -24 -72 L-22 -80 L-30 -70 L-32 -74 Z M12 -86 C24 -86 36 -80 44 -70 L34 -76 L36 -68 L26 -79 Z';
const STRANDS = 'M-10 -88 C-24 -74 -34 -58 -39 -42 M10 -92 C-2 -76 -10 -62 -14 -46 M28 -86 C34 -72 36 -62 36 -50 M-30 -80 C-44 -66 -52 -46 -54 -24 M46 -72 C52 -60 55 -44 55 -26';

/** One large layered anime eye. `side` -1 = our left. */
function Eye({ side, p }: { side: 1 | -1; p: AnimePose }) {
  const f = p.face;
  const cx = side * 25, cy = 2;
  const id = side < 0 ? 'eyeL' : 'eyeR';
  const open = Math.max(0, 1 - f.blink) * Math.max(0.35, 1 - 0.45 * Math.max(0, f.lidTop) + 0.3 * Math.max(0, -f.lidTop));
  const smiling = f.lidLow > 0.45 && f.corner > 0.6;
  const mirror = (x: number) => cx + side * x; // x positive = towards the outer corner
  if (open < 0.16 || (smiling && open < 1.05)) {
    const lift = smiling ? -9 : 5; // happy ^ arcs, or a calm closed lid
    return (
      <G>
        <Path d={`M${mirror(-14)} ${cy + 3} Q${mirror(1)} ${cy + 3 + lift} ${mirror(16)} ${cy + 2}`} {...line(3.6, LINE)} />
        <Path d={`M${mirror(12)} ${cy + 1} l${side * 6} -2 M${mirror(14)} ${cy + 3} l${side * 6} 2`} {...line(1.8, LINE)} />
      </G>
    );
  }
  const slant = f.browInner; // worried lids rise inside, cross lids drop inside
  const top = cy - 13 * Math.min(1.25, open);
  const innerTop = top + (slant < 0 ? -slant * 6 : -slant * 2);
  const outerTop = top + (slant > 0 ? slant * 3 : 0);
  const bottom = cy + 12 - 6 * Math.max(0, f.lidLow);
  const lid = `M${mirror(-14)} ${cy - 2 + (1 - open) * 4} C${mirror(-11)} ${innerTop - 1} ${mirror(8)} ${top - 3} ${mirror(15)} ${outerTop + 3}`;
  const shape = `${lid} C${mirror(15)} ${cy + 3} ${mirror(11)} ${bottom} ${mirror(4)} ${bottom + 1} C${mirror(-6)} ${bottom + 2} ${mirror(-12)} ${bottom - 4} ${mirror(-14)} ${cy - 2 + (1 - open) * 4} Z`;
  const ix = cx + f.eyeX * 7, iy = cy + 1 - f.eyeY * 6;
  const small = 1 + 0.3 * f.pupil;
  return (
    <G>
      <Defs><ClipPath id={id}><Path d={shape} /></ClipPath></Defs>
      <Path d={shape} fill="#FFFFFF" />
      <G clipPath={`url(#${id})`}>
        <Path d={`M${cx - 18} ${top - 6} H${cx + 18} V${top + 6} Q${cx} ${top + 3} ${cx - 18} ${top + 8} Z`} fill="#C9D2E8" />
        <Ellipse cx={ix} cy={iy} rx={9.6 * small} ry={12.4 * small} fill="url(#iris)" stroke="#2A1608" strokeWidth={1.6} />
        <Ellipse cx={ix} cy={iy - 0.5} rx={4.4 * small} ry={6.2 * small} fill="#150A04" />
        <Path d={`M${ix - 7 * small} ${iy + 5} Q${ix} ${iy + 12 * small} ${ix + 7 * small} ${iy + 5}`} {...line(2, '#FFD58A')} opacity={0.85} />
        <Path d={`M${ix - 9} ${iy - 8} Q${ix} ${iy - 14} ${ix + 9} ${iy - 8} L${ix + 9} ${iy - 13} L${ix - 9} ${iy - 13} Z`} fill="#1B0D05" opacity={0.55} />
        <Ellipse cx={ix - 3.6} cy={iy - 5} rx={3.4} ry={4.2} fill="#FFFFFF" />
        <Circle cx={ix + 4} cy={iy + 5} r={1.8} fill="#FFFFFF" />
        <Circle cx={ix + 4.6} cy={iy - 2} r={0.9} fill="#FFFFFF" opacity={0.8} />
        {f.tears > 0.3 ? <Path d={`M${cx - 16} ${bottom - 3} Q${cx} ${bottom - 7} ${cx + 16} ${bottom - 3} V${bottom + 5} H${cx - 16} Z`} fill="#BFE6FF" opacity={0.8 * f.tears} /> : null}
      </G>
      {/* upper lash line, thick and tapering, with two flicks; crease above; short lower line */}
      <Path d={`${lid} L${mirror(19)} ${outerTop + 1} L${mirror(14)} ${outerTop - 1} C${mirror(8)} ${top - 7} ${mirror(-9)} ${innerTop - 4} ${mirror(-14)} ${cy - 3 + (1 - open) * 4} Z`} fill={LINE} />
      <Path d={`M${mirror(14)} ${outerTop + 2} l${side * 4} 5`} {...line(2, LINE)} />
      <Path d={`M${mirror(-9)} ${innerTop - 8} Q${mirror(2)} ${top - 11} ${mirror(12)} ${outerTop - 6}`} {...line(1.2, INK.skinLine)} />
      <Path d={`M${mirror(2)} ${bottom + 1.5} Q${mirror(9)} ${bottom} ${mirror(13)} ${bottom - 5}`} {...line(1.5, LINE)} />
    </G>
  );
}

function Brow({ side, p }: { side: 1 | -1; p: AnimePose }) {
  const f = p.face;
  const [top, bottom] = browOutline({ lift: f.brow, inner: f.browInner - 0.3 * f.browTilt, outer: f.browOuter + 0.4 * f.browTilt, pinch: f.browPinch }, 8);
  const map = ([x, y]: Point): Point => [side * (11 + x * 15), -19 - (y - 0.25) * 11];
  return <Path d={`${d(top.map(map))} ${d(bottom.map(map).reverse()).replace('M', 'L')} Z`} fill={INK.hairShade} stroke={INK.hairShade} strokeWidth={1} strokeLinejoin="round" />;
}

function Mouth({ p }: { p: AnimePose }) {
  const f = p.face;
  const o = mouthOutline({ open: f.open, corner: f.corner, wide: f.wide, round: f.round, press: f.press, bite: f.bite }, 14);
  const U = 14.5, cy = 43;
  const map = ([x, y]: Point): Point => [x * U, cy - y * U * 1.2];
  const top = o.innerTop.map(map), bottom = o.innerBottom.map(map);
  const shape = `${d(top)} ${d([...bottom].reverse()).replace('M', 'L')} Z`;
  const open = o.gap > 0.07;
  const teethDrop = Math.min(o.gap * U * 0.36, 5) * Math.min(1, f.teeth + 0.2);
  const w = o.width * U;
  return (
    <G>
      {open ? (
        <G>
          <Defs><ClipPath id="mouthClip"><Path d={shape} /></ClipPath></Defs>
          <Path d={shape} fill="#6E2230" />
          <G clipPath="url(#mouthClip)">
            <Path d={`${d(top.map(([x, y]) => [x, y - 3]))} ${d(top.map(([x, y]) => [x, y + teethDrop] as Point).reverse()).replace('M', 'L')} Z`} fill="#FFFFFF" />
            <Ellipse cx={0} cy={bottom[7][1] + 1} rx={w * 0.62} ry={Math.max(1, o.gap * U * (0.32 + 0.3 * f.tongue))} fill="#E8737C" />
            {f.teeth > 0.6 && f.corner < -0.2 ? <Path d={`M${-w} ${(top[7][1] + bottom[7][1]) / 2} H${w}`} {...line(1.2, '#7A4048')} /> : null}
          </G>
          <Path d={shape} {...line(2, LINE)} />
        </G>
      ) : (
        <Path d={d(top)} {...line(2.4, LINE)} />
      )}
      {f.bite > 0.5 ? <Path d={`M-7 ${cy - 1} h14 v3 q-7 2 -14 0 Z`} fill="#FFFFFF" stroke={LINE} strokeWidth={1} /> : null}
      <Path d={`M-5 ${Math.max(bottom[7][1], top[7][1]) + 5} q5 2.5 10 0`} {...line(1.4, INK.skinLine)} />
    </G>
  );
}

/** Round thin-framed glasses with a glare that can flash, the classic "clever" moment. */
function Glasses({ glint }: { glint: number }) {
  return (
    <G>
      {([-1, 1] as const).map((s) => (
        <G key={s}>
          <Path d={`M${s * 8} -10 Q${s * 25} -17 ${s * 43} -10 Q${s * 47} 12 ${s * 34} 21 Q${s * 22} 26 ${s * 13} 18 Q${s * 6} 8 ${s * 8} -10 Z`} fill="#CDE8FF" fillOpacity={0.1} stroke="#2B2B36" strokeWidth={2.1} />
          <Path d={`M${s * 25 - 11} -6 l8 -4 M${s * 25 - 11} 0 l14 -8`} {...line(1.8, '#FFFFFF')} opacity={0.55} />
          <Path d={`M${s * 43} -9 L${s * 56} -6 L${s * 58} 2`} {...line(2.1, '#2B2B36')} />
        </G>
      ))}
      <Path d="M-8 -6 Q0 -11 8 -6" {...line(2.1, '#2B2B36')} />
      {glint > 0.05 ? (
        <G opacity={glint}>
          {([-1, 1] as const).map((s) => <Path key={s} d={`M${s * 8} -10 Q${s * 25} -17 ${s * 43} -10 Q${s * 47} 12 ${s * 34} 21 Q${s * 22} 26 ${s * 13} 18 Q${s * 6} 8 ${s * 8} -10 Z`} fill="#F2FAFF" fillOpacity={0.72} />)}
          <Path d="M40 -16 l2.5 8 8 2.5 -8 2.5 -2.5 8 -2.5 -8 -8 -2.5 8 -2.5 Z" fill="#FFFFFF" />
        </G>
      ) : null}
    </G>
  );
}

/** The drawn marks anime uses for feelings: tear streaks, cross-vein, gloom lines, sweat drop, shock lines, sparkles. */
function Marks({ p, t, feel, level }: { p: AnimePose; t: number; feel: string; level: number }) {
  const f = p.face;
  const out: React.ReactNode[] = [];
  const star = (x: number, y: number, r: number, key: string, o: number) => (
    <Path key={key} d={`M${x} ${y - r} Q${x + r * 0.18} ${y - r * 0.18} ${x + r} ${y} Q${x + r * 0.18} ${y + r * 0.18} ${x} ${y + r} Q${x - r * 0.18} ${y + r * 0.18} ${x - r} ${y} Q${x - r * 0.18} ${y - r * 0.18} ${x} ${y - r} Z`} fill="#FFF3A8" stroke="#F2B63D" strokeWidth={1} opacity={o} />
  );
  if (f.tears > 0.3) {
    for (const s of [-1, 1]) {
      const q = (t / 2.4 + (s > 0 ? 0 : 0.5)) % 1;
      const y = 16 + 40 * q * q;
      out.push(<Path key={`tr${s}`} d={`M${s * 30} 14 Q${s * 36} 30 ${s * 32} ${y}`} {...line(2.6, '#BFE6FF')} opacity={0.8 * level} />);
      out.push(<Path key={`td${s}`} d={`M${s * 32} ${y - 6} q5 7 0 10 q-5 -3 0 -10 Z`} fill="#BFE6FF" stroke="#6FB6E8" strokeWidth={1} opacity={level * (1 - q * q)} />);
    }
  }
  if (feel === 'angry') {
    const s = 1 + 0.14 * Math.sin(t * 11);
    out.push(<G key="vein" transform={`translate(44 -58) scale(${s})`} opacity={level}><Path d="M-10 -3 Q-3 -3 -3 -10 M3 -10 Q3 -3 10 -3 M10 3 Q3 3 3 10 M-3 10 Q-3 3 -10 3" {...line(3.4, '#E5483E')} /></G>);
  }
  if (feel === 'afraid') {
    out.push(<G key="gloom" opacity={0.6 * level}>{[-38, -28, -18, -8, 4, 16].map((x, i) => <Path key={x} d={`M${x} -42 v${14 + (i % 3) * 6}`} {...line(2, '#5566A8')} />)}</G>);
    const q = (t / 1.8) % 1;
    out.push(<Path key="sweat" d={`M52 ${-40 + 24 * q} q9 13 0 18 q-9 -5 0 -18 Z`} fill="#CDEBFF" stroke="#4E97D1" strokeWidth={1.6} opacity={level * (1 - q * 0.6)} />);
  }
  if (feel === 'surprised') {
    const pop = 0.6 + 0.4 * Math.abs(Math.sin(t * 5));
    out.push(<G key="shock" opacity={level * pop}><Path d="M62 -70 l14 -16 M74 -52 l20 -8 M46 -86 l6 -20" {...line(3.6, '#FFFFFF')} /><Path d="M-62 -70 l-14 -16 M-74 -52 l-20 -8" {...line(3.6, '#FFFFFF')} /></G>);
  }
  if (feel === 'happy' && level > 0.5) {
    for (let i = 0; i < 4; i++) {
      const q = (t * 0.45 + i / 4) % 1;
      out.push(star([-78, 80, -66, 70][i], [-46, -30, 22, 36][i] - q * 22, 5 + 5 * Math.sin(Math.PI * q), `sp${i}`, Math.sin(Math.PI * q) * level));
    }
  }
  return <G>{out}</G>;
}

export function AnimeHead({ p, t, feel, level, sway }: { p: AnimePose; t: number; feel: string; level: number; sway: number }) {
  const f = p.face;
  // a flat drawing that turns: nearer layers shift further than farther ones
  const yaw = Math.max(-0.5, Math.min(0.5, p.yaw)), pitch = Math.max(-0.4, Math.min(0.4, p.pitch));
  const layer = (depth: number) => `translate(${(yaw * depth).toFixed(2)} ${(pitch * depth * 0.8).toFixed(2)})`;
  const blush = Math.max(0, f.blush);
  return (
    <G>
      <Defs>
        <LinearGradient id="iris" x1="0" y1="0" x2="0" y2="1"><Stop offset="0" stopColor="#2B1406" /><Stop offset="0.55" stopColor="#8A4F1C" /><Stop offset="1" stopColor="#F0A23C" /></LinearGradient>
      </Defs>
      <G transform={layer(-8)}><Path d={BACK_HAIR} fill={INK.hairShade} stroke={LINE} strokeWidth={2.2} strokeLinejoin="round" /></G>
      {([-1, 1] as const).map((s) => (
        <G key={s} transform={layer(-3)}>
          <Path d={`M${s * 52} -4 C${s * 68} -12 ${s * 70} 14 ${s * 60} 22 C${s * 56} 28 ${s * 50} 26 ${s * 48} 20 Z`} fill={INK.skin} stroke={LINE} strokeWidth={2} />
          <Path d={`M${s * 56} 2 C${s * 64} 2 ${s * 62} 14 ${s * 55} 17`} {...line(1.5, INK.skinLine)} />
        </G>
      ))}
      <Path d={FACE} fill={INK.skin} stroke={LINE} strokeWidth={2.2} strokeLinejoin="round" />
      {/* cel shadows: under the fringe and down one cheek */}
      <Path d="M-53 -30 C-30 -34 -22 -26 -18 -30 C-8 -20 6 -26 14 -34 C24 -22 38 -24 41 -16 C46 -26 50 -22 54 -14 C54 -50 30 -70 0 -70 C-30 -70 -54 -54 -53 -30 Z" fill={INK.skinShade} opacity={0.75} />
      <Path d="M55 -12 C55 8 52 22 45 36 C36 52 20 66 5 71 C18 60 36 44 42 24 C47 10 45 -4 55 -12 Z" fill={INK.skinShade} opacity={0.8} />
      <G transform={layer(13)}>
        {blush > 0.05 ? ([-1, 1] as const).map((s) => (
          <G key={s} opacity={blush}>
            <Ellipse cx={s * 34} cy={24} rx={13} ry={7} fill="#FF8A80" opacity={0.45} />
            <Path d={`M${s * 34 - 7} 27 l4 -7 M${s * 34 - 1} 28 l4 -7 M${s * 34 + 5} 27 l4 -7`} {...line(1.4, '#E5605C')} />
          </G>
        )) : null}
        <Eye side={-1} p={p} />
        <Eye side={1} p={p} />
        <G transform={layer(2)}>
          <Path d="M2 18 L5 29 Q4 31 0 31" {...line(1.8, INK.skinLine)} />
          <Path d="M3 20 L7 29 L4 29 Z" fill={INK.skinShade} />
        </G>
        <Mouth p={p} />
      </G>
      <G transform={layer(17)}><Glasses glint={p.glint} /></G>
      <G transform={layer(7)}>
        <Path d={FRINGE} fill={INK.hair} stroke={LINE} strokeWidth={2.2} strokeLinejoin="round" />
        <Path d={FRINGE_SHADE} fill={INK.hairShade} />
        <Path d={FRINGE_LIGHT} fill={INK.hairLight} />
        <Path d={STRANDS} {...line(1.3, INK.hairShade)} />
        {/* the one strand that never lies down: it springs as he moves */}
        <G transform={`rotate(${sway.toFixed(1)} 6 -92)`}>
          <Path d="M2 -92 C0 -112 18 -120 30 -112 C18 -112 10 -104 11 -91 Z" fill={INK.hair} stroke={LINE} strokeWidth={2} strokeLinejoin="round" />
        </G>
      </G>
      {/* brows drawn over the hair, the anime way, so feelings always read */}
      <G transform={layer(13)} opacity={0.95}><Brow side={-1} p={p} /><Brow side={1} p={p} /></G>
      <G transform={layer(10)}><Marks p={p} t={t} feel={feel} level={level} /></G>
    </G>
  );
}
