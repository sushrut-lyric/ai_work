// How a card answers the pointer and a click: its classes, and the handlers that move the lines.
import type { Attached, FollowedAt, Mark } from "../types";
import { fmt, plural } from "../base/format";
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

/** × on an input card: null while a draft waits or the agent works. */
export type TablesLook = { remove: (id: string, name: string) => void; readers: (id: string) => string[] };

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
  tables: TablesLook | null;
  fresh: Record<string, Mark> | null; // after Accept, the marks the draft had (G9)
  follow: FollowLook | null; // while a row or a filter is followed back
};

/** What is followed: the card it started on, and by card upstream what the server found. */
export type FollowLook = { shown: string; start: string; filter: boolean; check: boolean; at: Record<string, FollowedAt> }; // start: the step behind shown

/** The follow fact of a card in place of its count, or null when nothing is followed into it.
`table` is the card whose table it is: an output is its step. */
export function followFact(look: Look, id: string, table: string, rows: number | null): string | null {
  const f = look.follow;
  if (!f) return null;
  if (id === f.shown || table === f.start) return f.filter ? "The rows you follow" : "The row you follow";
  const at = f.at[table];
  if (!at) return f.check ? "Not read by the check" : null;
  if (at.stop !== undefined) return "Not followed";
  return `${fmt(at.total)} of ${plural(rows ?? 0, "row")}`;
}

/** The mark a card wears: its own in a draft, else the one kept after Accept. */
export function shownMark(look: Look, id: string, mark: Mark | null, ref = false): Mark | null {
  if (look.draft) return mark;
  return ref ? null : look.fresh?.[id] ?? null;
}

export function classes(look: Look, id: string, base: string, ref: boolean, mark: Mark | null = null): string {
  const onPath =
    look.path && id !== look.focus && (look.path.up.has(id) || look.path.down.has(id));
  return [
    "k-card",
    base,
    !ref && look.sel === id ? "sel" : "",
    ref ? "ref" : "",
    shownMark(look, id, mark, ref) ? `pend ${shownMark(look, id, mark, ref)}` : "",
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
