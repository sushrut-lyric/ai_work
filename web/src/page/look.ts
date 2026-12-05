// How a card answers the pointer and a click: its classes, and the handlers that move the lines.
import type { Attached, Mark } from "../types";
import type { Names } from "./elements";
import type { Path } from "./path";

/** @ on cards: what is attached now, how to attach or take out one, and the item for a card. */
export type AtLook = { keys: string[]; toggle: (item: Attached) => void; refOf: (id: string) => Attached };

export type Look = {
  names: Names;
  sel: string | null;
  focus: string | null; // the card under the pointer, else the selected one: its lines are drawn
  peek: string | null; // the card a link in Details points at
  path: Path | null;
  onOpen: (id: string) => void;
  onHover: (id: string | null) => void;
  draft: boolean; // the page shows a draft: cards carry their marks
  at: AtLook | null; // null while an ask cannot be sent
};

export function classes(look: Look, id: string, base: string, ref: boolean, mark: Mark | null = null): string {
  const onPath =
    look.path && id !== look.focus && (look.path.up.has(id) || look.path.down.has(id));
  return [
    "k-card",
    base,
    !ref && look.sel === id ? "sel" : "",
    ref ? "ref" : "",
    look.draft && mark ? `pend ${mark}` : "",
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
