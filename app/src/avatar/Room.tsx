import React, { useRef } from 'react';
import * as THREE from 'three';
import { useFrame } from './r3f';

/**
 * Dr. Theo's museum study. The close conversation shot shows only about 0.8 either side of him, so the detail sits there:
 * a window with a changing view, shelves of finds, a skeleton chart, a working clock, a globe, a steaming mug, dust in
 * the light. Wider screens and the walk-in see the furniture further out.
 */
type V = [number, number, number];

const Box = ({ at, size, color, rot, rough = 0.85 }: { at: V; size: V; color: string; rot?: V; rough?: number }) => (
  <mesh position={at} rotation={rot}><boxGeometry args={size} /><meshStandardMaterial color={color} roughness={rough} /></mesh>
);
const Ball = ({ at, r, color, scale, rough = 0.85 }: { at: V; r: number; color: string; scale?: V; rough?: number }) => (
  <mesh position={at} scale={scale}><sphereGeometry args={[r, 14, 10]} /><meshStandardMaterial color={color} roughness={rough} /></mesh>
);
const Disc = ({ at, r, color }: { at: V; r: number; color: string }) => (
  <mesh position={at}><circleGeometry args={[r, 28]} /><meshStandardMaterial color={color} roughness={0.9} /></mesh>
);

const BOOKS = ['#3C5A7A', '#9A4B3A', '#5F7A4B', '#C7A23E', '#6D4A7A', '#2F6B6B', '#A8643C', '#44506E'];

function Books({ x, y, z, n, lean = false }: { x: number; y: number; z: number; n: number; lean?: boolean }) {
  return (
    <group>
      {Array.from({ length: n }, (_, i) => {
        const h = 0.19 + ((i * 7) % 5) * 0.018, last = lean && i === n - 1;
        return (
          <group key={i} position={[x + i * 0.043 + (last ? 0.03 : 0), y + h / 2, z]} rotation={[0, 0, last ? 0.3 : 0]}>
            <Box at={[0, 0, 0]} size={[0.037, h, 0.14]} color={BOOKS[(i * 3 + n) % BOOKS.length]} />
            <Box at={[0, h * 0.28, 0.071]} size={[0.037, 0.012, 0.002]} color="#E8D9A8" />
          </group>
        );
      })}
    </group>
  );
}

function Ammonite({ at, s = 1 }: { at: V; s?: number }) {
  return (
    <group position={at} scale={s}>
      {[0.075, 0.052, 0.032, 0.016].map((r, i) => (
        <mesh key={r} position={[i * 0.008, -i * 0.004, i * 0.008]}><torusGeometry args={[r, r * 0.36, 10, 24]} /><meshStandardMaterial color={i % 2 ? '#C4A674' : '#A88B5C'} roughness={0.85} /></mesh>
      ))}
    </group>
  );
}

function Shelves() {
  return (
    <group position={[-0.78, 0, -3.08]}>
      {[0.78, 1.2, 1.62].map((y) => (
        <group key={y}>
          <Box at={[0, y, 0]} size={[0.84, 0.035, 0.22]} color="#7A5338" />
          {[-0.34, 0.34].map((x) => <Box key={x} at={[x, y - 0.06, -0.06]} size={[0.025, 0.1, 0.08]} color="#4E3322" />)}
        </group>
      ))}
      <Books x={-0.36} y={0.8} z={0} n={9} lean />
      <Ammonite at={[0.24, 0.92, 0.04]} />
      {/* a little skull on a stand */}
      <group position={[-0.2, 1.22, 0.02]}>
        <Box at={[0, 0.015, 0]} size={[0.2, 0.025, 0.1]} color="#3E2A1C" />
        <Ball at={[-0.02, 0.1, 0]} r={0.068} scale={[1.2, 0.95, 0.8]} color="#E7DCC4" />
        <Ball at={[0.075, 0.075, 0]} r={0.04} scale={[1.7, 0.7, 0.75]} color="#E7DCC4" />
        <Disc at={[-0.01, 0.112, 0.056]} r={0.019} color="#4A3A2A" />
        {[0.04, 0.065, 0.09, 0.115].map((x) => <mesh key={x} position={[x, 0.047, 0.015]} rotation={[Math.PI, 0, 0]}><coneGeometry args={[0.008, 0.024, 6]} /><meshStandardMaterial color="#F2EBDA" /></mesh>)}
      </group>
      <Books x={0.14} y={1.22} z={0} n={5} />
      <Books x={-0.37} y={1.64} z={0} n={4} />
      {/* crystals and a trophy tooth */}
      {([[0.0, 0.14, '#8E7CF0'], [0.05, 0.1, '#7EC8F2'], [-0.045, 0.085, '#B58CF0']] as const).map(([x, h, col]) => (
        <mesh key={x} position={[x + 0.02, 1.64 + h / 2, 0.03]} rotation={[0, 0.4, x * 3]}><coneGeometry args={[0.028, h, 6]} /><meshStandardMaterial color={col} roughness={0.15} metalness={0.25} /></mesh>
      ))}
      <mesh position={[0.28, 1.71, 0.03]} rotation={[0, 0, 2.9]}><coneGeometry args={[0.035, 0.13, 10]} /><meshStandardMaterial color="#EDE3CB" roughness={0.5} /></mesh>
    </group>
  );
}

