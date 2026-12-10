import React, { useMemo, useRef } from 'react';
import * as THREE from 'three';
import { useFrame } from './r3f';
import { Director } from './performance';
import { approach, restPose, targetPose, Arm } from './pose';
import { calmFeeling, blendFeeling, feelingOf } from './emotion';
import { TheoFace } from './TheoFace';
import { Mats, useMaterials } from './theoMaterials';

/**
 * Dr. Theo, an ORIGINAL character: a warm, nerdy museum scientist in a shirt, tie, sweater vest and round glasses.
 * Built from shaped geometry (so he runs on any phone with no model file): a tapered head, eyes with two lids, lips,
 * teeth and tongue that change shape, brows that bend, a jointed body down to the knees and hands with two-part fingers.
 * The pose maths (pose.ts) is separate, so a modelled glTF could replace the meshes later.
 */

/** A head with a real taper: cheekbones, jaw and chin, not a ball. */
function headGeometry() {
  const g = new THREE.SphereGeometry(0.108, 56, 44);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    let x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const yn = y / 0.108;
    if (yn < 0) {
      const k = 1 + 0.22 * yn; // a softer taper toward the chin
      x *= k;
      z *= 0.92 + 0.08 * k;
      if (z > 0) z += 0.008 * -yn; // chin forward
    } else {
      y *= 1.02;
    }
    if (z > 0 && yn > -0.35 && yn < 0.2) x *= 1.05; // cheekbones
    p.setXYZ(i, x * 0.95, y, z);
  }
  g.computeVertexNormals();
  return g;
}

/** A body part turned on a lathe from [radius, height] pairs, then flattened front to back. */
const lathe = (profile: [number, number][], depth: number) => {
  const g = new THREE.LatheGeometry(profile.map(([r, y]) => new THREE.Vector2(r, y)), 36);
  g.scale(1, 1, depth);
  g.computeVertexNormals();
  return g;
};

const triangle = (pts: [number, number][]) => new THREE.ShapeGeometry(new THREE.Shape(pts.map(([x, y]) => new THREE.Vector2(x, y))));

function Finger({ x, length, base, mid, mats, radius }: { x: number; length: number; radius: number; base: (g: THREE.Group | null) => void; mid: (g: THREE.Group | null) => void; mats: Mats }) {
  const half = length / 2;
  return (
    <group position={[x, -0.027, 0.003]} ref={base}>
      <mesh material={mats.skin} position={[0, -half / 2, 0]}><capsuleGeometry args={[radius, half, 4, 8]} /></mesh>
      <group position={[0, -half - 0.001, 0]} ref={mid}>
        <mesh material={mats.skin} position={[0, -half / 2, 0]}><capsuleGeometry args={[radius * 0.9, half * 0.8, 4, 8]} /></mesh>
      </group>
    </group>
  );
}

function Hand({ side, arm, mats }: { side: 1 | -1; arm: React.MutableRefObject<Arm>; mats: Mats }) {
  const base = useRef<(THREE.Group | null)[]>([]);
  const mid = useRef<(THREE.Group | null)[]>([]);
  const thumb = useRef<THREE.Group>(null);
  useFrame(() => {
    const a = arm.current;
    base.current.forEach((f, i) => {
      if (!f) return;
      const curl = a.curl * (1 - (i === 0 ? a.point : 0));
      f.rotation.x = -(0.08 + 1.05 * curl + 0.03 * i);
      f.rotation.z = (i - 1.5) * 0.05 * side * (1 - curl);
      const m = mid.current[i];
      if (m) m.rotation.x = -(0.1 + 1.15 * curl);
    });
    if (thumb.current) thumb.current.rotation.z = side * (0.55 - 0.45 * a.curl);
  });
  const xs = [-0.021, -0.007, 0.007, 0.021];
  const len = [0.04, 0.046, 0.043, 0.034];
  return (
    <group position={[0, -0.025, 0]}>
      <mesh material={mats.skin} scale={[1.05, 1.08, 0.52]}><sphereGeometry args={[0.032, 18, 14]} /></mesh>
      {xs.map((x, i) => (
        <Finger key={i} x={x * side * -1} length={len[i]} radius={i === 3 ? 0.0068 : 0.0075} mats={mats} base={(r) => { base.current[i] = r; }} mid={(r) => { mid.current[i] = r; }} />
      ))}
      <group position={[side * 0.026, -0.004, 0.004]} rotation={[0, 0, side * 0.5]} ref={thumb}>
        <mesh material={mats.skin} position={[0, -0.012, 0.003]}><capsuleGeometry args={[0.0092, 0.022, 4, 8]} /></mesh>
        <mesh material={mats.skin} position={[0, -0.032, 0.005]}><capsuleGeometry args={[0.0078, 0.016, 4, 8]} /></mesh>
      </group>
    </group>
  );
}

