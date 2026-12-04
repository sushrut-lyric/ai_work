// The lines drawn for the card under the pointer or the selected one. Measured from the cards on screen.
import { useEffect, useLayoutEffect, useRef, useState } from "react";

import type { Path } from "./path";

type Box = { l: number; r: number; t: number; b: number; y: number };
type Line = { key: string; near: boolean; d: string };
type Drawn = { from: string; to: string; near: boolean; A: Box; B: Box; kind: string; yb: number; xm?: number; x: number };

const box = (el: Element, o: DOMRect): Box => {
  const r = el.getBoundingClientRect();
  return { l: r.left - o.left, r: r.right - o.left, t: r.top - o.top, b: r.bottom - o.top, y: (r.top + r.bottom) / 2 - o.top };
};

// A line goes across to the next column, straight down to the next card, or round the side past cards between.
function measureLines(host: HTMLElement, path: Path): Line[] {
  const o = host.getBoundingClientRect();
  const list: Drawn[] = [];
  for (const e of path.edges) {
    const to = host.querySelector(`[data-el="${e.to}"]`);
    if (!to) continue;
    const group = to.closest(".g-block");
    const from = group?.querySelector(`[data-el="ref:${e.from}"]`) ?? host.querySelector(`[data-el="${e.from}"]`);
    if (from) list.push({ from: e.from, to: e.to, near: e.near, A: box(from, o), B: box(to, o), kind: "", yb: 0, x: 0 });
  }
  for (const f of list) {
    const next = Math.abs(f.B.l - f.A.l) < 4 && f.B.t - f.A.b >= -1 && f.B.t - f.A.b < 28;
    f.kind = f.B.l >= f.A.r - 1 ? "across" : next ? "next" : "skip";
    f.yb = f.B.y;
  }
  const into: Record<string, Drawn[]> = {};
  for (const f of list.filter((q) => q.kind !== "next")) (into[f.to] = into[f.to] ?? []).push(f);
  for (const l of Object.values(into)) {
    l.sort((a, b) => a.A.y - b.A.y).forEach((f, i) => (f.yb = f.B.y + (i - (l.length - 1) / 2) * 10));
  }
  const lane: Record<number, number> = {};
  const across = list.filter((f) => f.kind === "across" && Math.abs(f.A.y - f.yb) >= 3).sort((a, b) => b.yb - a.yb);
  for (const f of across) {
    const k = Math.round(f.A.r);
    const i = (lane[k] = lane[k] === undefined ? 0 : lane[k] + 1);
    f.xm = Math.min(f.A.r + 6 + i * 5, f.B.l - 12);
  }
  const skip = list.filter((f) => f.kind === "skip").sort((a, b) => a.B.y - a.A.y - (b.B.y - b.A.y));
  skip.forEach((f, i) => (f.x = Math.min(f.A.l, f.B.l) - 7 - Math.min(i, 2) * 5));
  return list.map((f) => ({ key: f.from + ">" + f.to, near: f.near, d: draw(f).replace(/(\d+\.\d)\d+/g, "$1") }));
}

function draw(f: Drawn): string {
  if (f.kind === "next") return `M ${f.A.l + 18} ${f.A.b} V ${f.B.t - 2}`;
  if (f.kind === "skip") return `M ${f.A.l} ${f.A.y} H ${f.x} V ${f.yb} H ${f.B.l - 2}`;
  if (f.xm === undefined) return `M ${f.A.r} ${f.yb} H ${f.B.l - 2}`;
  return `M ${f.A.r} ${f.A.y} H ${f.xm} V ${f.yb} H ${f.B.l - 2}`;
}

export function Lines({ path }: { path: Path | null }) {
  const ref = useRef<SVGSVGElement>(null);
  const [lines, setLines] = useState<Line[]>([]);
  const measure = () => {
    const host = ref.current?.parentElement;
    const next = host && path ? measureLines(host, path) : [];
    if (JSON.stringify(next) !== JSON.stringify(lines)) setLines(next); // only when they really changed: a set on every pass loops
  };
  useLayoutEffect(measure);
  useEffect(() => {
    const timer = setTimeout(measure, 260);
    window.addEventListener("resize", measure);
    return () => {
      clearTimeout(timer);
      window.removeEventListener("resize", measure);
    };
  });
  return (
    <svg ref={ref} className="links">
      <defs>
        <marker id="arr-near" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="5" markerHeight="5" orient="auto">
          <path d="M0.5 0.5 L7.5 4 L0.5 7.5 Z" fill="var(--other-text-highlight)" />
        </marker>
        <marker id="arr-far" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="5" markerHeight="5" orient="auto">
          <path d="M0.5 0.5 L7.5 4 L0.5 7.5 Z" fill="var(--other-text-subtle)" />
        </marker>
      </defs>
      {lines.map((p) => (
        <path key={p.key} className={"link" + (p.near ? " near" : "")} d={p.d} markerEnd={`url(#arr-${p.near ? "near" : "far"})`} />
      ))}
    </svg>
  );
}
