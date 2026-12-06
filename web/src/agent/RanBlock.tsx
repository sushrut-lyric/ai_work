// A press of Run: how many steps ran, and what moved since the last run. Written by the server.
import { fmt, plural } from "../base/format";
import { Warn } from "../base/parts";
import type { Moved, Ran } from "../types";

function line(x: Moved): string {
  if (x.kind === "output" && x.compare) {
    const c = x.compare;
    return `${x.title}: ${fmt(c.only_before)} rows only in the last run, ${fmt(c.only_after)} only in this one`;
  }
  if (x.kind === "check" && x.now && x.was) {
    const now = x.now.state === "failed" ? `fails on ${plural(x.now.rows ?? 0, "row")}` : x.now.state === "passed" ? "passes" : "could not run";
    const was = x.was.state === "failed" ? `failing on ${fmt(x.was.rows ?? 0)}` : x.was.state === "passed" ? "passing" : "not run";
    return `${x.title}: ${now}, was ${was}`;
  }
  return `${x.title}: ${plural(x.now?.rows ?? 0, "row")}, was ${fmt(x.was?.rows ?? 0)}`;
}

export function RanBlock({ ran, onSee }: { ran: Ran; onSee: (id: string) => void }) {
  if (!ran.ok) return <div className="k-meta">The run failed: {ran.reason}. The note is as it was.</div>;
  const moved = ran.moved ?? [];
  return (
    <div id="ran" className="done">
      <div>
        Ran on the tables as they are now. {plural(ran.ran ?? 0, "step")} ran, {plural(ran.reused ?? 0, "step")} did not need to.
      </div>
      {moved.length > 0 && (
        <div className="k-meta" style={{ marginTop: 6 }}>
          What moved since the last run:
        </div>
      )}
      {moved.map((x) => (
        <div key={x.id} className="asm">
          <span className="px-line">
            {x.warn && <Warn s={12} />}
            <span>{line(x)}</span>
          </span>
          <button className="k-link k-meta" onClick={() => onSee(x.id)}>
            See
          </button>
        </div>
      ))}
      {!moved.length && <div>Nothing moved.</div>}
    </div>
  );
}
