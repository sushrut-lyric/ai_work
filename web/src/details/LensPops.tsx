// The three pops of the table tools: Columns shown, Sort, and Filter (with the rules a follow locks).
import { Button, Tooltip } from "@mantine/core";
import { useState, type ReactNode } from "react";

import { I } from "../base/icons";
import type { Lens, LensFilter, LensRule, LensSort } from "../types";
import { NUMBER_TYPES, OPS } from "./lens";

export type Col = { name: string; type: string };
type PopProps = { cols: Col[]; lens: Lens; set: (lens: Lens) => void; close: () => void };

function Pop({ title, children, onApply, onReset, close, can, left }: { title: string | null; children: ReactNode; onApply: () => void; onReset: () => void; close: () => void; can: boolean; left?: ReactNode }) {
  return (
    <div className="tt-pop" onClick={(e) => e.stopPropagation()}>
      {title && <div className="tt-pop-h">{title}</div>}
      {children}
      <div className="tt-pop-f">
        <Button size="compact-xs" variant="subtle" color="dark" onClick={onReset}>Reset</Button>
        {left}
        <span style={{ marginLeft: "auto" }} />
        <Button size="compact-xs" variant="default" onClick={close}>Cancel</Button>
        <Button className="tt-apply" size="compact-xs" variant="filled" color="dark" disabled={!can} onClick={() => { onApply(); close(); }}>Apply</Button>
      </div>
    </div>
  );
}

export function ColumnsPop({ cols, lens, set, close }: PopProps) {
  const [hide, setHide] = useState(lens.hide);
  const [find, setFind] = useState("");
  const shown = cols.filter((c) => c.name.toLowerCase().includes(find.toLowerCase()));
  const all = hide.length === 0;
  return (
    <Pop title="Columns shown" close={close} can onApply={() => set({ ...lens, hide })} onReset={() => setHide([])}>
      <input className="tt-in" placeholder="Find a column" value={find} onChange={(e) => setFind(e.target.value)} autoFocus />
      <label className="tt-ck all">
        <input type="checkbox" checked={all} onChange={() => setHide(all ? cols.slice(1).map((c) => c.name) : [])} />
        All columns<span className="k-meta num" style={{ marginLeft: "auto" }}>{cols.length - hide.length} / {cols.length}</span>
      </label>
      <div className="tt-list">
        {shown.map((c) => {
          const on = !hide.includes(c.name);
          return (
            <label key={c.name} className="tt-ck">
              <input type="checkbox" checked={on} disabled={on && cols.length - hide.length === 1} onChange={() => setHide(on ? [...hide, c.name] : hide.filter((h) => h !== c.name))} />
              <span className="mono">{c.name}</span>
              <span className="ty">{c.type}</span>
            </label>
          );
        })}
      </div>
    </Pop>
  );
}

const emptySort = (): LensSort => ({ column: "", dir: "asc" });

export function SortPop({ cols, lens, set, close }: PopProps) {
  const [sort, setSort] = useState<LensSort[]>(lens.sort.length ? lens.sort : [emptySort()]);
  const put = (i: number, s: Partial<LensSort>) => setSort(sort.map((x, j) => (j === i ? { ...x, ...s } : x)));
  const ok = sort.filter((s) => s.column);
  return (
    <Pop title="Sort" close={close} can={ok.length > 0 || lens.sort.length > 0} onApply={() => set({ ...lens, sort: ok })} onReset={() => setSort([emptySort()])}>
      {sort.map((s, i) => (
        <div key={i} className="tt-row">
          <span className="k-meta tt-lead">{i ? "then by" : "Sort by"}</span>
          <select className="tt-in" value={s.column} onChange={(e) => put(i, { column: e.target.value })}>
            <option value="">Pick a column</option>
            {cols.map((c) => <option key={c.name} value={c.name} disabled={sort.some((x, j) => j !== i && x.column === c.name)}>{c.name}</option>)}
          </select>
          <select className="tt-in sm" value={s.dir} onChange={(e) => put(i, { dir: e.target.value as LensSort["dir"] })}>
            <option value="asc">Low to high</option>
            <option value="desc">High to low</option>
          </select>
          <button className="iconbtn sm" title="Remove" onClick={() => setSort(sort.length > 1 ? sort.filter((_, j) => j !== i) : [emptySort()])}><I n="trash" s={12} /></button>
        </div>
      ))}
      {sort.length < 3 && <button className="tt-add" onClick={() => setSort([...sort, emptySort()])}>+ Add another sort</button>}
    </Pop>
  );
}

