// The notes of the workspace, top right of the title: open one, make a new one, delete this one.
import { useEffect, useState } from "react";

import { I } from "../base/icons";
import type { NoteItem } from "../types";

type Props = {
  notes: NoteItem[];
  current: string;
  onShow: () => void; // the list is read again each time the menu opens
  onPick: (id: string) => void;
  onNew: () => void;
  onDelete: () => void;
  busy: boolean;
};

export function NotesMenu({ notes, current, onShow, onPick, onNew, onDelete, busy }: Props) {
  const [open, setOpen] = useState(false);
  useEffect(() => {
    const close = () => setOpen(false);
    window.addEventListener("click", close);
    return () => window.removeEventListener("click", close);
  }, []);
  const pick = (act: () => void) => () => {
    setOpen(false);
    act();
  };
  return (
    <span className="more-w">
      <button
        id="notes-btn"
        className="k-link k-meta"
        onClick={(e) => {
          e.stopPropagation();
          if (!open) onShow();
          setOpen(!open);
        }}
      >
        Notes
        <I n="chevDown" s={11} />
      </button>
      {open && (
        <div className="menu px-notes" onClick={(e) => e.stopPropagation()}>
          {notes.map((n) => (
            <button key={n.id} className="mi" disabled={busy} onClick={pick(() => onPick(n.id))}>
              <span>{n.title}</span>
              {n.id === current && (
                <span className="via">
                  <I n="tick" s={11} />
                </span>
              )}
            </button>
          ))}
          <div className="sep" />
          <button id="new-note" className="mi" disabled={busy} onClick={pick(onNew)}>
            <span>New note</span>
            <span className="via">
              <I n="plus" s={11} />
            </span>
          </button>
          <button id="delete-note" className="mi" disabled={busy || notes.length < 2} onClick={pick(onDelete)}>
            <span>Delete this note</span>
          </button>
        </div>
      )}
    </span>
  );
}
