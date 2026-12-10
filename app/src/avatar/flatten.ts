/**
 * A phone struggles with hundreds of separate SVG rectangles redrawn many times a second. This walks a drawing and joins
 * neighbouring rectangles of the same colour into ONE path, which looks identical and costs a fraction as much.
 * The drawing parts must be plain functions without hooks (the pixel characters and scenes are). Unit-tested.
 */
import { createElement, Fragment, isValidElement, ReactNode } from 'react';

const num = (v: unknown) => Math.round(Number(v) * 100) / 100;

export function flattenRects(node: ReactNode, Rect: unknown, Path: unknown): ReactNode[] {
  const out: ReactNode[] = [];
  let run: { fill: string; opacity: number | undefined; d: string } | null = null;
  const close = () => {
    if (!run) return;
    out.push(createElement(Path as any, { key: out.length, d: run.d, fill: run.fill, opacity: run.opacity, shapeRendering: 'crispEdges' }));
    run = null;
  };
  const walk = (n: ReactNode) => {
    if (Array.isArray(n)) { n.forEach(walk); return; }
    if (!isValidElement(n)) return;
    const props = n.props as any;
    const type = n.type as any;
    if (type === Rect) {
      const w = num(props.width), h = num(props.height);
      if (w <= 0 || h <= 0) return;
      if (!run || run.fill !== props.fill || run.opacity !== props.opacity) { close(); run = { fill: props.fill, opacity: props.opacity, d: '' }; }
      run.d += `M${num(props.x)} ${num(props.y)}h${w}v${h}h${-w}z`;
      return;
    }
    if (type === Fragment) { walk(props.children); return; }
    if (typeof type === 'function' && !type.prototype?.isReactComponent) { walk(type(props)); return; }
    close();
    out.push(createElement(type, { ...props, key: out.length }, ...(props.children === undefined ? [] : [flattenRects(props.children, Rect, Path)])));
  };
  walk(node);
  close();
  return out;
}
