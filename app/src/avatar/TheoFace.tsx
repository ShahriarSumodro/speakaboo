import React, { useMemo, useRef } from 'react';
import * as THREE from 'three';
import { useFrame } from './r3f';
import { browOutline, mouthOutline, Point } from './face';
import type { Pose } from './pose';
import { Ribbon, setRibbon, useRibbon } from './Ribbon';
import type { Mats } from './theoMaterials';

const MOUTH_Y = 0.021, MOUTH_UNIT = 0.026, MOUTH_Z = 0.1065, N = 14;
const BROW_Y = 0.128, BROW_UNIT = 0.0235;

/** Wrap flat face points onto the curve of the head. */
const onMouth = (pts: Point[], dz = 0): [number, number, number][] =>
  pts.map(([x, y]) => { const X = x * MOUTH_UNIT, Y = MOUTH_Y + y * MOUTH_UNIT; return [X, Y, MOUTH_Z + dz - 11 * X * X]; });
const mid = (a: Point[], b: Point[], k: number): Point[] => a.map(([x, y], i) => [x, y + (b[i][1] - y) * k]);

function Mouth({ pose, mats }: { pose: React.MutableRefObject<Pose>; mats: Mats }) {
  const upper = useRibbon(3, N + 1), lower = useRibbon(3, N + 1), cavity = useRibbon(2, N + 1), teethTop = useRibbon(2, N + 1), teethLow = useRibbon(2, N + 1), tongue = useRibbon(3, N + 1);
  const teethA = useRef<THREE.Group>(null), teethB = useRef<THREE.Group>(null), tongueG = useRef<THREE.Group>(null);
  useFrame(() => {
    const p = pose.current;
    const o = mouthOutline({ open: p.open, corner: p.corner, wide: p.wide, round: p.round, press: p.press, bite: p.bite }, N);
    setRibbon(upper, [onMouth(o.outerTop), onMouth(mid(o.outerTop, o.innerTop, 0.5), 0.0038), onMouth(o.innerTop, 0.0004)]);
    setRibbon(lower, [onMouth(o.innerBottom, 0.0004), onMouth(mid(o.innerBottom, o.outerBottom, 0.5), 0.0045), onMouth(o.outerBottom)]);
    setRibbon(cavity, [onMouth(o.innerTop, -0.0022), onMouth(o.innerBottom, -0.0022)]);
    const showTeeth = Math.min(o.gap, 0.3) * p.teeth + 0.12 * p.bite;
    const edge = (pts: Point[], by: number): Point[] => pts.map(([x, y]) => [x * 0.86, y + by * Math.max(0, 1 - (x / o.width) ** 4)]);
    setRibbon(teethTop, [onMouth(edge(o.innerTop, 0.01), -0.0012), onMouth(edge(o.innerTop, -showTeeth), -0.0012)]);
    setRibbon(teethLow, [onMouth(edge(o.innerBottom, showTeeth * 0.55), -0.0014), onMouth(edge(o.innerBottom, -0.01), -0.0014)]);
    const rise = o.gap * (0.28 + 0.55 * p.tongue);
    const tip = o.innerBottom.map(([x, y]) => [x * 0.62, y + rise * Math.max(0, 1 - (x / (o.width * 0.9)) ** 2)] as Point);
    const base = o.innerBottom.map(([x, y]) => [x * 0.62, y] as Point);
    setRibbon(tongue, [onMouth(tip, -0.0019), onMouth(mid(tip, base, 0.5), -0.001), onMouth(base, -0.0019)]);
    if (teethA.current) teethA.current.visible = showTeeth > 0.03;
    if (teethB.current) teethB.current.visible = o.gap > 0.3 && p.teeth > 0.3;
    if (tongueG.current) tongueG.current.visible = o.gap > 0.12;
  });
  return (
    <group>
      <Ribbon geometry={cavity} material={mats.mouth} />
      <group ref={tongueG}><Ribbon geometry={tongue} material={mats.tongue} /></group>
      <group ref={teethA}><Ribbon geometry={teethTop} material={mats.teeth} /></group>
      <group ref={teethB}><Ribbon geometry={teethLow} material={mats.teeth} /></group>
      <Ribbon geometry={upper} material={mats.lipTop} />
      <Ribbon geometry={lower} material={mats.lip} />
    </group>
  );
}