const blank = (): LensRule => ({ column: "", op: "is", value: "" });

type FilterProps = PopProps & { keep: (() => void) | null; check: (() => void) | null; locked: LensRule[]; line: string | null };

export function FilterPop({ cols, lens, set, close, keep, check, locked, line }: FilterProps) {
  const [f, setF] = useState<LensFilter>(lens.filter.rules.length ? lens.filter : { any: false, rules: locked.length || line ? [] : [blank()] });
  const put = (i: number, r: Partial<LensRule>) => setF({ ...f, rules: f.rules.map((x, j) => (j === i ? { ...x, ...r } : x)) });
  const ok = f.rules.filter((r) => r.column && (r.op === "blank" || r.value !== ""));
  const number = (name: string) => NUMBER_TYPES.includes(cols.find((c) => c.name === name)?.type ?? "");
  const left = (keep || check) && (
    <>
      {keep && (
        <Tooltip label="Asks the agent for a step that keeps these rows. It comes back as a draft." withArrow openDelay={300}>
          <Button id="lens-keep" size="compact-xs" variant="subtle" color="dark" onClick={() => { keep(); close(); }}>Make it a step</Button>
        </Tooltip>
      )}
      {check && (
        <Tooltip label="A check that no row matches the filter as applied. You see its result before it is added." withArrow multiline w={240} openDelay={300}>
          <Button id="lens-check" size="compact-xs" variant="subtle" color="dark" onClick={check}>Make it a check</Button>
        </Tooltip>
      )}
    </>
  );
  return (
    <Pop title={null} close={close} left={left} can={ok.length > 0 || lens.filter.rules.length > 0} onApply={() => set({ ...lens, filter: { any: f.any, rules: ok } })} onReset={() => setF({ any: false, rules: [blank()] })}>
      <div className="tt-group">
        <div className="tt-row">
          <select className="tt-in xs" disabled={locked.length > 0 || !!line} value={f.any && !locked.length && !line ? "or" : "and"} onChange={(e) => setF({ ...f, any: e.target.value === "or" })}>
            <option value="and">AND</option>
            <option value="or">OR</option>
          </select>
          <span className="k-meta">{f.any ? "Any of these is true" : "All of these are true"}</span>
          <button className="iconbtn sm" style={{ marginLeft: "auto" }} title="Add a rule" onClick={() => setF({ ...f, rules: [...f.rules, blank()] })}><I n="plus" s={12} /></button>
        </div>
        {line && (
          <div id="tt-line" className="tt-row tt-rule tt-locked">
            <span className="tt-in tt-wide">{line}</span>
            <Tooltip label="From what you follow: these rows are the ones behind it, matched on the columns this table shares with it. Clear all at the top ends it." withArrow multiline w={250} openDelay={200}><span className="tt-gap"><I n="lock" s={12} /></span></Tooltip>
          </div>
        )}
        {locked.map((r, i) => (
          <div key={"l" + i} className="tt-row tt-rule tt-locked">
            <span className="tt-in">{r.column}</span>
            <span className="tt-in sm">{OPS.find((o) => o[0] === r.op)?.[1] ?? r.op}</span>
            <span className="tt-in">{r.value}</span>
            <Tooltip label="From what you follow. Clear all at the top ends it." withArrow openDelay={200}><span className="tt-gap"><I n="lock" s={12} /></span></Tooltip>
          </div>
        ))}
        {f.rules.map((r, i) => (
          <div key={i} className="tt-row tt-rule">
            <select className="tt-in" value={r.column} onChange={(e) => put(i, { column: e.target.value })}>
              <option value="">Column</option>
              {cols.map((c) => <option key={c.name} value={c.name}>{c.name}</option>)}
            </select>
            <select className="tt-in sm" value={r.op} onChange={(e) => put(i, { op: e.target.value as LensRule["op"] })}>
              {OPS.filter(([v]) => number(r.column) || !["gt", "lt"].includes(v)).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
            </select>
            {r.op !== "blank" && <input className="tt-in" placeholder="Value" value={r.value} onChange={(e) => put(i, { value: e.target.value })} />}
            <button className="iconbtn sm" title="Remove" onClick={() => setF({ ...f, rules: f.rules.length > 1 ? f.rules.filter((_, j) => j !== i) : [blank()] })}><I n="trash" s={12} /></button>
          </div>
        ))}
      </div>
    </Pop>
  );
}
