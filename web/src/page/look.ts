// How a card answers the pointer and a click: its classes, and the handlers that move the lines.
import type { Names } from "./elements";
import type { Path } from "./path";

export type Look = {
  names: Names;
  sel: string | null;
  focus: string | null; // the card under the pointer, else the selected one: its lines are drawn
  peek: string | null; // the card a link in Details points at
  path: Path | null;
  onOpen: (id: string) => void;
  onHover: (id: string | null) => void;
};

export function classes(look: Look, id: string, base: string, ref: boolean): string {
  const onPath =
    look.path && id !== look.focus && (look.path.up.has(id) || look.path.down.has(id));
  return [
    "k-card",
    base,
    !ref && look.sel === id ? "sel" : "",
    ref ? "ref" : "",
    onPath ? "onp" : "",
    look.peek === id ? "peek" : "",
  ]
    .filter(Boolean)
    .join(" ");
}

export function handlers(look: Look, id: string) {
  return {
    onClick: (e: { stopPropagation: () => void }) => {
      e.stopPropagation();
      look.onOpen(id);
    },
    onMouseEnter: () => look.onHover(id),
    onMouseLeave: () => look.onHover(null),
  };
}
