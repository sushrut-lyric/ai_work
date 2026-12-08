// The ways a check starts in Explore (G12): the checks that fit a column, and a KPI or a bar made a
// check. Each shows its result before Add (NewCheck). A pivot offers none: ask the agent.
import { useEffect, useState } from "react";

import { api } from "../api";
import { plural } from "../base/format";
import type { CheckOffer, CheckRule, Visual, VisualForm } from "../types";
import { Added, NewCheck, type CheckLook } from "./NewCheck";

type ColumnProps = { on: string; where: string; column: string; look: CheckLook; onClose: () => void };

/** Under Each column, for the column whose + Check was pressed. */
export function ColumnChecks({ on, where, column, look, onClose }: ColumnProps) {
  const [offers, setOffers] = useState<CheckOffer[] | null>(null);
  const [pick, setPick] = useState<CheckRule | null>(null);
  const [done, setDone] = useState<string | null>(null);
  useEffect(() => {
    let current = true;
    setOffers(null);
    api.suggestChecks(on, column).then((o) => current && setOffers(o), () => current && setOffers([]));
    return () => {
      current = false;
    };
  }, [on, column]);
  return (
    <div id="ck-sugg" className="px-cksug">
      {done ? (
        <Added id={done} look={look} />
      ) : pick ? (
        <NewCheck on={on} rule={pick} where={where} look={look} onDone={(id) => (id ? setDone(id) : setPick(null))} />
      ) : (
        <>
          <div className="k-meta">
            Checks on <span className="mono">{column}</span>. Pick one: you see its result before it is added.
          </div>
          {!offers && <div className="k-meta">Trying them on the rows</div>}
          {offers?.map((o) => (
            <button key={o.rule.kind} id={"ck-s-" + o.rule.kind} className="px-cks" onClick={() => setPick(o.rule)}>
              <span className="t">{o.title}</span>
              <span className="k-meta">{o.passed ? "passes now" : `fails now on ${plural(o.rows, "row")}`}</span>
            </button>
          ))}
          <button className="k-link k-meta" onClick={() => { onClose(); look.tell(`Add a check on ${column} in "${where}": `, on); }}>
            Something else: tell the agent. It comes back as a draft
          </button>
        </>
      )}
    </div>
  );
}

type VisualProps = { v: Visual; where: string; look: CheckLook };

/** Under a KPI or a bar: what you expect of it, then the check it makes. */
export function VisualCheck({ v, where, look }: VisualProps) {
  const [open, setOpen] = useState(false);
  const [op, setOp] = useState<"least" | "most" | "exactly">("least");
  const [value, setValue] = useState("");
  const [done, setDone] = useState<string | null>(null);
  if (v.kind === "pivot" || !v.ok) return null;
  const kpi = v.kind === "kpi";
  const number = value.trim() !== "" && !Number.isNaN(Number(value));
  return (
    <div className="px-vis-f">
      {done ? (
        <Added id={done} look={look} />
      ) : !open ? (
        <button id={"vck-" + v.id} className="k-link k-meta" onClick={(e) => { e.stopPropagation(); setOpen(true); }}>
          Make it a check
        </button>
      ) : (
        <div className="px-vcheck" onClick={(e) => e.stopPropagation()}>
          <div className="px-line k-meta" style={{ flexWrap: "wrap" }}>
            <span>{kpi ? "Expect it to be" : `Expect every ${v.by} to have`}</span>
            <select id="vck-op" className="tt-in sm" value={op} onChange={(e) => setOp(e.target.value as typeof op)}>
              <option value="least">at least</option>
              <option value="most">at most</option>
              {kpi && <option value="exactly">exactly</option>}
            </select>
            <input id="vck-val" className="tt-in xs" value={value} onChange={(e) => setValue(e.target.value)} />
          </div>
          {number ? (
            <NewCheck on={v.on} rule={{ kind: "visual", form: formOf(v), op, value: value.trim() }} where={where} look={look} onDone={(id) => (id ? setDone(id) : setOpen(false))} />
          ) : (
            <div className="k-meta">Type a number.</div>
          )}
        </div>
      )}
    </div>
  );
}

const formOf = ({ on, title, kind, agg, measure, by, across }: Visual): VisualForm => ({ on, title, kind, agg, measure, by, across });