/** A framed chart of a long-necked skeleton. */
function Chart() {
  const bone = '#6B5236';
  return (
    <group position={[-0.72, 2.24, -3.15]}>
      <Box at={[0, 0, 0]} size={[0.8, 0.54, 0.03]} color="#5B3C28" />
      <Box at={[0, 0, 0.018]} size={[0.73, 0.47, 0.004]} color="#EFE3C4" />
      <group position={[0, -0.02, 0.025]}>
        {Array.from({ length: 11 }, (_, i) => <Ball key={`n${i}`} at={[-0.29 + i * 0.028, 0.15 - 0.17 * Math.sin((i / 10) * 1.5), 0]} r={0.014} scale={[1, 1, 0.2]} color={bone} />)}
        {Array.from({ length: 13 }, (_, i) => <Ball key={`t${i}`} at={[0.1 + i * 0.018, -0.02 - 0.09 * (i / 12) ** 2, 0]} r={0.013 - i * 0.0007} scale={[1, 1, 0.2]} color={bone} />)}
        <Ball at={[-0.31, 0.16, 0]} r={0.032} scale={[1.4, 0.8, 0.2]} color={bone} />
        {[0, 1, 2, 3, 4].map((i) => <Box key={`r${i}`} at={[-0.02 + i * 0.027, -0.06, 0]} size={[0.008, 0.09 - Math.abs(i - 2) * 0.014, 0.003]} color={bone} rot={[0, 0, 0.18]} />)}
        {[-0.04, 0.0, 0.09, 0.13].map((x) => <Box key={x} at={[x, -0.13, 0]} size={[0.013, 0.09, 0.003]} color={bone} rot={[0, 0, x < 0.05 ? 0.12 : -0.12]} />)}
        <Box at={[0, -0.185, 0]} size={[0.62, 0.005, 0.003]} color={bone} />
        <Box at={[0.2, 0.16, 0]} size={[0.2, 0.012, 0.003]} color="#9A4B3A" />
        <Box at={[0.18, 0.13, 0]} size={[0.15, 0.007, 0.003]} color="#8A7458" />
      </group>
    </group>
  );
}

function Window() {
  const clouds = useRef<THREE.Group>(null);
  useFrame(() => { if (clouds.current) clouds.current.position.x = ((Date.now() / 9000) % 0.5) - 0.25; });
  return (
    <group position={[0.78, 1.97, -3.17]}>
      <mesh><planeGeometry args={[0.74, 1.04]} /><meshBasicMaterial color="#A9D8F5" /></mesh>
      <mesh position={[0, -0.08, 0.001]}><planeGeometry args={[0.74, 0.4]} /><meshBasicMaterial color="#CFEAF8" /></mesh>
      <mesh position={[0.2, 0.32, 0.002]}><circleGeometry args={[0.07, 24]} /><meshBasicMaterial color="#FFE27A" /></mesh>
      <group ref={clouds} position={[0, 0.2, 0.003]}>
        {([[-0.08, 0, 0.055], [-0.02, 0.025, 0.065], [0.05, 0, 0.05]] as const).map(([x, y, r]) => <mesh key={x} position={[x, y, 0]}><circleGeometry args={[r, 18]} /><meshBasicMaterial color="#FFFFFF" /></mesh>)}
      </group>
      <mesh position={[-0.12, -0.42, 0.004]} scale={[1.6, 0.8, 1]}><circleGeometry args={[0.22, 28, 0, Math.PI]} /><meshBasicMaterial color="#7DB465" /></mesh>
      <mesh position={[0.18, -0.45, 0.005]} scale={[1.4, 0.75, 1]}><circleGeometry args={[0.18, 28, 0, Math.PI]} /><meshBasicMaterial color="#5E9A50" /></mesh>
      <Box at={[0, 0, 0.012]} size={[0.025, 1.04, 0.025]} color="#F4EBDC" />
      <Box at={[0, 0.06, 0.012]} size={[0.74, 0.025, 0.025]} color="#F4EBDC" />
      {[-0.53, 0.53].map((y) => <Box key={y} at={[0, y, 0.02]} size={[0.84, 0.045, 0.05]} color="#F4EBDC" />)}
      {[-0.39, 0.39].map((x) => <Box key={x} at={[x, 0, 0.02]} size={[0.045, 1.08, 0.04]} color="#F4EBDC" />)}
      {/* curtains with folds, and the rail */}
      {[-1, 1].map((s) => (
        <group key={s} position={[s * 0.45, -0.02, 0.07]}>
          {[0, 1, 2].map((i) => <mesh key={i} position={[s * i * 0.05, 0, i % 2 ? 0.015 : 0]}><capsuleGeometry args={[0.032, 1.08, 4, 10]} /><meshStandardMaterial color={i % 2 ? '#B45A44' : '#9C4936'} roughness={0.95} /></mesh>)}
        </group>
      ))}
      <Box at={[0, 0.6, 0.08]} size={[1.18, 0.025, 0.025]} color="#4E3322" />
    </group>
  );
}

