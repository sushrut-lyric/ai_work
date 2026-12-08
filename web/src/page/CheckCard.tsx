// One card for a check: its rule in words, then Passed, Failed with its row count, or Could not run.
import { fmt, plural } from "../base/format";
import { Warn } from "../base/parts";
import type { CheckView } from "../types";
import { CardMarks } from "./CardMarks";
import { classes, followFact, handlers, type Look } from "./look";

/** The one line of facts, on the card and in Details. */
export function checkFact(run: CheckView["run"]): string {
  if (run.state === "planned" || run.state === "running") return run.state;
  if (run.state === "error") return "Could not run";
  if (run.state === "passed") return "Passed";
  return `Failed · ${plural(run.rows ?? 0, "row")}`;
}

/** How a set of checks stands, in a few words. */
export function checkTally(checks: CheckView[]): string {
  const failed = checks.filter((c) => c.run.state === "failed").length;
  const broke = checks.filter((c) => c.run.state === "error").length;
  const words = [failed && `${failed} failed`, broke && `${broke} could not run`].filter(Boolean);
  return words.length ? words.join(", ") : "all passed";
}

export function CheckCard({ check, look }: { check: CheckView; look: Look }) {
  const { state } = check.run;
  const base = "tcase" + (state === "planned" ? " plan" : state === "running" ? " run" : "");
  return (
    <div data-el={check.id} className={classes(look, check.id, base, false, check.mark)} {...handlers(look, check.id)}>
      <div className="r1">
        <span className="t">{check.title}</span>
        <span className="mk">
          <CardMarks look={look} id={check.id} mark={check.mark} ready={state !== "planned" && check.mark !== "deleted"} />
          {(state === "failed" || state === "error") && <Warn />}
        </span>
      </div>
      <div className="r2">
        <span className="k-meta num">
          {followFact(look, check.id, check.id, check.run.rows) ?? checkFact(check.run)}
          {check.was && (check.was.state !== state ? ` · was ${check.was.state}` : ` · was ${fmt(check.was.rows ?? 0)}`)}
        </span>
      </div>
    </div>
  );
}