function Limb({ side, armRef, mats, upper }: { side: 1 | -1; armRef: React.MutableRefObject<Arm>; mats: Mats; upper: React.RefObject<THREE.Group | null> }) {
  const elbow = useRef<THREE.Group>(null);
  const wrist = useRef<THREE.Group>(null);
  useFrame(() => {
    const a = armRef.current;
    if (elbow.current) elbow.current.rotation.x = a.ex;
    if (wrist.current) wrist.current.rotation.set(0.1 * (1 - a.curl), side * -0.35 * Math.min(1, -a.ex), 0);
  });
  return (
    <group ref={upper} position={[side * 0.192, 1.425, 0]}>
      <mesh material={mats.vest} position={[side * -0.012, -0.004, 0]} scale={[1, 0.95, 0.95]}><sphereGeometry args={[0.052, 18, 14]} /></mesh>
      <mesh material={mats.shirt} position={[0, -0.14, 0]}><capsuleGeometry args={[0.047, 0.21, 8, 16]} /></mesh>
      <group position={[0, -0.29, 0]} ref={elbow}>
        <mesh material={mats.shirt}><sphereGeometry args={[0.043, 14, 12]} /></mesh>
        <mesh material={mats.shirt} position={[0, -0.12, 0]}><capsuleGeometry args={[0.04, 0.19, 8, 16]} /></mesh>
        {/* cuff, button */}
        <mesh material={mats.shirt} position={[0, -0.235, 0]}><cylinderGeometry args={[0.043, 0.042, 0.035, 18]} /></mesh>
        <mesh material={mats.metal} position={[side * 0.042, -0.235, 0.008]}><sphereGeometry args={[0.005, 8, 8]} /></mesh>
        <mesh material={mats.skin} position={[0, -0.262, 0]}><cylinderGeometry args={[0.029, 0.031, 0.026, 14]} /></mesh>
        {side === 1 ? (
          <group position={[0, -0.26, 0]}>
            <mesh material={mats.belt}><cylinderGeometry args={[0.033, 0.034, 0.018, 18]} /></mesh>
            <mesh material={mats.metal} position={[0, 0, 0.034]} rotation={[Math.PI / 2, 0, 0]}><cylinderGeometry args={[0.014, 0.014, 0.008, 18]} /></mesh>
            <mesh material={mats.white} position={[0, 0, 0.039]} rotation={[Math.PI / 2, 0, 0]}><cylinderGeometry args={[0.011, 0.011, 0.002, 18]} /></mesh>
          </group>
        ) : null}
        <group position={[0, -0.272, 0]} ref={wrist}>
          <Hand side={side} arm={armRef} mats={mats} />
        </group>
      </group>
    </group>
  );
}

function Leg({ side, mats, refThigh, refKnee }: { side: 1 | -1; mats: Mats; refThigh: React.RefObject<THREE.Group | null>; refKnee: React.RefObject<THREE.Group | null> }) {
  return (
    <group ref={refThigh} position={[side * 0.092, 0.93, 0]}>
      <mesh material={mats.trousers} position={[0, -0.21, 0]}><cylinderGeometry args={[0.083, 0.064, 0.44, 20]} /></mesh>
      <group ref={refKnee} position={[0, -0.43, 0]}>
        <mesh material={mats.trousers}><sphereGeometry args={[0.064, 16, 12]} /></mesh>
        <mesh material={mats.trousers} position={[0, -0.19, 0]}><cylinderGeometry args={[0.063, 0.052, 0.38, 20]} /></mesh>
        <mesh material={mats.sock} position={[0, -0.39, 0]}><cylinderGeometry args={[0.04, 0.04, 0.05, 14]} /></mesh>
        <mesh material={mats.shoe} position={[0, -0.43, 0.04]} scale={[1, 0.68, 1.7]}><sphereGeometry args={[0.07, 20, 14]} /></mesh>
        <mesh material={mats.sole} position={[0, -0.468, 0.04]} scale={[1, 1, 1.7]}><cylinderGeometry args={[0.068, 0.07, 0.018, 20]} /></mesh>
        {[0.075, 0.095].map((z) => <mesh key={z} material={mats.sole} position={[0, -0.388, z]} scale={[1, 0.5, 0.5]}><boxGeometry args={[0.055, 0.008, 0.012]} /></mesh>)}
      </group>
    </group>
  );
}

