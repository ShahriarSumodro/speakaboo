import React, { useRef } from 'react';
import * as THREE from 'three';
import { Canvas, useFrame } from './r3f';
import { Director } from './performance';
import { Theo } from './Theo';

/** A cosy museum-office corner: warm wall, wooden floor, a shelf of fossils, a lamp, a window, a poster, a plant. */
function Room() {
  const wood = '#8A5A3A';
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, -1.5]}>
        <planeGeometry args={[9, 9]} />
        <meshStandardMaterial color={wood} roughness={0.7} />
      </mesh>
      <mesh position={[0, 2, -3.2]}>
        <planeGeometry args={[9, 4.4]} />
        <meshStandardMaterial color="#E9D9C0" roughness={1} />
      </mesh>
      <mesh position={[0, 0.12, -3.19]}>
        <boxGeometry args={[9, 0.24, 0.04]} />
        <meshStandardMaterial color="#6E4B33" roughness={0.8} />
      </mesh>
      {/* window with a soft glow */}
      <mesh position={[1.55, 2.0, -3.17]}>
        <planeGeometry args={[1.25, 1.5]} />
        <meshBasicMaterial color="#FFE9B8" />
      </mesh>
      {[[-0.31, 0], [0.31, 0]].map(([x], i) => (
        <mesh key={i} position={[1.55 + x * 0.0, 2.0, -3.15]} scale={[i === 0 ? 1 : 1, 1, 1]}>
          <boxGeometry args={[i === 0 ? 0.04 : 1.3, i === 0 ? 1.55 : 0.04, 0.03]} />
          <meshStandardMaterial color="#F4EBDC" />
        </mesh>
      ))}
      {/* bookshelf with fossils */}
      <group position={[-1.7, 0, -3.0]}>
        <mesh position={[0, 1.15, 0]}>
          <boxGeometry args={[1.4, 2.3, 0.3]} />
          <meshStandardMaterial color="#5B3C28" roughness={0.8} />
        </mesh>
        {[0.45, 1.05, 1.65].map((y) => (
          <mesh key={y} position={[0, y, 0.09]}>
            <boxGeometry args={[1.3, 0.04, 0.26]} />
            <meshStandardMaterial color="#7A5338" />
          </mesh>
        ))}
        {/* a little dinosaur skull, ammonite, books */}
        <mesh position={[-0.35, 1.18, 0.14]} scale={[1.5, 0.8, 0.9]}>
          <sphereGeometry args={[0.1, 14, 10]} />
          <meshStandardMaterial color="#E7DCC4" roughness={0.9} />
        </mesh>
        <mesh position={[-0.12, 1.12, 0.16]} scale={[1.7, 0.5, 0.6]}>
          <coneGeometry args={[0.07, 0.2, 10]} />
          <meshStandardMaterial color="#E7DCC4" roughness={0.9} />
        </mesh>
        <mesh position={[0.3, 1.14, 0.14]} rotation={[Math.PI / 2, 0, 0]}>
          <torusGeometry args={[0.07, 0.035, 10, 18]} />
          <meshStandardMaterial color="#B79A6B" roughness={0.8} />
        </mesh>
        {[-0.45, -0.38, -0.3, -0.22].map((x, i) => (
          <mesh key={x} position={[x, 0.66, 0.12]}>
            <boxGeometry args={[0.055, 0.34 - (i % 2) * 0.04, 0.2]} />
            <meshStandardMaterial color={['#3C5A7A', '#9A4B3A', '#5F7A4B', '#C7A23E'][i]} />
          </mesh>
        ))}
        {[0.05, 0.13, 0.21].map((x, i) => (
          <mesh key={x} position={[x, 1.8, 0.12]}>
            <boxGeometry args={[0.06, 0.32, 0.2]} />
            <meshStandardMaterial color={['#7A3B3B', '#2F4A5F', '#B58A3E'][i]} />
          </mesh>
        ))}
      </group>
      {/* desk lamp */}
      <group position={[2.0, 0, -2.6]}>
        <mesh position={[0, 0.5, 0]}>
          <boxGeometry args={[1.2, 0.08, 0.6]} />
          <meshStandardMaterial color="#6E4B33" roughness={0.7} />
        </mesh>
        <mesh position={[0, 0.25, 0]}>
          <boxGeometry args={[1.1, 0.5, 0.5]} />
          <meshStandardMaterial color="#5B3C28" />
        </mesh>
        <mesh position={[0.3, 0.95, 0]} rotation={[0, 0, 0.3]}>
          <coneGeometry args={[0.16, 0.22, 16, 1, true]} />
          <meshStandardMaterial color="#2F7A5C" side={THREE.DoubleSide} />
        </mesh>
        <pointLight position={[0.3, 0.85, 0.1]} color="#FFC77A" intensity={2.2} distance={4} />
      </group>
      {/* poster and plant */}
      <mesh position={[-0.95, 2.5, -3.16]}>
        <planeGeometry args={[0.7, 0.95]} />
        <meshStandardMaterial color="#C9D8C5" />
      </mesh>
      <mesh position={[-0.95, 2.55, -3.15]} scale={[1.2, 0.6, 0.2]}>
        <sphereGeometry args={[0.18, 14, 10]} />
        <meshStandardMaterial color="#8E6B4B" />
      </mesh>
      <group position={[2.8, 0, -1.6]}>
        <mesh position={[0, 0.22, 0]}>
          <cylinderGeometry args={[0.16, 0.12, 0.44, 14]} />
          <meshStandardMaterial color="#B5654A" />
        </mesh>
        {[0, 1, 2, 3, 4].map((i) => (
          <mesh key={i} position={[Math.cos(i * 1.26) * 0.1, 0.62 + (i % 2) * 0.12, Math.sin(i * 1.26) * 0.1]} scale={[0.6, 1.5, 0.6]}>
            <sphereGeometry args={[0.1, 10, 8]} />
            <meshStandardMaterial color="#3F7A4B" />
          </mesh>
        ))}
      </group>
    </group>
  );
}

