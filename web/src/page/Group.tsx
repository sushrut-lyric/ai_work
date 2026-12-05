// One group: the steps an output needs, the tables they read, and the output. Open, or folded to three lines.
import { Tooltip } from "@mantine/core";

import { Sub } from "../base/parts";
import { plural } from "../base/format";
import { I } from "../base/icons";
import { At, MarkCounts } from "../base/marks";
import type { CheckView, GroupView, NoteView } from "../types";
import { Card } from "./Card";
import { CheckCard, checkTally } from "./CheckCard";
import { find, label } from "./elements";
import type { Look } from "./look";
import { OutputCard, StepCard } from "./StepCard";
import { TAGS } from "./tags";

type Props = {
  note: NoteView;
  group: GroupView;
  look: Look;
  shut: boolean;
  onToggle: () => void;
  showChecks: boolean;
  onAddCheck: () => void;
};

/** The checks that guard a step, or an output made by it. */
function checksAt(note: NoteView, group: GroupView, stepId: string): CheckView[] {
  const outs = note.outputs.filter((o) => group.outputs.includes(o.id));
  return note.checks.filter((c) => c.on === stepId || outs.some((o) => o.id === c.on && o.step === stepId));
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

function Head({ note, group, look, shut, onToggle }: Pick<Props, "note" | "group" | "look" | "shut" | "onToggle">) {
  const c = marksOf(note, group);
  return (
    <div className="disc g-label" onClick={onToggle}>
      <Sub n={shut ? "chevronRight" : "chevDown"} s={12} />
      <span className="nm">{group.name}</span>
      {look.draft && c.added + c.modified + c.deleted > 0 && <MarkCounts c={c} />}
      {look.at && <At item={look.at.refOf(group.id)} on={look.at.keys.includes(group.id)} onToggle={look.at.toggle} />}
    </div>
  );
}

function Folded({ note, group, look, onToggle, showChecks }: Omit<Props, "shut" | "onAddCheck">) {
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

export function Group({ note, group, look, shut, onToggle, showChecks, onAddCheck }: Props) {
  if (shut) return <Folded note={note} group={group} look={look} onToggle={onToggle} showChecks={showChecks} />;
  const steps = group.steps.flatMap((id) => note.steps.filter((s) => s.id === id));
  const n = steps.length;
  const rowOf = (id: string) => group.steps.indexOf(id) + 1;
  const outs = note.outputs.filter((o) => group.outputs.includes(o.id));
  const inputs = note.inputs.filter((t) => group.inputs.includes(t.id));
  const refs = group.refs.flatMap((id) => note.steps.filter((s) => s.id === id));
  const groupOf = (id: string) => note.groups.find((g) => g.steps.includes(id))?.name ?? "";
  return (
    <div id={"g-" + group.id} className="g-block open">
      <Head note={note} group={group} look={look} shut={false} onToggle={onToggle} />
      <div className={"g-grid" + (showChecks ? " tc-split" : "")} style={{ gridTemplateRows: `repeat(${n}, auto) auto 1fr` }}>
        <div className="g-imp" style={{ gridColumn: 1, gridRow: `1 / span ${n + 2}` }}>
          {inputs.map((t) => (
            <Card key={t.id} table={t} look={look} />
          ))}
          {refs.map((s) => (
            <StepCard key={"r" + s.id} step={s} look={look} ref={groupOf(s.id)} />
          ))}
        </div>
        {steps.map((s) => (
          <div key={"b" + s.id} className="g-band" style={{ gridColumn: showChecks ? "3 / 8" : "3 / 6", gridRow: rowOf(s.id) }} />
        ))}
        {steps.map((s) => (
          <div key={s.id} className="g-cell" style={{ gridColumn: 3, gridRow: rowOf(s.id) }}>
            <StepCard step={s} look={look} />
          </div>
        ))}
        {outs.map((o) => (
          <div key={o.id} className="g-cell g-out" style={{ gridColumn: 5, gridRow: rowOf(o.step) }}>
            <OutputCard output={o} step={steps.find((s) => s.id === o.step) ?? steps[0]} look={look} />
          </div>
        ))}
        {showChecks &&
          steps
            .filter((s) => checksAt(note, group, s.id).length)
            .map((s) => (
              <div key={"c" + s.id} className="g-cell tc px-tc" style={{ gridColumn: 7, gridRow: rowOf(s.id) }}>
                <div className="tlist">
                  {checksAt(note, group, s.id).map((c) => (
                    <CheckCard key={c.id} check={c} look={look} />
                  ))}
                </div>
              </div>
            ))}
        {showChecks && (
          <div className="g-cell px-slot px-tc" style={{ gridColumn: 7, gridRow: n + 1 }}>
            <Tooltip label="Say what must be true, in words. The agent writes the query and runs it" withArrow openDelay={400} multiline w={230}>
              <button
                id={"add-check-" + group.id}
                className="add-logic slim quiet"
                onClick={(e) => {
                  e.stopPropagation();
                  onAddCheck();
                }}
              >
                <I n="plus" s={12} />
                Add check
              </button>
            </Tooltip>
          </div>
        )}
      </div>
    </div>
  );
}
