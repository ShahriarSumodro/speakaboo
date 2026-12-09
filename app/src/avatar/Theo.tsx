import React, { useMemo, useRef } from 'react';
import * as THREE from 'three';
import { useFrame } from './r3f';
import { Director } from './performance';
import { approach, restPose, targetPose, Arm } from './pose';

/**
 * Dr. Theo, an ORIGINAL character: a warm, nerdy museum scientist in a sweater vest and glasses.
 * Built from shaped primitives (a tapered head with a jaw and chin, eyes with lids, brows, nose, ears, lips and
 * teeth, a neck, a torso, jointed arms with real hands and fingers, legs and shoes), so it is human in proportion
 * and can animate on any phone with no model file. A modelled glTF can replace it later: the pose maths is separate.
 */
const C = {
  skin: '#E6B692', skinShade: '#D9A47E', hair: '#34231A', vest: '#9A5A3C', shirt: '#C5D7E8', trousers: '#6E6C5F', shoe: '#3A2A20',
  lip: '#C4746A', mouth: '#3B1414', iris: '#4A3020', frame: '#1B1B1F', white: '#F6F3EE',
};

const mat = (color: string, rough = 0.78) => new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: 0 });

function useMaterials() {
  return useMemo(
    () => ({
      skin: mat(C.skin, 0.62), skinShade: mat(C.skinShade, 0.7), hair: mat(C.hair, 0.55), vest: mat(C.vest, 0.95), shirt: mat(C.shirt, 0.9), trousers: mat(C.trousers, 0.9), shoe: mat(C.shoe, 0.5),
      lip: mat(C.lip, 0.45), mouth: mat(C.mouth, 1), iris: mat(C.iris, 0.3), frame: mat(C.frame, 0.35), white: mat(C.white, 0.35),
      lens: new THREE.MeshStandardMaterial({ color: '#BFD8E8', roughness: 0.05, metalness: 0.1, transparent: true, opacity: 0.1 }),
    }),
    [],
  );
}

/** A head with a real taper: cheekbones, jaw and chin, not a ball. */
function headGeometry() {
  const g = new THREE.SphereGeometry(0.108, 40, 32);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    let x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const yn = y / 0.108;
    if (yn < 0) {
      const k = 1 + 0.22 * yn; // a softer taper toward the chin
      x *= k;
      z *= 0.92 + 0.08 * k;
      if (z > 0) z += 0.008 * -yn; // chin forward
      y *= 1.0;
    } else {
      y *= 1.02;
    }
    if (z > 0 && yn > -0.35 && yn < 0.2) x *= 1.05; // cheekbones
    p.setXYZ(i, x * 0.95, y, z * 1.0);
  }
  g.computeVertexNormals();
  return g;
}

function Hand({ side, arm, mats }: { side: 1 | -1; arm: React.MutableRefObject<Arm>; mats: ReturnType<typeof useMaterials> }) {
  const fingers = useRef<(THREE.Group | null)[]>([]);
  const thumb = useRef<THREE.Group>(null);
  useFrame(() => {
    const a = arm.current;
    fingers.current.forEach((f, i) => {
      if (!f) return;
      const pointing = i === 0 ? a.point : 0;
      f.rotation.x = -(0.15 + 1.25 * a.curl * (1 - pointing));
    });
    if (thumb.current) thumb.current.rotation.z = side * (0.5 - 0.35 * a.curl);
  });
  const xs = [-0.021, -0.007, 0.007, 0.021];
  const len = [0.036, 0.042, 0.039, 0.031];
  return (
    <group position={[0, -0.025, 0]}>
      <mesh material={mats.skin} scale={[1.05, 1, 0.55]}>
        <sphereGeometry args={[0.032, 16, 12]} />
      </mesh>
      {xs.map((x, i) => (
        <group key={i} position={[x * side * -1, -0.026, 0.004]} ref={(r) => { fingers.current[i] = r; }}>
          <mesh material={mats.skin} position={[0, -len[i] / 2, 0]}>
            <capsuleGeometry args={[0.0078, len[i], 4, 8]} />
          </mesh>
        </group>
      ))}
      <group position={[side * 0.026, -0.004, 0.004]} rotation={[0, 0, side * 0.5]} ref={thumb}>
        <mesh material={mats.skin} position={[0, -0.016, 0.003]}>
          <capsuleGeometry args={[0.0085, 0.03, 4, 8]} />
        </mesh>
      </group>
    </group>
  );
}

