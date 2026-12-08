// The head of a group, a group folded to three lines, and the checks that guard each step.
import { Editable } from "../base/Editable";
import { Sub } from "../base/parts";
import { plural } from "../base/format";
import { At, MarkCounts } from "../base/marks";
import type { CheckView, GroupView, NoteView } from "../types";
import { checkTally } from "./CheckCard";
import { find, label } from "./elements";
import { LOOSE, type Look } from "./look";
import { TAGS } from "./tags";

type Props = {
  note: NoteView;
  group: GroupView;
  look: Look;
  shut: boolean;
  onToggle: () => void;
  showChecks: boolean;
};

/** The checks that guard a step, or an output made by it. */
export function checksAt(note: NoteView, group: GroupView, stepId: string): CheckView[] {
  const outs = note.outputs.filter((o) => group.outputs.includes(o.id));
  const at = (c: CheckView) => c.at ?? c.on; // the server places it; a draft view read before G12 may not
  return note.checks.filter((c) => at(c) === stepId || outs.some((o) => o.id === at(c) && o.step === stepId));
}

/** Cards of the group a draft added, modified or deleted. */
function marksOf(note: NoteView, group: GroupView) {
  const outs = note.outputs.filter((o) => group.outputs.includes(o.id));
  const cards = [
    ...note.steps.filter((s) => group.steps.includes(s.id)),
    ...outs,
    ...group.steps.flatMap((id) => checksAt(note, group, id)),
  ];
  const c = { added: 0, modified: 0, deleted: 0 };
  cards.forEach((x) => {
    if (x.mark) c[x.mark] += 1;
  });
  return c;
}

export function Head({ note, group, look, shut, onToggle }: Pick<Props, "note" | "group" | "look" | "shut" | "onToggle">) {
  const c = marksOf(note, group);
  return (
    <div className="disc g-label" onClick={onToggle}>
      <Sub n={shut ? "chevronRight" : "chevDown"} s={12} />
      <span className="nm">
        <Editable
          id={"name-" + group.id}
          value={group.name}
          can={look.edit !== null && group.id !== LOOSE}
          hint="Click to rename the group. A name changes no result"
          onSave={(name) => look.edit?.rename(group.id, name, group.name)}
        />
      </span>
      {look.draft && c.added + c.modified + c.deleted > 0 && <MarkCounts c={c} />}
      {look.at && <At item={look.at.refOf(group.id)} on={look.at.keys.includes(group.id)} onToggle={look.at.toggle} />}
    </div>
  );
}

export function Folded({ note, group, look, onToggle, showChecks }: Omit<Props, "shut">) {
  const steps = group.steps.map((id) => note.steps.find((s) => s.id === id)).filter((s) => s !== undefined);
  const mix = Object.keys(TAGS)
    .map((t) => [t, steps.filter((s) => s.tag === t).length] as const)
    .filter(([, n]) => n);
  const outs = note.outputs.filter((o) => group.outputs.includes(o.id));
  const mine = group.steps.flatMap((id) => checksAt(note, group, id));
  const text = (id: string) => {
    const el = find(note, id);
    return el ? label(el, look.names) : id;
  };
  return (
    <div id={"g-" + group.id} className="g-block">
      <Head note={note} group={group} look={look} shut onToggle={onToggle} />
      <div className={"g-grid shut" + (showChecks ? " tc-split" : "")}>
        <div className="g-sum names" style={{ gridColumn: 1 }}>
          {[...group.inputs, ...group.refs].map((id) => (
            <button key={id} className="k-link" onClick={() => look.onOpen(id)}>
              {text(id)}
            </button>
          ))}
        </div>
        <div className="g-sum" style={{ gridColumn: 3 }}>
          <div>{plural(steps.length, "step")}</div>
          <div>{mix.map(([t, n]) => `${TAGS[t as keyof typeof TAGS]}${n > 1 ? " " + n : ""}`).join(" · ")}</div>
        </div>
        <div className="g-save" style={{ gridColumn: 5 }}>
          {outs.map((o) => (
            <button key={o.id} className="k-link" onClick={() => look.onOpen(o.id)}>
              {text(o.id)}
            </button>
          ))}
        </div>
        {showChecks && (
          <div className="g-sum px-tc" style={{ gridColumn: 7 }}>
            <div>{plural(mine.length, "check")}</div>
            {mine.length > 0 && <div>{checkTally(mine)}</div>}
          </div>
        )}
      </div>
    </div>
  );
}