function Torso({ mats }: { mats: Mats }) {
  const shirt = useMemo(() => lathe([[0.0, 0.93], [0.15, 0.95], [0.14, 1.06], [0.158, 1.2], [0.186, 1.34], [0.196, 1.42], [0.15, 1.475], [0.062, 1.5], [0, 1.5]], 0.66), []);
  const vest = useMemo(() => lathe([[0.158, 0.975], [0.15, 1.06], [0.168, 1.2], [0.193, 1.33], [0.204, 1.415], [0.178, 1.458], [0.12, 1.49], [0.07, 1.503]], 0.7), []);
  const vee = useMemo(() => triangle([[-0.062, 0.2], [0.062, 0.2], [0, 0]]), []);
  const collar = useMemo(() => triangle([[0, 0], [0.056, -0.012], [0.026, -0.052]]), []);
  const blade = useMemo(() => triangle([[-0.012, 0], [0.012, 0], [0.025, -0.14], [0, -0.17], [-0.025, -0.14]]), []);
  return (
    <group>
      <mesh geometry={shirt} material={mats.shirt} />
      <mesh geometry={vest} material={mats.vest} />
      {/* ribbed hem */}
      <mesh material={mats.vestDark} position={[0, 0.99, 0]} scale={[1, 1, 0.7]}><cylinderGeometry args={[0.161, 0.163, 0.04, 36, 1, true]} /></mesh>
      {/* the V of the sweater, shirt and tie showing through */}
      <group position={[0, 1.292, 0.153]} rotation={[-0.06, 0, 0]}>
        <mesh geometry={vee} material={mats.shirt} />
        {[1, -1].map((s) => (
          <mesh key={s} material={mats.vestDark} position={[s * 0.034, 0.1, 0.002]} rotation={[0, 0, s * -0.3]}><boxGeometry args={[0.013, 0.21, 0.005]} /></mesh>
        ))}
        <mesh geometry={blade} material={mats.tie} position={[0, 0.178, 0.004]} />
        <mesh material={mats.tie} position={[0, 0.188, 0.008]} scale={[1, 0.9, 0.6]}><sphereGeometry args={[0.019, 12, 10]} /></mesh>
        {[0.14, 0.1, 0.06].map((y, i) => <mesh key={y} material={mats.tieDot} position={[i % 2 ? 0.006 : -0.005, y, 0.006]}><circleGeometry args={[0.0038, 10]} /></mesh>)}
      </group>
      {/* buttons */}
      {[1.25, 1.17, 1.09].map((y) => <mesh key={y} material={mats.vestDark} position={[0, y, 0.131 - (1.25 - y) * 0.12]}><sphereGeometry args={[0.0085, 10, 8]} /></mesh>)}
      {/* breast pocket with two pens */}
      <mesh material={mats.vestDark} position={[0.082, 1.29, 0.131]} rotation={[0, 0.42, 0]}><boxGeometry args={[0.062, 0.006, 0.006]} /></mesh>
      {[['#2F5FB0', 0.07], ['#C0392B', 0.09]].map(([colour, x]) => (
        <mesh key={x} position={[x as number, 1.308, 0.132 - ((x as number) - 0.07) * 0.4]}><capsuleGeometry args={[0.0042, 0.028, 4, 8]} /><meshStandardMaterial color={colour as string} roughness={0.35} /></mesh>
      ))}
      {/* collar and neck */}
      <mesh material={mats.skin} position={[0, 1.525, 0]}><cylinderGeometry args={[0.045, 0.053, 0.12, 20]} /></mesh>
      <mesh material={mats.shirt} position={[0, 1.498, 0.003]} scale={[1, 1, 0.95]}><cylinderGeometry args={[0.054, 0.064, 0.035, 24, 1, true]} /></mesh>
      {[1, -1].map((s) => <mesh key={s} geometry={collar} material={mats.shirt} position={[s * 0.003, 1.515, 0.108]} rotation={[-0.45, s * 0.3, 0]} scale={[s, 1, 1]}><meshStandardMaterial color="#E4EEF7" roughness={0.85} side={THREE.DoubleSide} /></mesh>)}
      {/* hips, belt and buckle */}
      <mesh material={mats.trousers} position={[0, 0.935, 0]} scale={[1.08, 0.62, 0.72]}><sphereGeometry args={[0.158, 24, 16]} /></mesh>
      <mesh material={mats.belt} position={[0, 0.965, 0]} scale={[1, 1, 0.69]}><cylinderGeometry args={[0.157, 0.157, 0.028, 36, 1, true]} /></mesh>
      <mesh material={mats.metal} position={[0, 0.965, 0.111]}><boxGeometry args={[0.036, 0.026, 0.008]} /></mesh>
    </group>
  );
}

