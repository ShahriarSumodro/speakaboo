import React, { useEffect, useRef, useState } from 'react';
import { View } from 'react-native';
import Svg, { G, Rect } from 'react-native-svg';
import { Director } from './performance';
import { PixelPose, pixelPose } from './pixelPose';

/**
 * A 2D, blocky "voxel world" scene (sky, sun, square clouds, trees, a grass-and-dirt ground, flowers, a torch) with an
 * ORIGINAL pixel-art electric critter, Zappo. Drawn with SVG rectangles so it is crisp on every screen. It plays the
 * same server timeline as the 3D character (mouth from the voice, gestures, hop-in), so it also syncs with a display.
 */
const W = 160, H = 300, GROUND = 208;
const Y = '#8E7CF0', Y2 = '#6F5FD0', BELLY = '#DAD3FF', DK = '#2A2330', RED = '#E5483E', BR = '#4A3D99', WH = '#FFFFFF', BOLT = '#FFD23F';

const R = (x: number, y: number, w: number, h: number, fill: string, key?: string | number, o?: number) => <Rect {...({ shapeRendering: "crispEdges" } as any)} key={key} x={x} y={y} width={w} height={h} fill={fill} opacity={o} />;

function Scene() {
  const out: React.ReactNode[] = [];
  out.push(R(-1200, 0, W + 2400, GROUND, '#7EC8F2', 'sky'), R(-1200, 120, W + 2400, 90, '#98D4F5', 'sky2'), R(-1200, 160, W + 2400, 50, '#B4DFF7', 'sky3'));
  // sun
  out.push(R(118, 22, 22, 22, '#FFE066', 'sun'), R(122, 18, 14, 4, '#FFE066', 's1'), R(122, 46, 14, 4, '#FFE066', 's2'), R(114, 26, 4, 14, '#FFE066', 's3'), R(142, 26, 4, 14, '#FFE066', 's4'));
  // blocky clouds
  const cloud = (x: number, y: number, k: string) => [R(x + 6, y, 18, 6, WH, k + 'a'), R(x, y + 6, 32, 8, WH, k + 'b'), R(x + 8, y + 14, 16, 4, '#E8F4FB', k + 'c')];
  out.push(...cloud(14, 40, 'c1'), ...cloud(80, 70, 'c2'), ...cloud(-6, 100, 'c3'));
  // far hills, stepped
  [[-1200, 176, 1240, 32], [0, 170, 40, 38], [40, 180, 30, 28], [70, 164, 36, 44], [106, 176, 54, 32], [160, 176, 1200, 32]].forEach(([x, y, w, h], i) => out.push(R(x, y, w, h, i % 2 ? '#6DB35A' : '#5FA64E', 'h' + i)));
  // trees
  const tree = (x: number, k: string) => [R(x + 8, 162, 8, 46, '#6B4423', k + 't'), R(x, 136, 24, 26, '#2F8F3A', k + 'l1'), R(x + 4, 126, 16, 12, '#3AA546', k + 'l2'), R(x + 8, 150, 4, 4, '#2A7D33', k + 'l3'), R(x + 14, 142, 4, 4, '#2A7D33', k + 'l4')];
  out.push(...tree(4, 'tr1'), ...tree(134, 'tr2'));
  // ground: grass strip then dirt with pixel noise
  out.push(R(-1200, GROUND, W + 2400, 8, '#5DB84A', 'g1'), R(-1200, GROUND + 8, W + 2400, 4, '#4DA03C', 'g2'), R(-1200, GROUND + 12, W + 2400, H - GROUND - 12, '#8A5A34', 'dirt'));
  for (let i = 0; i < 70; i++) {
    const x = (i * 37) % 152, y = GROUND + 14 + ((i * 53) % 70);
    out.push(R(x, y, 8, 8, i % 3 === 0 ? '#7A4B28' : i % 3 === 1 ? '#9A6A40' : '#6E4424', 'd' + i));
  }
  for (let i = 0; i < 20; i++) out.push(R(i * 8, GROUND + 4, 4, 4, '#6BCB57', 'gt' + i));
  // flowers and a torch
  [[24, 'r1', RED], [52, 'r2', '#FFFFFF'], [112, 'r3', '#B07BFF'], [140, 'r4', RED]].forEach(([x, k, c]) => out.push(R(x as number + 2, GROUND - 6, 2, 6, '#2F8F3A', k + 's'), R(x as number, GROUND - 10, 6, 4, c as string, k + 'f')));
  out.push(R(8, GROUND - 22, 4, 22, '#6B4423', 'torch'), R(6, GROUND - 30, 8, 8, '#FF9A2E', 'f1'), R(8, GROUND - 34, 4, 6, '#FFE066', 'f2'));
  // a treasure chest
  out.push(R(128, GROUND - 14, 22, 14, '#9B6A2F', 'ch1'), R(128, GROUND - 14, 22, 4, '#B07B38', 'ch2'), R(137, GROUND - 8, 4, 4, '#E8C547', 'ch3'));
  return <>{out}</>;
}

