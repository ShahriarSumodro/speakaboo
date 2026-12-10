import React, { useEffect, useRef, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import Svg, { Path, Rect } from 'react-native-svg';
import { Director, RigFrame } from './performance';
import { pixelPose } from './pixelPose';
import { cowboyPose } from './cowboyPose';
import { BlockLife, BlockScene, GROUND, H, W } from './BlockWorld';
import { PlayLife, PlayScene } from './PlayRoom';
import { Zappo } from './Zappo';
import { Cowboy } from './Cowboy';
import { flattenRects } from './flatten';

/** Who lives in which blocky world. Adding a character is a new line here plus its pose, drawing and scene. */
const WORLDS = {
  zappo: { Scene: BlockScene, Life: BlockLife, background: '#7EC8F2', draw: (f: RigFrame, t: number, blink: boolean) => <Zappo p={pixelPose(f, t, blink)} t={t} ground={GROUND} /> },
  cowboy: { Scene: PlayScene, Life: PlayLife, background: '#F4D9A6', draw: (f: RigFrame, t: number, blink: boolean) => <Cowboy p={cowboyPose(f, t, blink)} t={t} ground={GROUND} /> },
};

const CHARACTER_FRAME_MS = 45; // about 22 pictures a second: smooth for blocks, and the phone keeps up
const SCENE_FRAME_MS = 160; // clouds and trains do not need more than 6 a second

/** Call `tick` every `ms`, in step with the screen's own refresh. */
function useTicker(ms: number, tick: () => void) {
  const latest = useRef(tick);
  latest.current = tick;
  useEffect(() => {
    let raf = 0;
    let last = 0;
    const loop = (ts: number) => {
      raf = requestAnimationFrame(loop);
      if (ts - last < ms - 4) return;
      last = ts;
      latest.current();
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [ms]);
}

function LifeLayer({ Life, viewBox }: { Life: (p: { t: number }) => React.ReactNode; viewBox: string }) {
  const [t, setT] = useState(() => Date.now() / 1000);
  useTicker(SCENE_FRAME_MS, () => setT(Date.now() / 1000));
  return <Layer viewBox={viewBox}>{flattenRects(<Life t={t} />, Rect, Path)}</Layer>;
}

function CharacterLayer({ director, draw, viewBox }: { director: Director; draw: (f: RigFrame, t: number, blink: boolean) => React.ReactNode; viewBox: string }) {
  const blink = useRef({ next: 0, until: 0 });
  const snap = () => {
    const t = Date.now() / 1000;
    const b = blink.current;
    if (t > b.next) { b.until = t + 0.14; b.next = t + 2 + Math.random() * 3; }
    return { frame: director.frame(t * 1000), t, blink: t < b.until };
  };
  const [state, setState] = useState(snap);
  useTicker(CHARACTER_FRAME_MS, () => setState(snap()));
  return <Layer viewBox={viewBox}>{state.frame.present ? flattenRects(draw(state.frame, state.t, state.blink), Rect, Path) : null}</Layer>;
}

/** Each layer is its own picture, so redrawing the character does not redraw the room behind it. */
function Layer({ viewBox, children }: { viewBox: string; children: React.ReactNode }) {
  return (
    <View style={StyleSheet.absoluteFill} pointerEvents="none">
      <Svg width="100%" height="100%" viewBox={viewBox} preserveAspectRatio="xMidYMax slice">{children}</Svg>
    </View>
  );
}

/**
 * A 2D, blocky world with an ORIGINAL pixel-art character. Drawn with SVG so it is crisp on every screen. It plays the
 * server timeline (mouth and lip shapes from the voice, feelings, gestures, walking in), so it also syncs with a display.
 */
export function Stage2D({ director, world }: { director: Director; world: keyof typeof WORLDS }) {
  const { Scene, Life, background, draw } = WORLDS[world];
  const [box, setBox] = useState({ w: 0, h: 0 });
  // On a wide window show more of the world to the sides instead of zooming into the middle of it.
  const aspect = box.h > 0 ? box.w / box.h : W / H;
  const vw = Math.max(W, H * aspect);
  const viewBox = `${W / 2 - vw / 2} 0 ${vw} ${H}`;
  return (
    <View style={{ flex: 1, backgroundColor: background, overflow: 'hidden' }} onLayout={(e) => setBox({ w: e.nativeEvent.layout.width, h: e.nativeEvent.layout.height })}>
      <Layer viewBox={viewBox}><Scene /></Layer>
      <LifeLayer Life={Life} viewBox={viewBox} />
      <CharacterLayer director={director} draw={draw} viewBox={viewBox} />
    </View>
  );
}