/** Hair as one wavy, swept surface (lifted into a small quiff at the front), not separate balls. */
function hairGeometry() {
  const g = new THREE.SphereGeometry(0.113, 72, 30, 0, Math.PI * 2, 0, Math.PI * 0.46);
  const p = g.attributes.position;
  const v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i);
    const around = Math.atan2(v.x, v.z), down = Math.acos(Math.max(-1, Math.min(1, v.y / 0.113)));
    const strands = 0.022 * Math.sin(around * 11 + down * 7) + 0.012 * Math.sin(around * 23 - down * 11);
    const quiff = Math.exp(-((around - 0.25) ** 2) / 0.5) * Math.exp(-((down - 0.9) ** 2) / 0.18);
    v.multiplyScalar(1.015 + strands * Math.min(1, down * 2) + 0.1 * quiff);
    v.y += 0.012 * quiff;
    p.setXYZ(i, v.x * 0.97, v.y, v.z);
  }
  g.computeVertexNormals();
  return g;
}

function Hair({ mats }: { mats: Mats }) {
  const top = useMemo(hairGeometry, []);
  return (
    <group>
      <mesh geometry={top} material={mats.hair} position={[0, 0.09, -0.01]} rotation={[-0.47, 0, 0]} />
      <mesh material={mats.hair} position={[0, 0.08, -0.03]} scale={[0.98, 0.96, 0.87]}><sphereGeometry args={[0.108, 28, 20, 0, Math.PI * 2, 0, Math.PI * 0.63]} /></mesh>
      {[1, -1].map((s) => <mesh key={s} material={mats.hair} position={[s * 0.097, 0.087, 0.018]} scale={[0.42, 1.65, 0.8]}><sphereGeometry args={[0.02, 10, 10]} /></mesh>)}
    </group>
  );
}

function Glasses({ mats }: { mats: Mats }) {
  return (
    <group>
      {[1, -1].map((s) => (
        <group key={s} position={[s * 0.0405, 0.0855, 0.1165]}>
          <mesh material={mats.frame}><torusGeometry args={[0.0275, 0.0026, 10, 36]} /></mesh>
          <mesh material={mats.lens} position={[0, 0, 0.001]}><circleGeometry args={[0.0275, 28]} /></mesh>
          {/* arm of the glasses going back to the ear */}
          <mesh material={mats.frame} position={[s * 0.046, 0.003, -0.012]} rotation={[0, s * 0.75, 0]}><boxGeometry args={[0.038, 0.0042, 0.0042]} /></mesh>
          <mesh material={mats.frame} position={[s * 0.063, 0.003, -0.064]}><boxGeometry args={[0.0042, 0.0042, 0.082]} /></mesh>
        </group>
      ))}
      <mesh material={mats.frame} position={[0, 0.092, 0.119]} rotation={[0, 0, Math.PI]}><torusGeometry args={[0.0125, 0.0022, 8, 16, Math.PI]} /></mesh>
    </group>
  );
}

