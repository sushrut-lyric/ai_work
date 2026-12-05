// How a card answers the pointer and a click: its classes, and the handlers that move the lines.
import type { Attached, Mark } from "../types";
import type { Names } from "./elements";
import type { Path } from "./path";

/** @ on cards: what is attached now, how to attach or take out one, and the item for a card. */
export type AtLook = { keys: string[]; toggle: (item: Attached) => void; refOf: (id: string) => Attached };

/** The group of steps no output needs (api/notes/view.py). It has no name to change and no slots. */
export const LOOSE = "g0";

/** One item of a card's menu. An item marked agent pre-fills an ask; the rest happen at once. */
export type MenuItem = { t: string; do: () => void; off?: string | null; agent?: boolean } | "-";

/** What a builder can do to a built note: null while a draft waits, the agent works or a version builds. */
export type EditLook = {
  prefill: (text: string, at: Attached[]) => void;
  menuFor: (id: string) => MenuItem[];
  rename: (id: string, name: string, was: string) => Promise<boolean>;
  menu: string | null; // the menu open now
  setMenu: (id: string | null) => void;
};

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
  edit: EditLook | null;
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