function Clock() {
  const hour = useRef<THREE.Group>(null), minute = useRef<THREE.Group>(null), second = useRef<THREE.Group>(null);
  useFrame(() => {
    const d = new Date();
    if (hour.current) hour.current.rotation.z = -((d.getHours() % 12) + d.getMinutes() / 60) * (Math.PI / 6);
    if (minute.current) minute.current.rotation.z = -d.getMinutes() * (Math.PI / 30);
    if (second.current) second.current.rotation.z = -d.getSeconds() * (Math.PI / 30);
  });
  return (
    <group position={[0.1, 2.5, -3.14]}>
      <mesh><torusGeometry args={[0.15, 0.022, 12, 36]} /><meshStandardMaterial color="#5B3C28" roughness={0.6} /></mesh>
      <Disc at={[0, 0, 0]} r={0.15} color="#FAF4E4" />
      {Array.from({ length: 12 }, (_, i) => <Box key={i} at={[Math.sin(i * 0.5236) * 0.12, Math.cos(i * 0.5236) * 0.12, 0.004]} size={[0.008, i % 3 ? 0.012 : 0.024, 0.002]} color="#33241A" rot={[0, 0, -i * 0.5236]} />)}
      <group ref={hour}><Box at={[0, 0.032, 0.008]} size={[0.012, 0.072, 0.003]} color="#1F1712" /></group>
      <group ref={minute}><Box at={[0, 0.048, 0.012]} size={[0.008, 0.11, 0.003]} color="#1F1712" /></group>
      <group ref={second}><Box at={[0, 0.045, 0.016]} size={[0.003, 0.12, 0.002]} color="#C0392B" /></group>
      <Disc at={[0, 0, 0.019]} r={0.011} color="#C0392B" />
    </group>
  );
}

