// One card for a step or an output: a name, then a tag and one grey line of facts.
import { Tooltip } from "@mantine/core";

import { fmt, plural } from "../base/format";
import type { OutputView, StepView } from "../types";
import { CardMarks, wasRows } from "./CardMarks";
import { classes, followFact, handlers, type Look } from "./look";
import { TAG_HELP, TAGS } from "./tags";

function facts(state: string, rows: number | null, removed: number): string {
  if (state === "planned") return "";
  if (state === "running") return "running";
  if (state === "failed" || rows === null) return "failed";
  return `${plural(rows, "row")}${removed ? ` · ${fmt(removed)} removed` : ""}`;
}

/** A step. `fromGroup` draws it as a reference card in the group of a step that reads it. */
export function StepCard({ step, look, fromGroup }: { step: StepView; look: Look; fromGroup?: string }) {
  const { state, rows } = step.run;
  const base = state === "planned" ? "plan" : state === "running" ? "run" : "";
  const el = (fromGroup ? "ref:" : "") + step.id;
  return (
    <div data-el={el} className={classes(look, step.id, base, fromGroup !== undefined, step.mark)} {...handlers(look, step.id)}>
      <div className="r1">
        <span className="t">{look.names === "desc" ? step.title : step.table}</span>
        <span className="mk">{fromGroup === undefined && <CardMarks look={look} id={step.id} mark={step.mark} ready={state !== "planned" && step.mark !== "deleted"} />}</span>
      </div>
      <div className="r2">
        <Tooltip label={TAG_HELP[step.tag]} withArrow openDelay={300}>
          <span className={"k-tag" + (state === "planned" ? " solo" : "")}>{TAGS[step.tag]}</span>
        </Tooltip>
        <span className="k-meta num">
          {fromGroup !== undefined ? `from ${fromGroup}` : followFact(look, step.id, step.id, rows) ?? facts(state, rows, step.removed) + wasRows(step.was, rows, fmt)}
        </span>
      </div>
    </div>
  );
}

export function OutputCard({ output, step, look }: { output: OutputView; step: StepView; look: Look }) {
  const rows = output.run.rows;
  const waiting = rows === null || step.run.state === "planned" || step.run.state === "running";
  return (
    <div data-el={output.id} className={classes(look, output.id, "out" + (waiting ? " plan" : ""), false, output.mark)} {...handlers(look, output.id)}>
      <div className="r1">
        <span className="t">{look.names === "desc" ? output.name : step.table}</span>
        <span className="mk">
          <CardMarks look={look} id={output.id} mark={output.mark} ready={!waiting && output.mark !== "deleted"} />
        </span>
      </div>
      <div className="r2">
        <span className="k-meta num">{waiting ? "" : followFact(look, output.id, step.id, rows) ?? plural(rows, "row") + wasRows(output.was, rows, fmt) + (output.compare && !output.compare.same && !output.was ? " · rows changed" : "")}</span>
      </div>
    </div>
  );
}
