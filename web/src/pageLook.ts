// How the cards look and what they do, worked out once per draw from the page's state: what is
// selected and hovered, @, the menus, the marks a change left, the × on a table, what is followed.
import { find, label, readersOf, refOf } from "./page/elements";
import type { AtLook, EditLook, Look } from "./page/look";
import { pathOf } from "./page/path";
import type { Attached, Mark, NoteView } from "./types";
import { followLook, type Followed } from "./useFollow";
import type { useView } from "./useView";

type Props = {
  view: ReturnType<typeof useView>;
  note: NoteView | null; // the draft while one waits
  draft: boolean;
  busy: boolean;
  att: Attached[];
  toggleAtt: (item: Attached) => void;
  open: (id: string) => void;
  edit: EditLook | null;
  marks: Record<string, Mark> | null;
  deleteTable: (id: string, name: string) => void;
  follow: Followed | null;
};

/** @ on cards and visuals: null while an ask cannot be sent. */
export function atLookOf({ view, note, busy, att, toggleAtt }: Props): AtLook | null {
  if (note === null || note.status === "building" || busy) return null;
  return { keys: att.map((a) => a.key), toggle: toggleAtt, refOf: (id: string) => refOf(note, id, view.names) };
}

export function lookOf(p: Props): Look {
  const { view, note, draft, busy } = p;
  const focus = view.hov ?? view.sel;
  return {
    names: view.names,
    sel: view.sel,
    focus,
    peek: view.peek,
    path: note && focus ? pathOf(note.edges, focus) : null,
    onOpen: p.open,
    onHover: view.setHov,
    draft,
    at: atLookOf(p),
    edit: p.edit,
    fresh: draft ? null : p.marks,
    tables: busy || draft ? null : { remove: p.deleteTable, readers: (id) => readersOf(note, id) },
    follow: followLook(p.follow, note),
  };
}

/** A card's name as the page shows it, or its id when the note has no such card. */
export const nameIn = (note: NoteView | null, view: ReturnType<typeof useView>) => (id: string) => {
  const found = note ? find(note, id) : null;
  return found ? label(found, view.names) : id;
};
