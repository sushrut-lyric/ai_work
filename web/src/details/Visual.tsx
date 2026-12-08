// Explore's widgets: Each column, shown for every table, and one visual of the builder's, as the server drew it.
import { Tooltip } from "@mantine/core";
import { Fragment, useState } from "react";

import { Editable } from "../base/Editable";
import { fmt, plural } from "../base/format";
import { I } from "../base/icons";
import { At } from "../base/marks";
import type { AtLook } from "../page/look";
import type { Attached, ColumnProfile, Visual as VisualData } from "../types";
import { ColumnChecks, VisualCheck } from "./ExploreChecks";
import type { CheckLook } from "./NewCheck";

/** Where a check from Explore goes: the card's table, its name, and what the page allows. */
export type CheckHere = { on: string; where: string; look: CheckLook };

const BAR_SHOWN = 20; // a bar shows 20 values, a pivot 20 rows by 10 columns
const PIVOT_ROWS = 20;
const PIVOT_COLUMNS = 10;
const KIND_WORD = { kpi: "KPI", bar: "Bar", pivot: "Pivot" };

const show = (value: string | number | null): string => (value === null ? "null" : typeof value === "number" ? fmt(value) : String(value));
const share = (n: number, of: number): string => `${of ? Math.round((n / of) * 1000) / 10 : 0}%`;

/** One row per column: what it holds. From the profile the server keeps, nothing worked out here but a share. */
export function Columns({ profile, check }: { profile: ColumnProfile[]; check: CheckHere | null }) {
  const rows = profile.length ? profile[0].rows : 0;
  const [open, setOpen] = useState<string | null>(null);
  return (
    <div id="vis-columns" className="px-vis wide">
      <div className="px-vis-h">
        <span className="t">Each column</span>
        <span className="k-meta">Pivot · {plural(profile.length, "column")} · {plural(rows, "row")} · shown for every table</span>
      </div>
      <table className="pv">
        <thead>
          <tr>
            {["Column", "Type", "Count", "Empty", "Empty %", "Distinct", "Smallest", "Largest", "Most common"].map((h) => (
              <th key={h}>{h}</th>
            ))}
            {check && <th />}
          </tr>
        </thead>
        <tbody>
          {profile.map((c) => (
            <Fragment key={c.name}>
            <tr className={"px-colrow" + (open === c.name ? " on" : "")}>
              <td className="mono">{c.name}</td>
              <td>{c.type}</td>
              <td className="num">{fmt(c.rows - c.nulls)}</td>
              <td className="num">{fmt(c.nulls)}</td>
              <td className="num">{share(c.nulls, c.rows)}</td>
              <td className="num">{fmt(c.distinct)}</td>
              <td>{c.min}</td>
              <td>{c.max}</td>
              <td>{c.top.slice(0, 3).map(([value, n]) => `${value} (${fmt(n)})`).join(", ")}</td>
              {check && (
                <td className="px-ckcell">
                  <Tooltip label="A check on this column. You see its result before it is added" withArrow openDelay={300}>
                    <button id={"ck-col-" + c.name} className="ask txt" onClick={() => setOpen(open === c.name ? null : c.name)}>
                      + Check
                    </button>
                  </Tooltip>
                </td>
              )}
            </tr>
            {check && open === c.name && (
              <tr>
                <td colSpan={10}>
                  <ColumnChecks on={check.on} where={check.where} column={c.name} look={check.look} onClose={() => setOpen(null)} />
                </td>
              </tr>
            )}
            </Fragment>
          ))}
        </tbody>
      </table>
    </div>
  );
}

type VisualProps = {
  v: VisualData;
  fresh: boolean; // just added, by the builder or the agent: outlined for a moment (G11)
  at: AtLook | null;
  onRemove: () => void;
  onRename: (title: string) => Promise<unknown>;
  onBar: ((value: string | number | null) => void) | null; // a bar's value filters the Data tab
  check: CheckHere | null;
};

export function Visual({ v, fresh, at, onRemove, onRename, onBar, check }: VisualProps) {
  const item: Attached = { key: "vis:" + v.id, type: "visual", id: v.id, label: `Visual: ${v.title}` };
  return (
    <div className={"px-vis" + (fresh ? " new" : "")} data-vis={v.id}>
      <div className="px-vis-h">
        <span className="t">
          <Editable value={v.title} can hint="Click to rename the visual" onSave={onRename} />
        </span>
        <span className="k-meta">{KIND_WORD[v.kind]}</span>
        {at && <At item={item} on={at.keys.includes(item.key)} onToggle={at.toggle} />}
        <Tooltip label="Remove this visual. Undo is offered" withArrow openDelay={300}>
          <button className="ask vis-x" onClick={onRemove}>
            <I n="close" s={9} />
          </button>
        </Tooltip>
      </div>
      <VisualBody v={v} onBar={v.kind === "bar" ? onBar : null} />
      {check && <VisualCheck v={v} where={check.where} look={check.look} />}
    </div>
  );
}

/** What a visual draws, from the rows the server sent: also the form's preview. */
export function VisualBody({ v, onBar }: { v: VisualData; onBar: ((value: string | number | null) => void) | null }) {
  if (!v.ok) return <div className="k-meta">{v.why}</div>;
  if (v.kind === "kpi") return <div className="px-kpi num">{show(v.rows[0]?.[0] ?? null)}</div>;
  return v.kind === "bar" ? <Bar rows={v.rows} by={v.by} onBar={onBar} /> : <Pivot v={v} />;
}

type BarProps = { rows: VisualData["rows"]; by: string | null; onBar: ((value: string | number | null) => void) | null };

function Bar({ rows, by, onBar }: BarProps) {
  const max = Math.max(...rows.map((r) => Math.abs(Number(r[1])) || 0), 1);
  return (
    <div>
      {rows.slice(0, BAR_SHOWN).map((r, i) => {
        const row = (
          <div key={i} className={"px-bar-row" + (onBar ? " can" : "")} onClick={onBar ? (e) => { e.stopPropagation(); onBar(r[0]); } : undefined}>
            <span className="l">{show(r[0])}</span>
            <span className="px-bar-t">
              <span className="px-bar" style={{ width: `${Math.round((Math.abs(Number(r[1])) / max) * 100)}%` }} />
            </span>
            <span className="n num">{show(r[1])}</span>
          </div>
        );
        return onBar ? (
          <Tooltip key={i} label={`See the rows where ${by} is ${show(r[0])}`} withArrow openDelay={350} position="left">
            {row}
          </Tooltip>
        ) : (
          row
        );
      })}
    </div>
  );
}

function Pivot({ v }: { v: VisualData }) {
  const cols = [...new Set(v.rows.map((r) => show(r[1])))].slice(0, PIVOT_COLUMNS);
  const rws = [...new Set(v.rows.map((r) => show(r[0])))].slice(0, PIVOT_ROWS);
  const at = new Map(v.rows.map((r) => [`${show(r[0])}|${show(r[1])}`, r[2]]));
  return (
    <table className="pv">
      <thead>
        <tr>
          <th>{v.by}</th>
          {cols.map((c) => (
            <th key={c}>{c}</th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rws.map((r) => (
          <tr key={r}>
            <td>{r}</td>
            {cols.map((c) => {
              const hit = at.get(`${r}|${c}`);
              return (
                <td key={c} className={hit === undefined ? "blank" : "num"}>
                  {hit === undefined ? "" : show(hit)}
                </td>
              );
            })}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