function Limb({ side, armRef, mats, upper }: { side: 1 | -1; armRef: React.MutableRefObject<Arm>; mats: ReturnType<typeof useMaterials>; upper: React.RefObject<THREE.Group | null> }) {
  const elbow = useRef<THREE.Group>(null);
  useFrame(() => {
    if (elbow.current) elbow.current.rotation.x = armRef.current.ex;
  });
  return (
    <group ref={upper} position={[side * 0.2, 1.43, 0]}>
      <mesh material={mats.vest} position={[0, 0, 0]}>
        <sphereGeometry args={[0.062, 16, 12]} />
      </mesh>
      <mesh material={mats.shirt} position={[0, -0.14, 0]}>
        <capsuleGeometry args={[0.048, 0.2, 6, 12]} />
      </mesh>
      <group position={[0, -0.29, 0]} ref={elbow}>
        <mesh material={mats.shirt}>
          <sphereGeometry args={[0.046, 12, 10]} />
        </mesh>
        <mesh material={mats.shirt} position={[0, -0.13, 0]}>
          <capsuleGeometry args={[0.04, 0.2, 6, 12]} />
        </mesh>
        <mesh material={mats.skin} position={[0, -0.255, 0]}>
          <cylinderGeometry args={[0.03, 0.034, 0.02, 12]} />
        </mesh>
        <group position={[0, -0.27, 0]}>
          <Hand side={side} arm={armRef} mats={mats} />
        </group>
      </group>
    </group>
  );
}

function Leg({ side, mats, refThigh }: { side: 1 | -1; mats: ReturnType<typeof useMaterials>; refThigh: React.RefObject<THREE.Group | null> }) {
  return (
    <group ref={refThigh} position={[side * 0.095, 0.93, 0]}>
      <mesh material={mats.trousers} position={[0, -0.23, 0]}>
        <capsuleGeometry args={[0.075, 0.33, 6, 14]} />
      </mesh>
      <mesh material={mats.trousers} position={[0, -0.6, 0]}>
        <capsuleGeometry args={[0.062, 0.33, 6, 14]} />
      </mesh>
      <mesh material={mats.shoe} position={[0, -0.86, 0.04]} scale={[1, 0.7, 1.7]}>
        <sphereGeometry args={[0.07, 16, 12]} />
      </mesh>
    </group>
  );
}