export function Theo({ director }: { director: Director }) {
  const mats = useMaterials();
  const head = useMemo(headGeometry, []);
  const cur = useRef(restPose());
  const feeling = useRef(calmFeeling());
  const poseRef = useRef(cur.current);
  const armL = useRef<Arm>(cur.current.armL);
  const armR = useRef<Arm>(cur.current.armR);
  const lid = useRef(0);
  const root = useRef<THREE.Group>(null);
  const hips = useRef<THREE.Group>(null);
  const body = useRef<THREE.Group>(null);
  const headG = useRef<THREE.Group>(null);
  const shoulderL = useRef<THREE.Group>(null);
  const shoulderR = useRef<THREE.Group>(null);
  const thighL = useRef<THREE.Group>(null);
  const thighR = useRef<THREE.Group>(null);
  const kneeL = useRef<THREE.Group>(null);
  const kneeR = useRef<THREE.Group>(null);
  const blink = useRef({ next: 1.5, until: 0 });

  // priority -1: pose first, so the face reads this frame's values
  useFrame((_, delta) => {
    const now = Date.now();
    const t = now / 1000;
    const dt = Math.min(0.05, delta);
    const frame = director.frame(now);
    if (root.current) root.current.visible = frame.present;
    // the emotion melts in and out, then drives the pose at full strength of what is left
    blendFeeling(feeling.current, feelingOf(frame.emotion), dt, 5);
    const target = targetPose(frame, t);
    // blinking: every 2-5 seconds, quick, sometimes twice
    const b = blink.current;
    if (t > b.next) { b.until = t + 0.13; b.next = t + (Math.random() < 0.18 ? 0.28 : 2 + Math.random() * 3.2); }
    const closing = Math.max(target.blink, t < b.until ? 1 : 0);
    target.blink = closing;
    const p = approach(cur.current, target, dt);
    poseRef.current = p;
    lid.current = p.blink;

    armL.current = p.armL; armR.current = p.armR;
    const breath = Math.sin(t * 1.6 * (1 + feeling.current.tremble * 1.2));
    if (root.current) root.current.position.z = p.bodyZ;
    hips.current?.position.set(p.sway, p.bodyY, 0);
    if (body.current) {
      body.current.position.y = 0.004 * breath;
      body.current.rotation.set(p.lean, p.twist, -p.sway * 0.6);
      body.current.scale.set(1, 1 + 0.005 * breath, 1);
    }
    headG.current?.rotation.set(p.headX, p.headY - p.twist * 0.7, p.headZ);
    shoulderL.current?.rotation.set(p.armL.sx, p.armL.sy, p.armL.sz);
    shoulderR.current?.rotation.set(p.armR.sx, p.armR.sy, p.armR.sz);
    if (shoulderL.current) shoulderL.current.position.y = 1.425 + p.shrug + 0.002 * breath;
    if (shoulderR.current) shoulderR.current.position.y = 1.425 + p.shrug + 0.002 * breath;
    const swing = Math.sin(p.step) * p.stepAmp;
    thighL.current?.rotation.set(swing, 0, -p.sway * 0.5);
    thighR.current?.rotation.set(-swing, 0, -p.sway * 0.5);
    if (kneeL.current) kneeL.current.rotation.x = Math.max(0, -Math.cos(p.step)) * p.stepAmp * 1.2;
    if (kneeR.current) kneeR.current.rotation.x = Math.max(0, Math.cos(p.step)) * p.stepAmp * 1.2;
  }, -1);

  return (
    <group ref={root} visible={false}>
      <group ref={hips}>
        <group ref={body}>
          <Torso mats={mats} />
          <Limb side={1} armRef={armL} mats={mats} upper={shoulderL} />
          <Limb side={-1} armRef={armR} mats={mats} upper={shoulderR} />
          <group ref={headG} position={[0, 1.55, 0]} scale={1.28}>
            <mesh geometry={head} material={mats.skin} position={[0, 0.07, 0]} />
            <Hair mats={mats} />
            {[1, -1].map((s) => (
              <group key={s} position={[s * 0.101, 0.072, -0.004]} rotation={[0, s * -0.25, 0]}>
                <mesh material={mats.skin} scale={[0.45, 1.3, 0.9]}><sphereGeometry args={[0.0215, 14, 12]} /></mesh>
                <mesh material={mats.skinShade} position={[s * 0.007, 0, 0.003]} scale={[0.3, 0.9, 0.55]}><sphereGeometry args={[0.016, 12, 10]} /></mesh>
              </group>
            ))}
            <TheoFace pose={poseRef} blink={lid} mats={mats} />
            <Glasses mats={mats} />
          </group>
        </group>
        <Leg side={1} mats={mats} refThigh={thighL} refKnee={kneeL} />
        <Leg side={-1} mats={mats} refThigh={thighR} refKnee={kneeR} />
      </group>
    </group>
  );
}
