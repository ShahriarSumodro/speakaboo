import React, { useEffect, useRef, useState } from 'react';
import { View } from 'react-native';
import Svg from 'react-native-svg';
import { Director, RigFrame } from './performance';
import { pixelPose } from './pixelPose';
import { cowboyPose } from './cowboyPose';
import { BlockLife, BlockScene, GROUND, H, W } from './BlockWorld';
import { PlayLife, PlayScene } from './PlayRoom';
import { Zappo } from './Zappo';
import { Cowboy } from './Cowboy';

/** Who lives in which blocky world. Adding a character is a new line here plus its pose, drawing and scene. */
const WORLDS = {
  zappo: { Scene: BlockScene, Life: BlockLife, background: '#7EC8F2', draw: (f: RigFrame, t: number, blink: boolean) => <Zappo p={pixelPose(f, t, blink)} t={t} ground={GROUND} /> },
  cowboy: { Scene: PlayScene, Life: PlayLife, background: '#F4D9A6', draw: (f: RigFrame, t: number, blink: boolean) => <Cowboy p={cowboyPose(f, t, blink)} t={t} ground={GROUND} /> },
};

/**
 * A 2D, blocky world with an ORIGINAL pixel-art character. Drawn with SVG rectangles so it is crisp on every screen.
 * It plays the server timeline (mouth and lip shapes from the voice, feelings, gestures, walking in), so it also syncs
 * with a display.
 */
export function Stage2D({ director, world }: { director: Director; world: keyof typeof WORLDS }) {
  const { Scene, Life, background, draw } = WORLDS[world];
  const snap = (t: number, blink: boolean) => ({ frame: director.frame(t * 1000), t, blink });
  const [state, setState] = useState(() => snap(Date.now() / 1000, false));
  const blink = useRef({ next: 1.5, until: 0 });
  const [box, setBox] = useState({ w: 0, h: 0 });
  useEffect(() => {
    let raf = 0;
    let last = 0;
    const loop = (ts: number) => {
      raf = requestAnimationFrame(loop);
      if (ts - last < 33) return; // about 30 fps is plenty for pixel art
      last = ts;
      const t = Date.now() / 1000;
      const b = blink.current;
      if (t > b.next) { b.until = t + 0.12; b.next = t + 2 + Math.random() * 3; }
      setState(snap(t, t < b.until));
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [director]); // eslint-disable-line react-hooks/exhaustive-deps

  // On a wide window show more of the world to the sides instead of zooming into the middle of it.
  const aspect = box.h > 0 ? box.w / box.h : W / H;
  const vw = Math.max(W, H * aspect);
  const viewBox = `${W / 2 - vw / 2} 0 ${vw} ${H}`;
  return (
    <View style={{ flex: 1, backgroundColor: background }} onLayout={(e) => setBox({ w: e.nativeEvent.layout.width, h: e.nativeEvent.layout.height })}>
      <Svg width="100%" height="100%" viewBox={viewBox} preserveAspectRatio="xMidYMax slice">
        <Scene />
        <Life t={state.t} />
        {state.frame.present ? draw(state.frame, state.t, state.blink) : null}
      </Svg>
    </View>
  );
}
