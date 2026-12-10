import { useMemo } from 'react';
import * as THREE from 'three';

const mat = (color: string, rough = 0.78) => new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: 0 });
const flat = (color: string, rough = 0.6) => new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: 0, side: THREE.DoubleSide });

export function useMaterials() {
  return useMemo(
    () => ({
      skin: mat('#E8B894', 0.6), skinShade: mat('#DDA582', 0.66), hair: flat('#38261B', 0.52), hairLight: mat('#4E3626', 0.5),
      vest: mat('#9A5A3C', 0.96), vestDark: mat('#7C452E', 0.96), shirt: mat('#CBDCEC', 0.88), tie: mat('#2F6B5C', 0.7), tieDot: mat('#E9C46A', 0.6),
      trousers: mat('#6B695C', 0.92), belt: mat('#33241A', 0.55), shoe: mat('#3A2A20', 0.4), sole: mat('#201712', 0.9), sock: mat('#7A2F3A', 0.95),
      metal: new THREE.MeshStandardMaterial({ color: '#D8B25A', roughness: 0.3, metalness: 0.7 }),
      lip: flat('#C06E66', 0.42), lipTop: flat('#AC5E58', 0.5), mouth: flat('#3A1214', 1), tongue: flat('#B85058', 0.7), teeth: flat('#F4F0E6', 0.3), brow: flat('#31200F', 0.7),
      white: mat('#F7F4EF', 0.28), iris: mat('#6B4323', 0.25), irisRim: mat('#2F1C0E', 0.3), pupil: mat('#0D0806', 0.2),
      glint: new THREE.MeshBasicMaterial({ color: '#FFFFFF' }),
      tear: new THREE.MeshStandardMaterial({ color: '#BFE3FF', roughness: 0.05, transparent: true, opacity: 0.8 }),
      frame: mat('#1B1B1F', 0.3),
      lens: new THREE.MeshStandardMaterial({ color: '#BFD8E8', roughness: 0.05, metalness: 0.1, transparent: true, opacity: 0.09, depthWrite: false }),
    }),
    [],
  );
}

export type Mats = ReturnType<typeof useMaterials>;