/** The camera starts wide as he walks in, then moves in to a close shot for the conversation. */
function Camera({ director }: { director: Director }) {
  const target = useRef(new THREE.Vector3(0, 1.45, 0));
  useFrame(({ camera }, delta) => {
    const f = director.frame(Date.now());
    const wide = !f.present ? 1 : 1 - Math.min(1, Math.max(0, (f.walkIn - 0.35) / 0.65)) * (f.walkIn >= 1 ? 1 : 1);
    const talk = f.speaking ? 0.05 : 0;
    const z = 1.85 + 1.1 * wide - talk;
    const y = 1.5 - 0.15 * wide;
    const k = 1 - Math.exp(-3 * Math.min(0.05, delta));
    camera.position.x += (0 - camera.position.x) * k;
    camera.position.y += (y - camera.position.y) * k;
    camera.position.z += (z - camera.position.z) * k;
    target.current.y += (1.5 - 0.35 * wide - target.current.y) * k;
    camera.lookAt(target.current);
  });
  return null;
}

export function Stage({ director }: { director: Director }) {
  return (
    <Canvas camera={{ fov: 30, position: [0, 1.4, 2.7], near: 0.05, far: 30 }} dpr={[1, 2]} style={{ width: '100%', height: '100%' }}>
      <color attach="background" args={['#2B2230']} />
      <hemisphereLight args={['#FFF1DC', '#6B4A33', 1.05]} />
      <directionalLight position={[1.6, 2.6, 3]} intensity={2.4} color="#FFF3E0" />
      <directionalLight position={[-2.4, 1.6, 1.5]} intensity={0.8} color="#BFD4FF" />
      <directionalLight position={[0, 2.2, -2]} intensity={1.0} color="#FFD9A0" />
      <Room />
      <Theo director={director} />
      <Camera director={director} />
    </Canvas>
  );
}
