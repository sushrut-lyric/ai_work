// What a card is: an input, a step or an output, found by id in the view, and what it is called.
import type { Attached, CheckView, GroupView, InputView, NoteView, OutputView, StepView } from "../types";

export type Names = "desc" | "table";
export type El =
  | { kind: "input"; id: string; x: InputView }
  | { kind: "step"; id: string; x: StepView }
  | { kind: "output"; id: string; x: OutputView; step: StepView }
  | { kind: "check"; id: string; x: CheckView };

export function find(note: NoteView, id: string): El | null {
  const input = note.inputs.find((t) => t.id === id);
  if (input) return { kind: "input", id, x: input };
  const step = note.steps.find((s) => s.id === id);
  if (step) return { kind: "step", id, x: step };
  const check = note.checks.find((c) => c.id === id);
  if (check) return { kind: "check", id, x: check };
  const output = note.outputs.find((o) => o.id === id);
  const behind = output && note.steps.find((s) => s.id === output.step);
  return output && behind ? { kind: "output", id, x: output, step: behind } : null;
}

/** What the card is called now: what it does, or the table it makes. */
export function label(el: El, names: Names): string {
  if (el.kind === "check") return el.x.title; // a rule has one name, whatever Show says
  if (el.kind === "input") return names === "desc" ? el.x.name : el.x.table;
  if (el.kind === "step") return names === "desc" ? el.x.title : el.x.table;
  return names === "desc" ? el.x.name : el.step.table;
}

/** The other name, shown under the title in Details. */
export function otherName(el: El, names: Names): string {
  if (el.kind === "check") return "";
  if (el.kind === "input") return names === "desc" ? el.x.table : el.x.name;
  if (el.kind === "step") return names === "desc" ? el.x.table : el.x.title;
  return names === "desc" ? el.step.table : el.x.name;
}

/** The group a step or an output sits in. */
export function groupOf(note: NoteView, el: El): GroupView | null {
  if (el.kind === "input") return null;
  if (el.kind === "check") {
    const on = find(note, el.x.on);
    return on && on.kind !== "check" ? groupOf(note, on) : null;
  }
  const step = el.kind === "step" ? el.id : el.x.step;
  return note.groups.find((g) => g.steps.includes(step)) ?? null;
}

/** Where a card stands in the run. An input is there already, an output stands where its step does. */
export function stateOf(el: El): StepView["run"]["state"] | CheckView["run"]["state"] {
  if (el.kind === "input") return "ran";
  return el.kind === "output" ? el.step.run.state : el.x.run.state;
}

const KIND_WORD = { input: "Input", step: "Step", output: "Output", check: "Check" } as const;

/** What @ on a card or a group attaches: its id and type, and a label for the chip. */
/** The titles of the steps that read an input, from the server's `read_by` (G5). */
export function readersOf(note: NoteView | null, id: string): string[] {
  const input = note?.inputs.find((i) => i.id === id);
  const title = (r: string) => note?.steps.find((x) => x.id === r)?.title ?? note?.checks.find((x) => x.id === r)?.title ?? r;
  return (input?.read_by ?? []).map(title);
}

export function refOf(note: NoteView, id: string, names: Names): Attached {
  const group = note.groups.find((g) => g.id === id);
  if (group) return { key: id, type: "group", id, label: `Group: ${group.name}` };
  const el = find(note, id);
  if (!el) return { key: id, type: "step", id, label: id };
  return { key: id, type: el.kind, id, label: `${KIND_WORD[el.kind]}: ${label(el, names)}` };
}

/** What @ on line n of a step's How attaches. */
export function refLine(step: StepView, n: number): Attached {
  return { key: `${step.id}:${n}`, type: "line", id: step.id, label: `Line ${n} of ${step.title}` };
}
