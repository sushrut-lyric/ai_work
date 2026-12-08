// What a builder can do to a built note, and the toast that says what they just did, with Undo.
// One rule (POC-PLAN 5.7): if it changes a result or SQL that something reads, it is an ask and
// comes back as a draft. If it changes nothing else, it happens at once, with Undo.
import { useEffect, useState } from "react";

import { find, refOf, type Names } from "./page/elements";
import type { EditLook, MenuItem } from "./page/look";
import type { Attached, NoteView } from "./types";
import type { useServer } from "./useServer";

type Server = ReturnType<typeof useServer>;
export type Told = { id: number; t: string; undo?: (() => void) | null };

type Props = {
  server: Server;
  note: NoteView | null;
  canEdit: boolean; // a built note, no draft waiting, the agent not working
  names: Names;
  prefill: (text: string, at: Attached[]) => void;
  onGone: () => void; // the selected card is no longer there
};

export function useEdit({ server, note, canEdit, names, prefill, onGone }: Props) {
  const [told, setTold] = useState<Told | null>(null);
  const [menu, setMenu] = useState<string | null>(null);
  const [running, setRunning] = useState(false); // a press of Run, until it answers
  useEffect(() => {
    const close = () => setMenu(null); // a click anywhere else closes the open menu
    window.addEventListener("click", close);
    return () => window.removeEventListener("click", close);
  }, []);
  const say = (t: string, undo?: (() => void) | null) => setTold({ id: Date.now(), t, undo });

  const rename = async (id: string, name: string, was: string) => {
    const done = await server.rename(id, name);
    if (done) say(`Renamed to "${name}"`, () => void server.rename(id, was));
    return Boolean(done);
  };
  const removeCheck = async (id: string, title: string) => {
    onGone();
    if (await server.removeCheck(id)) say(`Check "${title}" removed`, () => void server.undo());
  };
  const deleteTable = async (id: string, name: string) => {
    onGone();
    if (await server.remove(id)) say(`Table "${name}" deleted.`, () => void server.restoreTable(id));
  };

  const menuFor = (id: string): MenuItem[] => {
    const el = note ? find(note, id) : null;
    if (!note || !el) return [];
    const ask = (t: string) => prefill(t, [refOf(note, id, names)]);
    const check = { t: "Add a check on this", agent: true, do: () => ask("Add a check: ") };
    if (el.kind === "step")
      return [
        { t: "Add a step after this", agent: true, do: () => ask(`Add a step after "${el.x.title}" that `) },
        check,
        "-",
        { t: "Delete", agent: true, do: () => ask(`Delete the step "${el.x.title}".`) },
      ];
    if (el.kind === "output")
      return [check, "-", { t: "Stop saving this output", agent: true, do: () => ask(`Stop saving the output "${el.x.name}".`) }];
    if (el.kind === "check")
      return [
        { t: "Change what it checks", agent: true, do: () => ask("Change this check so that ") },
        "-",
        { t: "Remove", do: () => void removeCheck(id, el.x.title) },
      ];
    return [
      { t: "Use another table instead", agent: true, do: () => ask(`Use another table instead of "${el.x.name}": `) },
      "-",
      { t: "Delete", off: el.x.used ? "A step reads this table" : null, do: () => void deleteTable(id, el.x.name) },
    ];
  };

  const edit: EditLook | null = canEdit
    ? { prefill, menuFor, rename, menu, setMenu }
    : null;
  const decide = async (accept: boolean) => {
    const version = await (accept ? server.accept() : server.reject());
    if (version) say(accept ? `Version ${version} is current.` : "Draft rejected. The note is as it was.");
  };
  const plan = async (build: boolean) => {
    const done = await (build ? server.buildPlan() : server.discardPlan());
    if (done) say(build ? "The plan is built." : "Plan discarded. Nothing was built.");
  };
  const undo = async () => {
    const back = await server.undo();
    if (back) {
      onGone();
      say(`Back on version ${back}.`);
    }
  };
  const run = async () => {
    setRunning(true);
    try {
      await server.run(); // what moved shows in the chat, written by the server
    } finally {
      setRunning(false);
    }
  };
  const makeCurrent = async (n: number) => {
    setRunning(true);
    try {
      if (await server.makeCurrent(n)) onGone(); // the chat says what happened, written by the server
    } finally {
      setRunning(false);
    }
  };
  return { edit, told, say, clear: () => setTold(null), rename, deleteTable, decide, plan, undo, run, running, makeCurrent };
}