function Brow({ side, pose, mats }: { side: 1 | -1; pose: React.MutableRefObject<Pose>; mats: Mats }) {
  const g = useRibbon(3, 9);
  useFrame(() => {
    const p = pose.current;
    // gestures still tilt the brows a little through browTilt
    const [top, bottom] = browOutline({ lift: p.brow, inner: p.browInner - 0.3 * p.browTilt, outer: p.browOuter + 0.4 * p.browTilt, pinch: p.browPinch });
    const wrap = (pts: Point[], dz: number): [number, number, number][] => pts.map(([x, y]) => {
      const X = side * (0.014 + x * BROW_UNIT);
      return [X, BROW_Y + (y - 0.25) * BROW_UNIT * 0.72, 0.109 + dz - 7.5 * X * X];
    });
    setRibbon(g, [wrap(top, 0), wrap(mid(top, bottom, 0.5), 0.0035), wrap(bottom, 0)]);
  });
  return <Ribbon geometry={g} material={mats.brow} />;
}

function Eye({ side, pose, mats, blink }: { side: 1 | -1; pose: React.MutableRefObject<Pose>; mats: Mats; blink: React.MutableRefObject<number> }) {
  const ball = useRef<THREE.Group>(null), top = useRef<THREE.Group>(null), low = useRef<THREE.Group>(null), pupil = useRef<THREE.Mesh>(null);
  const tear = useRef<THREE.Mesh>(null);
  useFrame(() => {
    const p = pose.current;
    const b = blink.current;
    ball.current?.rotation.set(-p.eyeY * 0.45, p.eyeX * 0.5, 0);
    pupil.current?.scale.set(1 + 0.55 * p.pupil, 1 + 0.55 * p.pupil, 0.3);
    if (top.current) {
      const open = -0.88 + 0.62 * p.lidTop;
      top.current.rotation.x = open + (Math.PI / 2 - 0.05 - open) * b;
      top.current.rotation.z = side * (-0.28 * Math.max(0, -p.browInner) + 0.2 * Math.max(0, p.browInner)) * (1 - b);
    }
    if (low.current) low.current.rotation.x = 0.98 - 0.62 * p.lidLow - 0.7 * b;
    if (tear.current) {
      const t = (Date.now() / 1000 / 2.6 + (side > 0 ? 0 : 0.55)) % 1;
      tear.current.visible = p.tears > 0.3;
      tear.current.position.set(side * 0.008, -0.012 - 0.055 * t * t, 0.017 - 0.006 * t);
      const s = Math.min(1, p.tears) * (1 - 0.4 * t);
      tear.current.scale.set(s, s * 1.5, s * 0.7);
    }
  });
  return (
    <group position={[side * 0.039, 0.088, 0.092]}>
      <group ref={ball}>
        <mesh material={mats.white} scale={[1.04, 0.84, 0.72]}><sphereGeometry args={[0.0165, 22, 16]} /></mesh>
        <mesh material={mats.irisRim} position={[0, 0, 0.0108]} scale={[1, 1, 0.3]}><sphereGeometry args={[0.0089, 18, 12]} /></mesh>
        <mesh material={mats.iris} position={[0, 0, 0.0116]} scale={[1, 1, 0.3]}><sphereGeometry args={[0.0074, 18, 12]} /></mesh>
        <mesh ref={pupil} material={mats.pupil} position={[0, 0, 0.0133]} scale={[1, 1, 0.3]}><sphereGeometry args={[0.0037, 14, 10]} /></mesh>
        <mesh material={mats.glint} position={[0.0029, 0.0031, 0.0148]}><sphereGeometry args={[0.0017, 8, 8]} /></mesh>
        <mesh material={mats.glint} position={[-0.0027, -0.0025, 0.0146]}><sphereGeometry args={[0.0008, 6, 6]} /></mesh>
      </group>
      <group ref={top}>
        <mesh material={mats.skin} scale={[1.07, 0.93, 0.8]}><sphereGeometry args={[0.0178, 22, 10, 0, Math.PI * 2, 0, Math.PI / 2]} /></mesh>
        {/* lashes along the edge of the lid */}
        <mesh material={mats.brow} rotation={[Math.PI / 2, 0, 0]} scale={[1.07, 0.8, 0.93]}><torusGeometry args={[0.0178, 0.00085, 6, 24, Math.PI]} /></mesh>
      </group>
      <group ref={low}>
        <mesh material={mats.skin} scale={[1.06, 0.9, 0.79]}><sphereGeometry args={[0.0177, 22, 8, 0, Math.PI * 2, Math.PI / 2, Math.PI / 2]} /></mesh>
      </group>
      <mesh ref={tear} material={mats.tear} visible={false}><sphereGeometry args={[0.0042, 10, 8]} /></mesh>
    </group>
  );
}

