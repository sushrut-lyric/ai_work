// Under the page: the rows of the selected card through its lens, Left out for a step, Explore, and
// what a followed row came from. The words of the count line are in RowsCount.
import { Tooltip } from "@mantine/core";
import type { MouseEvent, ReactNode } from "react";

import { api } from "../api";
import { fmt, plural } from "../base/format";
import { I } from "../base/icons";
import { stateOf, type El } from "../page/elements";
import type { AtLook } from "../page/look";
import type { Tab } from "../useView";
import { sideWords } from "./Compared";
import { saveCsv } from "./csv";
import { Explore } from "./Explore";
import { filterWord, noLens } from "./lens";
import { LeftOut } from "./LeftOut";
import { RowsCount } from "./RowsCount";
import { RowsTable } from "./RowsTable";
import type { CheckLook } from "./NewCheck";
import { NoMatch, TableTools } from "./TableTools";
import { followedInto, useRows } from "./useRows";
import { lockLine, type FollowState } from "../useFollow";

type Props = {
  el: El;
  name: string;
  stamp: string; // changes when the note does, so rows read before are read again
  folded: boolean;
  onFold: (folded: boolean) => void;
  tab: Tab;
  onTab: (tab: Tab) => void;
  say: (text: string, undo?: (() => void) | null) => void;
  find: FollowState;
  nameOf: (id: string) => string; // a card's name, for Left out and a step that stops a follow
  onKeep: ((words: string, id: string) => void) | null; // Make it a step. null when the note cannot change now
  size: Size;
  at: AtLook | null;
  check: CheckLook | null; // G12: a check from a column, a visual or the filter. null on a check card
};

/** G1: the table fills the page, or keeps the height its top edge was dragged to. */
export type Size = { max: boolean; setMax: (max: boolean) => void; height: number; drag: (e: MouseEvent<HTMLElement>) => void };

function ready(el: El): boolean {
  const state = stateOf(el);
  return el.kind === "check" ? state === "passed" || state === "failed" : state === "ran" || state === "reused";
}

/** Data, Left out for a step, Explore, and for an output whose comparison found rows that differ,
the rows only each side has. A check has only the rows that break it. */
function tabsOf(el: El): [Tab, string][] {
  if (el.kind === "check") return [["data", "Data"]];
  const c = el.kind === "output" ? el.x.compare : null;
  const both: [Tab, string][] = [["data", "Data"], ...(el.kind === "step" ? [["left", "Left out"] as [Tab, string]] : []), ["explore", "Explore"]];
  if (!c || c.same) return both;
  const words = sideWords(c);
  return [...both, ["before", `Only ${words.before}`], ["after", `Only ${words.after}`]];
}

