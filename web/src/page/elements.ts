// What a card is: an input, a step or an output, found by id in the view, and what it is called.
import type { InputView, NoteView, OutputView, StepView } from "../types";

export type Names = "desc" | "table";
export type El =
  | { kind: "input"; id: string; x: InputView }
  | { kind: "step"; id: string; x: StepView }
  | { kind: "output"; id: string; x: OutputView; step: StepView };

export function find(note: NoteView, id: string): El | null {
  const input = note.inputs.find((t) => t.id === id);
  if (input) return { kind: "input", id, x: input };
  const step = note.steps.find((s) => s.id === id);
  if (step) return { kind: "step", id, x: step };
  const output = note.outputs.find((o) => o.id === id);
  const behind = output && note.steps.find((s) => s.id === output.step);
  return output && behind ? { kind: "output", id, x: output, step: behind } : null;
}

/** What the card is called now: what it does, or the table it makes. */
export function label(el: El, names: Names): string {
  if (el.kind === "input") return names === "desc" ? el.x.name : el.x.table;
  if (el.kind === "step") return names === "desc" ? el.x.title : el.x.table;
  return names === "desc" ? el.x.name : el.step.table;
}

/** The other name, shown under the title in Details. */
export function otherName(el: El, names: Names): string {
  if (el.kind === "input") return names === "desc" ? el.x.table : el.x.name;
  if (el.kind === "step") return names === "desc" ? el.x.table : el.x.title;
  return names === "desc" ? el.step.table : el.x.name;
}

/** The group a step or an output sits in. */
export function groupOf(note: NoteView, el: El) {
  if (el.kind === "input") return null;
  const step = el.kind === "step" ? el.id : el.x.step;
  return note.groups.find((g) => g.steps.includes(step)) ?? null;
}
