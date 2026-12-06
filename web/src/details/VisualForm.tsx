// Add a visual: the small form. The pick lists are the table's columns; the server writes the query.
import { Button } from "@mantine/core";
import { useState } from "react";

import type { ColumnProfile, VisualForm as Form } from "../types";

const AGG_WORD: Record<string, string> = { count: "Rows", sum: "Total", avg: "Average", min: "Smallest", max: "Largest" };
const NUMBER_TYPES = ["integer", "decimal"];

export const titleOf = (f: Form): string =>
  `${AGG_WORD[f.agg]}${f.measure ? " " + f.measure : ""}${f.by ? " by " + f.by : ""}${f.across ? " and " + f.across : ""}`;

type Props = { on: string; profile: ColumnProfile[]; onAdd: (form: Form) => void; onCancel: () => void };

export function VisualForm({ on, profile, onAdd, onCancel }: Props) {
  const measures = profile.filter((c) => NUMBER_TYPES.includes(c.type)).map((c) => c.name);
  const dims = profile.filter((c) => !NUMBER_TYPES.includes(c.type)).map((c) => c.name);
  const [f, setF] = useState<Form>({ on, title: "", kind: "bar", agg: "count", measure: null, by: dims[0] ?? null, across: null });
  const set = (key: keyof Form, value: string) =>
    setF((p) => {
      const n = { ...p, [key]: value || null } as Form;
      n.measure = n.agg === "count" ? null : n.measure ?? measures[0] ?? null;
      n.by = n.kind === "kpi" ? null : n.by ?? dims[0] ?? null;
      n.across = n.kind !== "pivot" ? null : n.across && n.across !== n.by ? n.across : dims.find((d) => d !== n.by) ?? null;
      return n;
    });
  const pick = (key: keyof Form, list: [string, string][], word: string) => (
    <label className="px-pick">
      <span className="k-meta">{word}</span>
      <select id={"vis-" + key} value={f[key] ?? ""} onChange={(e) => set(key, e.target.value)}>
        {list.map(([value, words]) => (
          <option key={value} value={value}>
            {words}
          </option>
        ))}
      </select>
    </label>
  );
  const named = (names: string[]) => names.map((n): [string, string] => [n, n]);
  return (
    <div id="vis-form" className="px-vis form">
      <div className="px-vis-h">
        <span className="t">{titleOf(f)}</span>
      </div>
      {pick("kind", [["kpi", "KPI: one number"], ["bar", "Bar: one number per value"], ["pivot", "Pivot: rows and columns"]], "Kind")}
      {pick("agg", Object.entries(AGG_WORD).filter(([a]) => a === "count" || measures.length), "Show")}
      {f.agg !== "count" && pick("measure", named(measures), "Of")}
      {f.kind !== "kpi" && pick("by", named(dims), "By")}
      {f.kind === "pivot" && pick("across", named(dims.filter((d) => d !== f.by)), "Across")}
      <div className="cmp-foot" style={{ marginTop: 8 }}>
        <Button size="compact-xs" variant="default" ml="auto" onClick={onCancel}>
          Cancel
        </Button>
        <Button id="vis-save" size="compact-xs" variant="filled" color="dark" onClick={() => onAdd({ ...f, title: titleOf(f) })}>
          Add
        </Button>
      </div>
    </div>
  );
}