export function TableBelow({ el, name, stamp, folded, onFold, tab: asked, onTab, say, find, nameOf, onKeep, size, at, check: look }: Props) {
  const tabs = tabsOf(el);
  const tab = tabs.some(([t]) => t === asked) ? asked : "data";
  const can = ready(el);
  const lens = find.lens(el.id);
  const shown = useRows(el, tab, stamp, can, lens, find.follow);
  if (!can) {
    const running = stateOf(el) === "running";
    const broke = el.kind === "check" && stateOf(el) === "error";
    return (
      <div id="bottom" className="preview short">
        <div className="pv-h" style={{ gap: 16 }}>
          <b>{name}</b>
          <span className="k-meta">{broke ? "This check could not run, so no rows are shown. Its query is in Details." : running ? "Running." : "Planned. No rows until it has run."}</span>
        </div>
      </div>
    );
  }
  const into = followedInto(el, find.follow);
  const rows = shown?.kind === "rows" ? shown.rows : null;
  const tools = tab === "data" && el.kind !== "check" && rows !== null;
  const canPick = !into && rows !== null && tab === "data" && (el.kind === "check" ? rows.total > 0 : tools && (el.kind === "step" || el.kind === "output"));
  const locked = shown?.kind === "rows" ? shown.locked : [];
  const line = into ? lockLine(find.follow, locked.length, nameOf(find.follow!.shown)) : null;
  const picked = canPick && find.pick?.on === el.id ? find.pick.i : null;
  const set = (l: typeof lens) => find.setLens(el.id, l ?? noLens());
  const download = async () => {
    if (into && rows) {
      saveCsv(name, rows, lens?.hide ?? []);
      say(rows.rows.length < rows.total ? `Downloaded the first ${fmt(rows.rows.length)} of the ${fmt(rows.total)} rows followed into ${name}.` : `Downloaded the ${plural(rows.total, "row")} followed into ${name}.`);
      return;
    }
    try {
      const cols = rows!.columns.map((c) => c.name).filter((c) => !lens?.hide.includes(c));
      const cut = await api.download(el.id, el.kind === "input", lens ?? noLens(), cols, name);
      say(cut ? `Downloaded ${name}. It stops at the download limit, so not every row is in it.` : `Downloaded the rows of ${name}.`);
    } catch (failure) {
      say((failure as Error).message);
    }
  };
  /** A bar's value, clicked in Explore: the Data tab filtered to it (G11). */
  const filterTo = (column: string, value: string | number | null) => {
    const rule = value === null ? { column, op: "blank" as const, value: "" } : { column, op: "is" as const, value: String(value) };
    find.setLens(el.id, { ...noLens(), filter: { any: false, rules: [rule] } });
    onTab("data");
    say(`Showing the rows where ${column} is ${value ?? "empty"}. Clear all filters to see them all.`);
  };
  const check = look && el.kind !== "check" ? { on: el.id, where: name, look } : null;
  const keep = onKeep && lens?.filter.rules.length ? () => onKeep(`Add a step after "${name}" that keeps only the rows where ${filterWord(lens.filter)}.`, el.id) : null;
  return (
    <div id="bottom" className={"preview" + (folded ? " min short" : size.max ? " max" : "")} style={folded || size.max ? undefined : { height: size.height }}>
      {!folded && <div id="bot-drag" className="tb-drag" title="Drag to resize. Double-click to fill the page" onMouseDown={size.drag} onDoubleClick={() => size.setMax(!size.max)} />}
      <div className="pv-h" style={{ gap: 16 }} onClick={() => folded && onFold(false)}>
        <b>{name}</b>
        {tabs.length > 1 && (
          <span className="px-tabs" onClick={(e) => e.stopPropagation()}>
            {tabs.map(([id, words]) => (
              <button key={id} id={"bt-" + id} className={"px-tab" + (tab === id ? " on" : "")} onClick={() => { onTab(id); onFold(false); }}>
                {words}
              </button>
            ))}
          </span>
        )}
        {el.kind === "check" && <span className="k-meta">Rows that break it</span>}
        {rows && <RowsCount el={el} rows={rows} tab={tab} lens={lens} find={find} matched={shown?.kind === "rows" ? shown.matched : null} canPick={canPick} picked={picked} />}
        {tools && !folded && <TableTools cols={rows.columns} lens={lens ?? noLens()} set={set} locked={locked} line={line} keep={keep} onDownload={() => void download()} check={into ? null : check} />}
        {!folded && (
          <Tooltip label={size.max ? "Back to the flow. Esc does it too" : "Fill the page with the table. The flow folds to its title"} withArrow openDelay={300}>
            <button id="bot-max" className={"iconbtn sm" + (size.max ? " on" : "")} style={{ marginLeft: "auto" }} onClick={(e) => { e.stopPropagation(); size.setMax(!size.max); }}>
              <I n={size.max ? "minimize" : "maximize"} s={13} />
            </button>
          </Tooltip>
        )}
        <Tooltip label={folded ? "Open the table" : "Fold the table"} withArrow openDelay={300}>
          <button id="bot-fold" className="iconbtn sm" style={folded ? { marginLeft: "auto" } : undefined} onClick={(e) => { e.stopPropagation(); onFold(!folded); if (!folded) size.setMax(false); }}>
            <I n={folded ? "chevUp" : "chevDown"} s={12} />
          </button>
        </Tooltip>
      </div>
      {!folded && (
        <div className="pv-b">
          {tab === "explore" ? (
            <Explore id={el.id} stamp={stamp} say={say} at={at} onBar={filterTo} check={check} />
          ) : !shown ? (
            <Meta>Loading</Meta>
          ) : shown.kind === "failed" ? (
            <Meta>The rows could not be read. Click the card again to retry.</Meta>
          ) : shown.kind === "stop" ? (
            <Meta>What you follow is not followed into {name}. The step "{shown.step ? nameOf(shown.step) : "after it"}" computes the columns it takes from this table, or reads it inside a condition.</Meta>
          ) : shown.kind === "left" ? (
            <LeftOut found={shown.found} nameOf={nameOf} />
          ) : el.kind === "check" && shown.rows.total === 0 ? (
            <Meta>No row breaks this check.</Meta>
          ) : tools && lens?.filter.rules.length && shown.rows.rows.length === 0 ? (
            <NoMatch onClear={() => set(noLens())} />
          ) : (
            <RowsTable rows={shown.rows} lens={tools ? lens ?? noLens() : null} locked={shown.locked} picked={picked} onPick={canPick ? (i) => find.setPick({ on: el.id, i, row: Object.fromEntries(shown.rows.columns.map((c, j) => [c.name, shown.rows.rows[i][j]])) }) : null} />
          )}
        </div>
      )}
    </div>
  );
}

const Meta = ({ children }: { children: ReactNode }) => <div className="k-meta" style={{ padding: "8px 0" }}>{children}</div>;
