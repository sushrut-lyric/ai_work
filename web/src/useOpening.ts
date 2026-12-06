// Where the page looks on its own: a large note opens folded, a visual the agent made is shown,
// and the two ways the builder opens a card (open it, or open it on Explore).
import { useEffect, useRef } from "react";

import { openNote } from "./api";
import { find, groupOf } from "./page/elements";
import type { ChatItem, NoteView } from "./types";
import type { useView } from "./useView";

const LARGE_NOTE = 12; // a note with more steps than this opens with its groups closed

export function useOpening(note: NoteView | null, view: ReturnType<typeof useView>, last: ChatItem | undefined) {
  const open = (id: string) => {
    const found = note ? find(note, id) : null;
    view.open(id, note && found ? groupOf(note, found)?.id : undefined);
  };
  const explore = (id: string) => {
    open(id);
    view.setTab("explore");
    view.setFolded(false);
  };

  const closedFor = useRef<string | null>(null); // the note whose groups were closed when it first showed
  useEffect(() => {
    if (!note || note.status === "building" || closedFor.current === openNote.current()) return;
    closedFor.current = openNote.current();
    if (note.steps.length > LARGE_NOTE) view.setShut(note.groups.map((g) => g.id)); // a large note reads at a glance
  }, [note, view]);

  const seen = useRef<number | null>(null); // the last ask this page has shown done
  useEffect(() => {
    if (!last) return;
    if (seen.current === null) {
      seen.current = last.status === "running" ? -1 : last.id; // what was done before the page opened is not opened again
      return;
    }
    if (last.status === "running" || seen.current === last.id) return;
    seen.current = last.id;
    const made = last.result && "visuals" in last.result ? last.result.visuals : undefined;
    if (made?.length) explore(made[made.length - 1].on); // a visual the agent added: show it where it is
  });
  return { open, explore };
}
