// One card for a step or an output: a name, then a tag and one grey line of facts.
import { Tooltip } from "@mantine/core";

import { fmt, plural } from "../base/format";
import type { OutputView, StepView, Tag } from "../types";
import type { Names } from "./Card";

const TAGS: Record<Tag, string> = {
  clean: "Clean",
  filter: "Filter",
  join: "Join",
  union: "Union",
  aggregate: "Aggregate",
  calculate: "Calculate",
};
const TAG_HELP: Record<Tag, string> = {
  clean: "Fixes names, types or spellings. Rows stay the same.",
  filter: "Keeps some rows and drops the rest.",
  join: "Joins another table to add columns.",
  union: "Stacks tables on top of each other.",
  aggregate: "Groups rows and aggregates them.",
  calculate: "Works out new columns from the ones it has.",
};

function facts(state: string, rows: number | null, removed: number): string {
  if (state === "planned") return "";
  if (state === "running") return "running";
  if (state === "failed" || rows === null) return "failed";
  return `${plural(rows, "row")}${removed ? ` · ${fmt(removed)} removed` : ""}`;
}

export function StepCard({ step, names }: { step: StepView; names: Names }) {
  const { state, rows } = step.run;
  const cls = "k-card" + (state === "planned" ? " plan" : state === "running" ? " run" : "");
  return (
    <div data-el={step.id} className={cls}>
      <div className="r1">
        <span className="t">{names === "desc" ? step.title : step.table}</span>
        <span className="mk" />
      </div>
      <div className="r2">
        <Tooltip label={TAG_HELP[step.tag]} withArrow openDelay={300}>
          <span className={"k-tag" + (state === "planned" ? " solo" : "")}>{TAGS[step.tag]}</span>
        </Tooltip>
        <span className="k-meta num">{facts(state, rows, step.removed)}</span>
      </div>
    </div>
  );
}

export function OutputCard({ output, state, tableOf, names }: {
  output: OutputView;
  state: string;
  tableOf: string;
  names: Names;
}) {
  const rows = output.run.rows;
  const waiting = rows === null || state === "planned" || state === "running";
  return (
    <div data-el={output.id} className={"k-card out" + (waiting ? " plan" : "")}>
      <div className="r1">
        <span className="t">{names === "desc" ? output.name : tableOf}</span>
        <span className="mk" />
      </div>
      <div className="r2">
        <span className="k-meta num">{waiting ? "" : plural(rows, "row")}</span>
      </div>
    </div>
  );
}
