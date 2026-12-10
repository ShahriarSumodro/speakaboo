/**
 * The outline of a mouth and of an eyebrow as points, from face channels. Both characters draw from these, so a frown is
 * a frown and an "oo" is an "oo" on each. Pure maths (unit-tested). Units are arbitrary: x from -w to w, y up.
 */
export interface MouthParams {
  open: number; // 0..1 jaw
  corner: number; // -1 frown .. 1 smile
  wide: number; // -1..1 stretched
  round: number; // 0..1 "oo"
  press: number; // 0..1 lips shut tight
  bite: number; // 0..1 lower lip tucked under the top teeth
}

export type Point = [number, number];
export interface MouthOutline {
  outerTop: Point[]; innerTop: Point[]; innerBottom: Point[]; outerBottom: Point[];
  width: number; gap: number; // half-width and how far open in the middle
}

export function mouthOutline(m: MouthParams, n = 14): MouthOutline {
  const press = Math.max(0, Math.min(1, m.press));
  const open = Math.max(0, m.open) * (1 - 0.9 * press);
  const width = 1 + 0.28 * m.wide + 0.18 * Math.max(0, m.corner) - 0.42 * m.round;
  const gap = open * (0.85 + 0.45 * m.round) * (1 - 0.15 * Math.abs(m.corner));
  const outerTop: Point[] = [], innerTop: Point[] = [], innerBottom: Point[] = [], outerBottom: Point[] = [];
  const thick = (1 - 0.45 * press) * (1 + 0.25 * m.round);
  for (let i = 0; i <= n; i++) {
    const u = -1 + (2 * i) / n; // -1 .. 1 across the mouth
    const x = u * width;
    const edge = 1 - u * u; // 0 at the corners, 1 in the middle
    const bend = 0.34 * m.corner * (u * u - 0.35); // corners lift for a smile, drop for a frown
    const shapeOpen = Math.pow(edge, 0.7 - 0.2 * m.round);
    const bow = 0.07 * Math.exp(-((Math.abs(u) - 0.3) ** 2) / 0.03) - 0.05 * Math.exp(-(u * u) / 0.015); // cupid's bow
    const top = bend + 0.28 * gap * shapeOpen;
    const bottom = bend - 0.72 * gap * shapeOpen + 0.07 * m.bite * edge;
    innerTop.push([x, top]);
    innerBottom.push([x, bottom]);
    outerTop.push([x, top + (0.2 * Math.pow(edge, 0.6) + bow) * thick]);
    outerBottom.push([x, bottom - 0.25 * Math.pow(edge, 0.75) * thick * (1 - 0.4 * m.bite)]);
  }
  return { outerTop, innerTop, innerBottom, outerBottom, width, gap };
}

/** One eyebrow from the inner end (near the nose) to the outer end. Returns [top edge, bottom edge]. */
export function browOutline(b: { lift: number; inner: number; outer: number; pinch: number }, n = 8): [Point[], Point[]] {
  const top: Point[] = [], bottom: Point[] = [];
  for (let i = 0; i <= n; i++) {
    const u = i / n; // 0 inner .. 1 outer
    const x = u * 2 - 0.25 * b.pinch * (1 - u);
    const y = 0.55 * b.lift + 0.45 * b.inner * (1 - u) * (1 - u) + 0.35 * b.outer * u * u + 0.28 * Math.sin(Math.PI * u) * (1 - 0.5 * b.pinch);
    const half = 0.2 * (1 - 0.65 * u) + 0.035;
    top.push([x, y + half]);
    bottom.push([x, y - half]);
  }
  return [top, bottom];
}
