import React, { useEffect, useRef, useState } from 'react';
import { View } from 'react-native';
import Svg from 'react-native-svg';
import { Director } from './performance';
import { PixelPose, pixelPose } from './pixelPose';
import { BlockLife, BlockScene, GROUND, H, W } from './BlockWorld';
import { Zappo } from './Zappo';

/**
 * A 2D, blocky "voxel world" with an ORIGINAL pixel-art electric critter, Zappo. Drawn with SVG rectangles so it is
 * crisp on every screen. It plays the same server timeline as the 3D character (mouth and lip shapes from the voice,
 * feelings, gestures, hop-in), so it also syncs with a display.
 */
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
        <BlockScene />
        <BlockLife t={state.t} />
        {state.present ? <Zappo p={state.p} t={state.t} ground={GROUND} /> : null}
      </Svg>
    </View>
  );
}
