// Explore's widgets: Each column, shown for every table, and one visual of the builder's, as the server drew it.
import { Tooltip } from "@mantine/core";

import { fmt, plural } from "../base/format";
import { I } from "../base/icons";
import type { ColumnProfile, Visual as VisualData } from "../types";

const BAR_SHOWN = 20; // a bar shows 20 values, a pivot 20 rows by 10 columns
const PIVOT_ROWS = 20;
const PIVOT_COLUMNS = 10;
const KIND_WORD = { kpi: "KPI", bar: "Bar", pivot: "Pivot" };

const show = (value: string | number | null): string => (value === null ? "null" : typeof value === "number" ? fmt(value) : String(value));
const share = (n: number, of: number): string => `${of ? Math.round((n / of) * 1000) / 10 : 0}%`;

/** One row per column: what it holds. From the profile the server keeps, nothing worked out here but a share. */
export function Columns({ profile }: { profile: ColumnProfile[] }) {
  const rows = profile.length ? profile[0].rows : 0;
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
          </tr>
        </thead>
        <tbody>
          {profile.map((c) => (
            <tr key={c.name}>
              <td className="mono">{c.name}</td>
              <td>{c.type}</td>
              <td className="num">{fmt(c.rows - c.nulls)}</td>
              <td className="num">{fmt(c.nulls)}</td>
              <td className="num">{share(c.nulls, c.rows)}</td>
              <td className="num">{fmt(c.distinct)}</td>
              <td>{c.min}</td>
              <td>{c.max}</td>
              <td>{c.top.slice(0, 3).map(([value, n]) => `${value} (${fmt(n)})`).join(", ")}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function Visual({ v, onRemove }: { v: VisualData; onRemove: () => void }) {
  return (
    <div className="px-vis" data-vis={v.id}>
      <div className="px-vis-h">
        <span className="t">{v.title}</span>
        <span className="k-meta">{KIND_WORD[v.kind]}</span>
        <Tooltip label="Remove this visual" withArrow openDelay={300}>
          <button className="iconbtn sm" onClick={onRemove}>
            <I n="close" s={9} />
          </button>
        </Tooltip>
      </div>
      {!v.ok ? <div className="k-meta">{v.why}</div> : v.kind === "kpi" ? <div className="px-kpi num">{show(v.rows[0]?.[0] ?? null)}</div> : v.kind === "bar" ? <Bar rows={v.rows} /> : <Pivot v={v} />}
    </div>
  );
}

function Bar({ rows }: { rows: VisualData["rows"] }) {
  const max = Math.max(...rows.map((r) => Math.abs(Number(r[1])) || 0), 1);
  return (
    <div>
      {rows.slice(0, BAR_SHOWN).map((r, i) => (
        <div key={i} className="px-bar-row">
          <span className="l">{show(r[0])}</span>
          <span className="px-bar-t">
            <span className="px-bar" style={{ width: `${Math.round((Math.abs(Number(r[1])) / max) * 100)}%` }} />
          </span>
          <span className="n num">{show(r[1])}</span>
        </div>
      ))}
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
