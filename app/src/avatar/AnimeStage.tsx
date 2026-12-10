import React, { useEffect, useRef, useState } from 'react';
import { View } from 'react-native';
import Svg, { Ellipse, G } from 'react-native-svg';
import { Director } from './performance';
import { animePose, AnimePose, Hand } from './animePose';
import { approach, restPose } from './pose';
import { AnimeArm, AnimeCollar, AnimeTorso } from './AnimeBody';
import { AnimeHead } from './AnimeHead';
import { AnimeRoom, AnimeRoomLife } from './AnimeRoom';

/**
 * Dr. Theo drawn anime-style: layered line art with cel shading that tilts and turns with depth, hands that reach where
 * the gesture needs them, and springy movement (a little overshoot, hair that follows). Same server timeline as before.
 */
const W = 400, H = 640;

/** A damped spring: moves toward the target with a touch of overshoot, which is what makes drawn motion feel alive. */
class Spring {
  v = 0;
  constructor(public x: number, private stiffness = 150, private damping = 19) {}
  to(target: number, dt: number) {
    this.v += (this.stiffness * (target - this.x) - this.damping * this.v) * dt;
    this.x += this.v * dt;
    return this.x;
  }
}

interface Frame { p: AnimePose; t: number; present: boolean; feel: string; level: number; sway: number; breath: number }

function useAnimation(director: Director) {
  const rig = useRef<{ face: ReturnType<typeof restPose>; s: Spring[]; blink: { next: number; until: number }; last: number } | null>(null);
  const make = (): Frame => {
    const now = Date.now(), t = now / 1000;
    const frame = director.frame(now);
    const target = animePose(frame, t);
    if (!rig.current) {
      const values = [target.yaw, target.pitch, target.roll, target.left.x, target.left.y, target.left.angle, target.right.x, target.right.y, target.right.angle, target.y, target.shoulders, target.lean, 0];
      rig.current = { face: restPose(), s: values.map((v, i) => new Spring(v, i === 12 ? 60 : i < 3 ? 110 : 170, i === 12 ? 4 : i < 3 ? 17 : 21)), blink: { next: t + 1.5, until: 0 }, last: t };
    }
    const r = rig.current;
    const dt = Math.min(0.05, Math.max(0.001, t - r.last));
    r.last = t;
    if (t > r.blink.next) { r.blink.until = t + 0.12; r.blink.next = t + (Math.random() < 0.18 ? 0.26 : 2 + Math.random() * 3.4); }
    target.face.blink = Math.max(target.face.blink, t < r.blink.until ? 1 : 0);
    const face = approach(r.face, target.face, dt);
    const s = r.s;
    // two small steps per frame keep the springs stable on slow phones
    const go = (i: number, v: number) => { s[i].to(v, dt / 2); return s[i].to(v, dt / 2); };
    const yaw = go(0, target.yaw), pitch = go(1, target.pitch), roll = go(2, target.roll);
    const left: Hand = { shape: target.left.shape, x: go(3, target.left.x), y: go(4, target.left.y), angle: go(5, target.left.angle) };
    const right: Hand = { shape: target.right.shape, x: go(6, target.right.x), y: go(7, target.right.y), angle: go(8, target.right.angle) };
    const y = go(9, target.y), shoulders = go(10, target.shoulders), lean = go(11, target.lean);
    const sway = go(12, -yaw * 30 - roll * 40 + Math.sin(t * 1.9) * 3);
    return {
      p: { ...target, face, yaw, pitch, roll, left, right, y, shoulders, lean },
      t, present: frame.present, feel: frame.emotion?.name ?? 'neutral', level: frame.emotion?.level ?? 0, sway, breath: Math.sin(t * 1.7),
    };
  };
  const [state, setState] = useState<Frame>(make);
  useEffect(() => {
    let raf = 0, last = 0;
    rig.current = null;
    const loop = (ts: number) => {
      raf = requestAnimationFrame(loop);
      if (ts - last < 32) return; // about 30 fps
      last = ts;
      setState(make());
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [director]); // eslint-disable-line react-hooks/exhaustive-deps
  return state;
}

export function AnimeStage({ director }: { director: Director }) {
  const { p, t, present, feel, level, sway, breath } = useAnimation(director);
  const [box, setBox] = useState({ w: 0, h: 0 });
  // frame him from the head to the waist; on wide screens show more of the room instead of zooming
  const aspect = box.h > 0 ? box.w / box.h : W / H;
  const top = 40, height = 510;
  const width = Math.max(330, height * aspect);
  const shoulderY = 312 - p.shoulders * 260 - breath * 1.6;
  const lift = shoulderY - 312;
  const scale = 1 + p.lean * 0.22;
  const roll = (-p.roll * 180) / Math.PI;
  return (
    <View style={{ flex: 1, backgroundColor: '#E3C59C', overflow: 'hidden' }} onLayout={(e) => setBox({ w: e.nativeEvent.layout.width, h: e.nativeEvent.layout.height })}>
      <Svg width="100%" height="100%" viewBox={`${W / 2 - width / 2} ${top} ${width} ${height}`} preserveAspectRatio="xMidYMin slice">
        <AnimeRoom />
        <AnimeRoomLife t={t} />
        {present ? (
          <G transform={`translate(${p.x.toFixed(1)} ${p.y.toFixed(1)})`}>
            <Ellipse cx={206} cy={380} rx={118} ry={190} fill="#6E3A20" opacity={0.08} />
            <G transform={`translate(200 640) scale(${scale.toFixed(3)}) translate(-200 -640)`}>
              <G transform={`translate(0 ${(lift * 0.35).toFixed(1)})`}><AnimeTorso /></G>
              <G transform={`translate(0 ${lift.toFixed(1)})`}><AnimeCollar /></G>
              <G transform={`translate(${(200 + p.yaw * 10).toFixed(1)} ${(204 + lift * 0.7 + p.pitch * 12 + breath * 0.8).toFixed(1)}) rotate(${roll.toFixed(2)} 0 62)`}>
                <AnimeHead p={p} t={t} feel={feel} level={level} sway={sway} />
              </G>
              <AnimeArm side={-1} hand={p.left} shoulderY={shoulderY + 12} />
              <AnimeArm side={1} hand={p.right} shoulderY={shoulderY + 12} />
            </G>
          </G>
        ) : null}
      </Svg>
    </View>
  );
}