export function Theo({ director }: { director: Director }) {
  const mats = useMaterials();
  const head = useMemo(headGeometry, []);
  const cur = useRef(restPose());
  const armL = useRef<Arm>(cur.current.armL);
  const armR = useRef<Arm>(cur.current.armR);
  const root = useRef<THREE.Group>(null);
  const body = useRef<THREE.Group>(null);
  const headG = useRef<THREE.Group>(null);
  const eyes = useRef<THREE.Group[]>([]);
  const lids = useRef<THREE.Group[]>([]);
  const brows = useRef<THREE.Mesh[]>([]);
  const cavity = useRef<THREE.Mesh>(null);
  const lowerLip = useRef<THREE.Mesh>(null);
  const upperLip = useRef<THREE.Mesh>(null);
  const corners = useRef<THREE.Mesh[]>([]);
  const teeth = useRef<THREE.Mesh>(null);
  const shoulderL = useRef<THREE.Group>(null);
  const shoulderR = useRef<THREE.Group>(null);
  const thighL = useRef<THREE.Group>(null);
  const thighR = useRef<THREE.Group>(null);
  const blink = useRef({ next: 1.5, until: 0 });
  const last = useRef(0);

  useFrame((_, delta) => {
    const now = Date.now();
    const t = now / 1000;
    const dt = Math.min(0.05, delta);
    const frame = director.frame(now);
    if (root.current) root.current.visible = frame.present;
    const target = targetPose(frame, t);
    // blinking: every 2-5 seconds, quick
    const b = blink.current;
    if (t > b.next) { b.until = t + 0.13; b.next = t + 2 + Math.random() * 3.2; }
    target.blink = Math.max(target.blink, t < b.until ? 1 : 0);
    const p = approach(cur.current, target, dt);
    last.current = t;

    armL.current = p.armL; armR.current = p.armR;
    if (root.current) root.current.position.z = p.bodyZ;
    if (body.current) {
      body.current.position.y = p.bodyY + 0.004 * Math.sin(t * 1.6);
      body.current.rotation.x = p.lean;
      body.current.scale.set(1, 1 + 0.006 * Math.sin(t * 1.6), 1);
    }
    if (headG.current) headG.current.rotation.set(p.headX, p.headY, p.headZ);
    shoulderL.current?.rotation.set(p.armL.sx, p.armL.sy, p.armL.sz);
    shoulderR.current?.rotation.set(p.armR.sx, p.armR.sy, p.armR.sz);
    if (shoulderL.current) shoulderL.current.position.y = 1.43 + p.shrug;
    if (shoulderR.current) shoulderR.current.position.y = 1.43 + p.shrug;
    if (thighL.current) thighL.current.rotation.x = Math.sin(p.step) * p.stepAmp;
    if (thighR.current) thighR.current.rotation.x = -Math.sin(p.step) * p.stepAmp;

    eyes.current.forEach((e) => e && e.rotation.set(-p.eyeY * 0.5, p.eyeX * 0.5, 0));
    lids.current.forEach((l) => l && (l.rotation.x = -0.95 + (0.95 + Math.PI / 2 - 0.05) * p.blink + 0.2 * Math.max(0, p.brow) * -1 * (1 - p.blink)));
    brows.current.forEach((br, i) => {
      if (!br) return;
      const side = i === 0 ? 1 : -1;
      br.position.y = 0.125 + 0.014 * p.brow;
      br.rotation.z = Math.PI / 2 + side * (0.14 * -p.brow + 0.25 * p.browTilt - 0.06);
    });
    if (cavity.current) cavity.current.scale.set(1 + 0.25 * p.smile, 0.12 + 1.9 * p.open, 1);
    if (lowerLip.current) lowerLip.current.position.y = -0.056 - 0.02 * p.open;
    if (upperLip.current) upperLip.current.position.y = -0.048 + 0.002 * p.open;
    if (teeth.current) { teeth.current.visible = p.open > 0.12; teeth.current.scale.y = Math.min(1, p.open * 2.5); }
    corners.current.forEach((cn, i) => {
      if (!cn) return;
      const side = i === 0 ? 1 : -1;
      cn.position.x = side * (0.0135 + 0.009 * p.smile + 0.003 * p.open);
      cn.position.y = -0.0525 + 0.011 * p.smile - 0.004 * p.open;
    });
  });

  const eyeX = [0.04, -0.04];
  return (
    <group ref={root} visible={false}>
      <group ref={body}>
        {/* torso: shirt, sweater vest, collar */}
        <mesh material={mats.shirt} position={[0, 1.2, 0]} scale={[1.0, 1, 0.7]}>
          <capsuleGeometry args={[0.16, 0.36, 8, 18]} />
        </mesh>
        <mesh material={mats.vest} position={[0, 1.185, 0.006]} scale={[1.07, 0.98, 0.78]}>
          <capsuleGeometry args={[0.168, 0.35, 8, 18]} />
        </mesh>
        <mesh material={mats.shirt} position={[0, 1.485, 0.012]} rotation={[Math.PI / 2 - 0.2, 0, 0]}>
          <torusGeometry args={[0.062, 0.016, 8, 20]} />
        </mesh>
        <mesh material={mats.skin} position={[0, 1.52, 0]}>
          <cylinderGeometry args={[0.046, 0.054, 0.12, 16]} />
        </mesh>
        <mesh material={mats.trousers} position={[0, 0.95, 0]} scale={[1.2, 0.6, 0.8]}>
          <sphereGeometry args={[0.16, 16, 12]} />
        </mesh>

        {/* arms */}
        <Limb side={1} armRef={armL} mats={mats} upper={shoulderL} />
        <Limb side={-1} armRef={armR} mats={mats} upper={shoulderR} />

        {/* head */}
        <group ref={headG} position={[0, 1.55, 0]} scale={1.28}>
          <mesh geometry={head} material={mats.skin} position={[0, 0.07, 0]} />
          {/* hair: a tousled cap, back, sideburns, a few tufts */}
          <mesh material={mats.hair} position={[0, 0.082, -0.006]} rotation={[-0.14, 0, 0]}>
            <sphereGeometry args={[0.116, 28, 18, 0, Math.PI * 2, 0, Math.PI * 0.43]} />
          </mesh>
          <mesh material={mats.hair} position={[0, 0.082, -0.032]} scale={[0.97, 0.95, 0.86]}>
            <sphereGeometry args={[0.108, 20, 16, 0, Math.PI * 2, 0, Math.PI * 0.62]} />
          </mesh>
          {[[-0.06, 0.168, 0.075, 0.024], [-0.025, 0.178, 0.085, 0.024], [0.012, 0.18, 0.086, 0.024], [0.05, 0.174, 0.08, 0.024], [0.082, 0.16, 0.06, 0.02], [-0.085, 0.155, 0.055, 0.02], [0.0, 0.2, 0.03, 0.03], [-0.04, 0.2, 0.0, 0.03], [0.045, 0.198, 0.0, 0.03]].map(([x, y, z, r], i) => (
            <mesh key={i} material={mats.hair} position={[x, y, z]} scale={[1.35, 0.8, 1]}>
              <sphereGeometry args={[r, 10, 8]} />
            </mesh>
          ))}
          {[1, -1].map((s) => (
            <mesh key={s} material={mats.hair} position={[s * 0.097, 0.085, 0.02]} scale={[0.5, 1.5, 0.8]}>
              <sphereGeometry args={[0.02, 8, 8]} />
            </mesh>
          ))}
          {/* ears */}
          {[1, -1].map((s) => (
            <mesh key={s} material={mats.skinShade} position={[s * 0.101, 0.07, 0]} scale={[0.5, 1.3, 0.9]}>
              <sphereGeometry args={[0.02, 12, 10]} />
            </mesh>
          ))}
          {/* nose */}
          <mesh material={mats.skin} position={[0, 0.058, 0.105]} scale={[0.8, 1.2, 0.9]} rotation={[0.25, 0, 0]}>
            <sphereGeometry args={[0.0145, 14, 12]} />
          </mesh>
          <mesh material={mats.skinShade} position={[0, 0.044, 0.113]}>
            <sphereGeometry args={[0.0105, 12, 10]} />
          </mesh>
          {/* eyes */}
          {eyeX.map((x, i) => (
            <group key={i} position={[x, 0.09, 0.093]}>
              <group ref={(r) => { if (r) eyes.current[i] = r; }}>
                <mesh material={mats.white} scale={[1, 0.82, 0.7]}>
                  <sphereGeometry args={[0.0165, 18, 14]} />
                </mesh>
                <mesh material={mats.iris} position={[0, 0, 0.0108]} scale={[1, 1, 0.3]}>
                  <sphereGeometry args={[0.0082, 14, 10]} />
                </mesh>
                <mesh material={mats.mouth} position={[0, 0, 0.0118]} scale={[1, 1, 0.3]}>
                  <sphereGeometry args={[0.0038, 10, 8]} />
                </mesh>
              </group>
              <group ref={(r) => { if (r) lids.current[i] = r; }}>
                <mesh material={mats.skin} scale={[1.02, 0.9, 0.76]}>
                  <sphereGeometry args={[0.0178, 18, 10, 0, Math.PI * 2, 0, Math.PI / 2]} />
                </mesh>
              </group>
            </group>
          ))}
          {/* brows */}
          {[1, -1].map((s, i) => (
            <mesh key={s} ref={(r) => { if (r) brows.current[i] = r; }} material={mats.hair} position={[s * 0.04, 0.125, 0.104]} rotation={[0, 0, Math.PI / 2]} scale={[1, 1, 0.8]}>
              <capsuleGeometry args={[0.0052, 0.034, 4, 8]} />
            </mesh>
          ))}
          {/* glasses */}
          {eyeX.map((x, i) => (
            <group key={i} position={[x, 0.09, 0.114]}>
              <mesh material={mats.frame}>
                <torusGeometry args={[0.03, 0.0032, 8, 28]} />
              </mesh>
              <mesh material={mats.lens} position={[0, 0, 0.001]}>
                <circleGeometry args={[0.03, 24]} />
              </mesh>
              <mesh material={mats.frame} position={[(x > 0 ? 1 : -1) * 0.0625, 0, -0.056]} scale={[0.5, 0.5, 5.5]}>
                <boxGeometry args={[0.012, 0.012, 0.02]} />
              </mesh>
            </group>
          ))}
          <mesh material={mats.frame} position={[0, 0.094, 0.115]}>
            <boxGeometry args={[0.024, 0.006, 0.006]} />
          </mesh>
          {/* mouth */}
          <group position={[0, 0.07, 0.088]}>
            <mesh ref={cavity} material={mats.mouth} position={[0, -0.052, 0.0]} scale={[1, 0.12, 1]}>
              <sphereGeometry args={[0.018, 14, 10]} />
            </mesh>
            <mesh ref={teeth} material={mats.white} position={[0, -0.05, 0.012]} visible={false}>
              <boxGeometry args={[0.024, 0.005, 0.004]} />
            </mesh>
            <mesh ref={upperLip} material={mats.lip} position={[0, -0.048, 0.013]} rotation={[0, 0, Math.PI / 2]}>
              <capsuleGeometry args={[0.0046, 0.022, 4, 8]} />
            </mesh>
            <mesh ref={lowerLip} material={mats.lip} position={[0, -0.056, 0.013]} rotation={[0, 0, Math.PI / 2]}>
              <capsuleGeometry args={[0.0052, 0.018, 4, 8]} />
            </mesh>
            {[1, -1].map((s, i) => (
              <mesh key={s} ref={(r) => { if (r) corners.current[i] = r; }} material={mats.lip} position={[s * 0.019, -0.0525, 0.011]}>
                <sphereGeometry args={[0.0036, 8, 8]} />
              </mesh>
            ))}
          </group>
        </group>
      </group>
      <Leg side={1} mats={mats} refThigh={thighL} />
      <Leg side={-1} mats={mats} refThigh={thighR} />
    </group>
  );
}