function Critter({ p, t }: { p: PixelPose; t: number }) {
  const flick = 0.6 + 0.4 * Math.sin(t * 40);
  const h = Math.max(0.5, 3 * p.eye);
  const eyeY = 14 + (3 - h) / 2 + p.look * 0.8;
  const mh = p.mouth < 0.12 ? 0.8 : 1 + Math.round(p.mouth * 3);
  return (
    <G transform={`translate(${20 + p.x} ${GROUND - 132 + p.y * 3}) scale(3) translate(0 44) scale(1 ${p.squash}) translate(0 -44)`}>
      {/* tail */}
      <G transform={`rotate(${p.tail} 30 34)`}>
        {R(30, 32, 3, 3, BR, 'ta')}{R(32, 29, 4, 4, BOLT, 'tb')}{R(35, 25, 4, 4, BOLT, 'tc')}{R(33, 22, 6, 3, BOLT, 'td')}{R(35, 18, 4, 5, BOLT, 'te')}
      </G>
      {/* legs and feet */}
      {R(13, 37, 5, 4, Y2, 'l1')}{R(22, 37, 5, 4, Y2, 'l2')}{R(12, 41, 7, 3, BR, 'f1')}{R(21, 41, 7, 3, BR, 'f2')}
      {/* body */}
      {R(12, 25, 16, 13, Y, 'body')}{R(15, 28, 10, 8, BELLY, 'belly')}{R(12, 30, 2, 2, BOLT, 'st1')}{R(26, 30, 2, 2, BOLT, 'st2')}
      {/* arms */}
      <G transform={`rotate(${p.armL} 10 27)`}>{R(8, 27, 4, 7, Y, 'al')}{R(8, 33, 4, 2, Y2, 'alh')}</G>
      <G transform={`rotate(${p.armR} 30 27)`}>{R(28, 27, 4, 7, Y, 'ar')}{R(28, 33, 4, 2, Y2, 'arh')}</G>
      {/* head */}
      <G transform={`translate(0 ${p.headDy}) rotate(${p.headRot} 20 24)`}>
        <G transform={`rotate(${p.earL} 11 9)`}>{R(9, -3, 4, 12, Y, 'el')}{R(9, -3, 4, 4, BOLT, 'elt')}</G>
        <G transform={`rotate(${p.earR} 29 9)`}>{R(27, -3, 4, 12, Y, 'er')}{R(27, -3, 4, 4, BOLT, 'ert')}</G>
        {R(10, 9, 20, 16, Y, 'head')}{R(10, 22, 20, 3, Y2, 'chin')}
        {R(13.5, eyeY, 3, h, DK, 'eyl')}{R(23.5, eyeY, 3, h, DK, 'eyr')}
        {p.eye > 0.5 ? <>{R(14.3, eyeY, 1.1, 1.1, WH, 'hl')}{R(24.3, eyeY, 1.1, 1.1, WH, 'hr')}</> : null}
        {R(11, 19, 3.5, 3.5, BOLT, 'chl')}{R(25.5, 19, 3.5, 3.5, BOLT, 'chr')}{R(18, 7, 4, 3, BOLT, 'bolt1')}{R(19.5, 4, 2.5, 4, BOLT, 'bolt2')}
        {R(19.4, 17, 1.4, 1.2, DK, 'nose')}
        {R(18, 21, 4, mh, DK, 'mouth')}{mh > 2 ? R(19, 21 + mh - 1.2, 2, 1.2, RED, 'tongue') : null}
      </G>
      {/* sparks around the cheeks */}
      {p.sparks > 0.05 ? (
        <G opacity={p.sparks * flick}>
          {R(3, 16, 3, 3, '#FFE066', 'sp1')}{R(5, 19, 4, 2, '#FFFFFF', 'sp2')}{R(34, 15, 3, 3, '#FFE066', 'sp3')}{R(31, 18, 4, 2, '#FFFFFF', 'sp4')}{R(7, 8, 2, 4, '#FFE066', 'sp5')}{R(31, 6, 2, 4, '#FFE066', 'sp6')}
        </G>
      ) : null}
    </G>
  );
}

export function Stage2D({ director }: { director: Director }) {
  const [state, setState] = useState<{ p: PixelPose; t: number; present: boolean }>(() => ({ p: pixelPose(director.frame(Date.now()), 0, false), t: 0, present: false }));
  const blink = useRef({ next: 1.5, until: 0 });
  const [box, setBox] = useState({ w: 0, h: 0 });
  useEffect(() => {
    let raf = 0;
    let last = 0;
    const loop = (ts: number) => {
      raf = requestAnimationFrame(loop);
      if (ts - last < 33) return; // about 30 fps is plenty for pixel art
      last = ts;
      const now = Date.now();
      const t = now / 1000;
      const b = blink.current;
      if (t > b.next) { b.until = t + 0.12; b.next = t + 2 + Math.random() * 3; }
      const f = director.frame(now);
      setState({ p: pixelPose(f, t, t < b.until), t, present: f.present });
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [director]);

  // On a wide window show more of the world to the sides instead of zooming into the middle of it.
  const aspect = box.h > 0 ? box.w / box.h : W / H;
  const vw = Math.max(W, H * aspect);
  const viewBox = `${W / 2 - vw / 2} 0 ${vw} ${H}`;
  return (
    <View style={{ flex: 1, backgroundColor: '#7EC8F2' }} onLayout={(e) => setBox({ w: e.nativeEvent.layout.width, h: e.nativeEvent.layout.height })}>
      <Svg width="100%" height="100%" viewBox={viewBox} preserveAspectRatio="xMidYMax slice">
        <Scene />
        {state.present ? <Critter p={state.p} t={state.t} /> : null}
      </Svg>
    </View>
  );
}
