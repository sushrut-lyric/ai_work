// Find, in the title: a search over the note's inputs, steps, outputs, checks and the tables they make.
import { Autocomplete, Tooltip } from "@mantine/core";
import { useState } from "react";

import { I } from "../base/icons";
import type { NoteView } from "../types";

const KIND_WORD = { input: "Input", step: "Step", output: "Output", check: "Check" };
const SHOWN = 8;

type Hit = { label: string; id: string };

/** Every card twice where it has a table: once by what it is called, once by its table name. */
export function hitsOf(note: NoteView): Hit[] {
  const steps = new Map(note.steps.map((s) => [s.id, s]));
  return [
    ...note.inputs.flatMap((t) => [{ label: `${KIND_WORD.input} · ${t.name}`, id: t.id }, { label: `Table · ${t.table}`, id: t.id }]),
    ...note.steps.flatMap((s) => [{ label: `${KIND_WORD.step} · ${s.title}`, id: s.id }, { label: `Table · ${s.table}`, id: s.id }]),
    ...note.outputs.flatMap((o) => {
      const table = steps.get(o.step)?.table;
      return [{ label: `${KIND_WORD.output} · ${o.name}`, id: o.id }, ...(table ? [{ label: `Table · ${table}`, id: o.id }] : [])];
    }),
    ...note.checks.map((c) => ({ label: `${KIND_WORD.check} · ${c.title}`, id: c.id })),
  ];
}

export function Find({ note, onOpen }: { note: NoteView; onOpen: (id: string) => void }) {
  const [shown, setShown] = useState(false);
  const [q, setQ] = useState("");
  const hits = hitsOf(note);
  const pick = (value: string) => {
    const hit = hits.find((h) => h.label === value);
    setQ("");
    setShown(false);
    if (!hit) return;
    onOpen(hit.id);
    // the card is drawn once its group opens: scroll after that
    setTimeout(() => document.querySelector(`[data-el="${hit.id}"]`)?.scrollIntoView({ block: "center", behavior: "smooth" }), 60);
  };
  return (
    <>
      {shown && (
        <Autocomplete
          id="find"
          size="xs"
          w={280}
          autoFocus
          placeholder="Find a step, a table, a check"
          value={q}
          onChange={setQ}
          data={[...new Set(hits.map((h) => h.label))]}
          limit={SHOWN}
          onOptionSubmit={pick}
          onBlur={() => setTimeout(() => setShown(false), 150)}
        />
      )}
      <Tooltip label="Find" withArrow>
        <button id="find-btn" className="iconbtn" onClick={() => setShown(!shown)}>
          <I n="search" s={14} />
        </button>
      </Tooltip>
    </>
  );
}