/** Desk to his side with a globe, a mug that steams and a lamp. */
function Desk() {
  const steam = useRef<(THREE.Mesh | null)[]>([]);
  const globe = useRef<THREE.Group>(null);
  useFrame(() => {
    const t = Date.now() / 1000;
    steam.current.forEach((m, i) => {
      if (!m) return;
      const p = (t / 2.2 + i / 4) % 1;
      m.position.set(0.012 * Math.sin(p * 6 + i), 0.08 + 0.17 * p, 0);
      m.scale.setScalar(0.5 + p);
      (m.material as THREE.MeshBasicMaterial).opacity = 0.4 * Math.sin(Math.PI * p);
    });
    if (globe.current) globe.current.rotation.y = t * 0.15;
  });
  return (
    <group position={[0.86, 0, -2.45]}>
      <Box at={[0, 0.86, 0]} size={[0.9, 0.05, 0.46]} color="#6E4B33" rough={0.6} />
      <Box at={[0, 0.62, -0.02]} size={[0.84, 0.42, 0.4]} color="#5B3C28" />
      {[0.72, 0.54].map((y) => <group key={y}><Box at={[0, y, 0.185]} size={[0.7, 0.14, 0.01]} color="#74503A" /><Ball at={[0, y, 0.2]} r={0.017} color="#D8B25A" rough={0.35} /></group>)}
      {[-0.39, 0.39].map((x) => <Box key={x} at={[x, 0.2, 0]} size={[0.06, 0.42, 0.34]} color="#4E3322" />)}
      <group position={[-0.24, 0.885, 0.06]}>
        <mesh position={[0, 0.04, 0]}><cylinderGeometry args={[0.038, 0.032, 0.08, 18]} /><meshStandardMaterial color="#2F6B8C" roughness={0.35} /></mesh>
        <mesh position={[0.043, 0.042, 0]}><torusGeometry args={[0.021, 0.006, 8, 18]} /><meshStandardMaterial color="#2F6B8C" roughness={0.35} /></mesh>
        <mesh position={[0, 0.079, 0]} rotation={[-Math.PI / 2, 0, 0]}><circleGeometry args={[0.033, 20]} /><meshStandardMaterial color="#4A2A16" /></mesh>
        {[0, 1, 2, 3].map((i) => <mesh key={i} ref={(r) => { steam.current[i] = r; }}><sphereGeometry args={[0.012, 8, 8]} /><meshBasicMaterial color="#FFFFFF" transparent opacity={0} depthWrite={false} /></mesh>)}
      </group>
      <group position={[0.04, 0.885, -0.02]}>
        <mesh position={[0, 0.012, 0]}><cylinderGeometry args={[0.06, 0.075, 0.024, 20]} /><meshStandardMaterial color="#4E3322" /></mesh>
        <mesh position={[0, 0.06, 0]}><cylinderGeometry args={[0.008, 0.008, 0.08, 8]} /><meshStandardMaterial color="#D8B25A" metalness={0.6} roughness={0.35} /></mesh>
        <group position={[0, 0.2, 0]} rotation={[0, 0, 0.4]}>
          <mesh><torusGeometry args={[0.118, 0.007, 8, 32, Math.PI * 1.25]} /><meshStandardMaterial color="#D8B25A" metalness={0.6} roughness={0.35} /></mesh>
          <group ref={globe}>
            <Ball at={[0, 0, 0]} r={0.103} color="#3C7FB5" rough={0.5} />
            {([[0.3, 0.5, 1.2], [2.0, -0.2, 1], [3.6, 0.3, 1.4], [5.0, -0.6, 0.9], [1.1, -0.7, 0.8]] as const).map(([lon, lat, s]) => (
              <Ball key={lon} at={[0.092 * Math.cos(lat) * Math.sin(lon), 0.092 * Math.sin(lat), 0.092 * Math.cos(lat) * Math.cos(lon)]} r={0.027 * s} color="#6FAE5A" />
            ))}
          </group>
        </group>
      </group>
      <group position={[0.31, 0.885, -0.05]}>
        <mesh position={[0, 0.01, 0]}><cylinderGeometry args={[0.07, 0.08, 0.02, 20]} /><meshStandardMaterial color="#2F7A5C" /></mesh>
        <Box at={[0.015, 0.16, 0]} size={[0.014, 0.32, 0.014]} color="#D8B25A" rot={[0, 0, -0.09]} />
        <mesh position={[-0.02, 0.34, 0]} rotation={[0, 0, -0.5]}><coneGeometry args={[0.105, 0.13, 22, 1, true]} /><meshStandardMaterial color="#2F7A5C" side={THREE.DoubleSide} /></mesh>
        <Ball at={[-0.045, 0.29, 0]} r={0.032} color="#FFF0C0" />
        <pointLight position={[-0.07, 0.27, 0.1]} color="#FFC77A" intensity={1.6} distance={3} />
      </group>
    </group>
  );
}

/** Slow specks of dust in the window light. */
function Dust() {
  const group = useRef<THREE.Group>(null);
  useFrame(() => {
    const t = Date.now() / 1000;
    group.current?.children.forEach((m, i) => {
      m.position.set(0.55 + 0.45 * Math.sin(i * 7.3 + t * 0.07), 1.0 + ((i * 0.137 + t * 0.018) % 1.5), -2.6 + 0.5 * Math.sin(i * 3.1 + t * 0.05));
    });
  });
  return (
    <group ref={group}>
      {Array.from({ length: 16 }, (_, i) => <mesh key={i}><sphereGeometry args={[0.0045, 6, 6]} /><meshBasicMaterial color="#FFF3CF" transparent opacity={0.65} /></mesh>)}
    </group>
  );
}