export function TheoFace({ pose, blink, mats }: { pose: React.MutableRefObject<Pose>; blink: React.MutableRefObject<number>; mats: Mats }) {
  const blush = useMemo(() => new THREE.MeshBasicMaterial({ color: '#E0605A', transparent: true, opacity: 0, depthWrite: false }), []);
  const sweat = useRef<THREE.Mesh>(null);
  const nostrils = useRef<THREE.Group>(null);
  useFrame(() => {
    const p = pose.current;
    blush.opacity = 0.34 * Math.max(0, p.blush);
    const scared = p.browInner > 0.35 && p.pupil < -0.12;
    if (sweat.current) {
      sweat.current.visible = scared;
      sweat.current.position.y = 0.14 - 0.04 * ((Date.now() / 1800) % 1);
    }
    nostrils.current?.scale.set(1 + 0.18 * p.browPinch + 0.08 * p.wide, 1, 1);
  });
  return (
    <group>
      <Eye side={1} pose={pose} blink={blink} mats={mats} />
      <Eye side={-1} pose={pose} blink={blink} mats={mats} />
      <Brow side={1} pose={pose} mats={mats} />
      <Brow side={-1} pose={pose} mats={mats} />
      {/* nose: bridge, tip, nostrils */}
      <mesh material={mats.skin} position={[0, 0.07, 0.102]} scale={[0.5, 1.9, 0.75]} rotation={[-0.22, 0, 0]}><sphereGeometry args={[0.0135, 16, 12]} /></mesh>
      <mesh material={mats.skinShade} position={[0, 0.049, 0.114]} scale={[1, 0.85, 0.95]}><sphereGeometry args={[0.0108, 16, 12]} /></mesh>
      <group ref={nostrils} position={[0, 0.046, 0.108]}>
        {[1, -1].map((s) => <mesh key={s} material={mats.skin} position={[s * 0.0095, 0, 0]}><sphereGeometry args={[0.0066, 12, 10]} /></mesh>)}
      </group>
      <Mouth pose={pose} mats={mats} />
      {/* cheeks that colour when happy, embarrassed or cross */}
      {[1, -1].map((s) => (
        <mesh key={s} material={blush} position={[s * 0.058, 0.048, 0.0915]} rotation={[0.1, s * 0.55, 0]} scale={[1.25, 0.8, 1]}><circleGeometry args={[0.016, 20]} /></mesh>
      ))}
      <mesh ref={sweat} material={mats.tear} position={[0.074, 0.14, 0.082]} scale={[0.8, 1.35, 0.6]} visible={false}><sphereGeometry args={[0.0062, 10, 8]} /></mesh>
    </group>
  );
}
