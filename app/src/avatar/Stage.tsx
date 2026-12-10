import React, { useRef } from 'react';
import * as THREE from 'three';
import { Canvas, useFrame } from './r3f';
import { Director } from './performance';
import { Theo } from './Theo';
import { Room } from './Room';

/** The camera starts wide as he walks in, then moves in to a close shot for the conversation. */
function Camera({ director }: { director: Director }) {
  const target = useRef(new THREE.Vector3(0, 1.45, 0));
  useFrame(({ camera }, delta) => {
    const f = director.frame(Date.now());
    const wide = !f.present ? 1 : 1 - Math.min(1, Math.max(0, (f.walkIn - 0.35) / 0.65)) * (f.walkIn >= 1 ? 1 : 1);
    const talk = f.speaking ? 0.05 : 0;
    const z = 1.58 + 1.35 * wide - talk;
    const y = 1.55 - 0.2 * wide;
    const k = 1 - Math.exp(-3 * Math.min(0.05, delta));
    camera.position.x += (0 - camera.position.x) * k;
    camera.position.y += (y - camera.position.y) * k;
    camera.position.z += (z - camera.position.z) * k;
    target.current.y += (1.545 - 0.4 * wide - target.current.y) * k;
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