function Plant({ at }: { at: V }) {
  const leaves = useRef<THREE.Group>(null);
  useFrame(() => { if (leaves.current) leaves.current.rotation.z = 0.025 * Math.sin(Date.now() / 1400); });
  return (
    <group position={at}>
      <mesh position={[0, 0.22, 0]}><cylinderGeometry args={[0.16, 0.12, 0.44, 18]} /><meshStandardMaterial color="#B5654A" /></mesh>
      <mesh position={[0, 0.45, 0]}><cylinderGeometry args={[0.175, 0.175, 0.04, 18]} /><meshStandardMaterial color="#C4755A" /></mesh>
      <group ref={leaves} position={[0, 0.45, 0]}>
        {Array.from({ length: 14 }, (_, i) => (
          <group key={i} rotation={[0, i * 0.9, 0.2 + (i % 4) * 0.2]}>
            <Ball at={[0, 0.2 + (i % 3) * 0.1, 0]} r={0.07} scale={[0.55, 1.8, 0.18]} color={['#3F7A4B', '#4E8F56', '#336841'][i % 3]} />
          </group>
        ))}
      </group>
    </group>
  );
}

export function Room() {
  return (
    <group>
      {/* floorboards, rug */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -1.5]}><planeGeometry args={[9, 9]} /><meshStandardMaterial color="#8A5A3A" roughness={0.7} /></mesh>
      {Array.from({ length: 17 }, (_, i) => <Box key={i} at={[-4 + i * 0.5, 0.001, -1.5]} size={[0.008, 0.001, 9]} color="#6E432A" />)}
      {([[0.95, '#8C3B3B'], [0.78, '#D9B777'], [0.7, '#8C3B3B'], [0.4, '#2F4F5F']] as const).map(([r, color], i) => (
        <mesh key={r} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.003 + i * 0.001, -0.2]} scale={[1.2, 0.8, 1]}><circleGeometry args={[r, 40]} /><meshStandardMaterial color={color} roughness={1} /></mesh>
      ))}
      {/* wall with striped paper, wainscot and skirting */}
      <mesh position={[0, 2, -3.2]}><planeGeometry args={[9, 4.4]} /><meshStandardMaterial color="#E6D5BA" roughness={1} /></mesh>
      {Array.from({ length: 31 }, (_, i) => <Box key={i} at={[-4.5 + i * 0.3, 2.35, -3.197]} size={[0.06, 3.1, 0.002]} color="#DECBAC" />)}
      <Box at={[0, 0.36, -3.18]} size={[9, 0.72, 0.03]} color="#8A6446" />
      {Array.from({ length: 19 }, (_, i) => <Box key={i} at={[-4.5 + i * 0.5, 0.34, -3.16]} size={[0.36, 0.46, 0.01]} color="#7A553B" />)}
      <Box at={[0, 0.74, -3.16]} size={[9, 0.045, 0.06]} color="#5B3C28" />
      <Box at={[0, 0.05, -3.15]} size={[9, 0.1, 0.05]} color="#4E3322" />
      <Chart />
      <Shelves />
      <Window />
      <Clock />
      <Desk />
      <Dust />
      <Plant at={[-1.55, 0, -2.5]} />
      <Plant at={[2.2, 0, -1.6]} />
      {/* furniture seen on wide screens and during the walk-in */}
      <group position={[-2.35, 0, -2.95]}>
        <Box at={[0, 1.15, 0]} size={[1.1, 2.3, 0.3]} color="#5B3C28" />
        {[0.3, 0.85, 1.4, 1.95].map((y, i) => <group key={y}><Box at={[0, y, 0.13]} size={[1.0, 0.035, 0.1]} color="#7A5338" /><Books x={-0.45} y={y + 0.02} z={0.12} n={14 + i * 2} /></group>)}
      </group>
      <group position={[2.35, 1.95, -3.15]}>
        <Box at={[0, 0, 0]} size={[0.9, 0.7, 0.03]} color="#5B3C28" />
        <Box at={[0, 0, 0.018]} size={[0.82, 0.62, 0.004]} color="#2F4A3A" />
        <Ammonite at={[-0.14, 0, 0.03]} s={1.8} />
        {[0.15, 0.06, -0.03, -0.12].map((y, i) => <Box key={y} at={[0.18, y, 0.025]} size={[0.28 - (i % 2) * 0.07, 0.012, 0.002]} color="#E9E4D0" />)}
      </group>
    </group>
  );
}
