import React, { useMemo } from 'react';
import * as THREE from 'three';

/** A strip of surface through rows of points, re-shaped every frame: lips, brows, teeth, tongue. */
export function makeRibbon(rows: number, cols: number): THREE.BufferGeometry {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(rows * cols * 3), 3));
  g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(rows * cols * 3), 3));
  const index: number[] = [];
  for (let r = 0; r < rows - 1; r++) {
    for (let c = 0; c < cols - 1; c++) {
      const a = r * cols + c, b = a + 1, d = a + cols, e = d + 1;
      index.push(a, d, b, b, d, e);
    }
  }
  g.setIndex(index);
  return g;
}

export function setRibbon(g: THREE.BufferGeometry, rows: [number, number, number][][]) {
  const pos = g.attributes.position as THREE.BufferAttribute;
  let i = 0;
  for (const row of rows) for (const [x, y, z] of row) pos.setXYZ(i++, x, y, z);
  pos.needsUpdate = true;
  g.computeVertexNormals();
}

export function Ribbon({ geometry, material }: { geometry: THREE.BufferGeometry; material: THREE.Material }) {
  return <mesh geometry={geometry} material={material} frustumCulled={false} />;
}

export const useRibbon = (rows: number, cols: number) => useMemo(() => makeRibbon(rows, cols), [rows, cols]);
