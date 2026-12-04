// Everything upstream and downstream of one card, for the lines. Direct links are the near ones.
import type { Edge } from "../types";

export type Path = { up: Set<string>; down: Set<string>; edges: (Edge & { near: boolean })[] };

export function pathOf(edges: Edge[], id: string): Path {
  const up = new Set([id]);
  const down = new Set([id]);
  let grew = true;
  while (grew) {
    grew = false;
    for (const e of edges) {
      if (up.has(e.to) && !up.has(e.from)) {
        up.add(e.from);
        grew = true;
      }
      if (down.has(e.from) && !down.has(e.to)) {
        down.add(e.to);
        grew = true;
      }
    }
  }
  const inside = edges.filter((e) => (up.has(e.from) && up.has(e.to)) || (down.has(e.from) && down.has(e.to)));
  return { up, down, edges: inside.map((e) => ({ ...e, near: e.from === id || e.to === id })) };
}
