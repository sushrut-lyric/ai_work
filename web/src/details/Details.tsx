// Details of the selected card on the right: where it sits, its two names, its facts, then its sections.
import { Tooltip } from "@mantine/core";

import { fmt, plural } from "../base/format";
import { I } from "../base/icons";
import { find, groupOf, label, otherName, type El, type Names } from "../page/elements";
import { TAGS } from "../page/tags";
import type { NoteView, Table } from "../types";
import { checkFact } from "../page/CheckCard";
import { CheckBody } from "./CheckBody";
import { InputColumns, OutputColumns } from "./Columns";
import { How } from "./How";
import { Lineage } from "./Lineage";
import type { View } from "../useView";

type Props = {
  el: El;
  note: NoteView | null;
  names: Names;
  view: View;
  onClose: () => void;
  onDelete: (table: Table) => void;
};

function Facts({ el }: { el: El }) {
  if (el.kind === "check") return <span className="num">{checkFact(el.x.run)}</span>;
  if (el.kind === "input") return <span className="num">{plural(el.x.rows, "row")}</span>;
  const step = el.kind === "step" ? el.x : el.step;
  const rows = el.x.run.rows;
  if (step.run.state === "planned" || step.run.state === "running") return <span className="num">{step.run.state}</span>;
  if (rows === null) return <span className="num">failed</span>;
  return (
    <span className="num">
      {plural(rows, "row")}
      {step.removed && el.kind === "step" ? ` · ${fmt(step.removed)} removed` : ""}
    </span>
  );
}

export function Details({ el, note, names, view, onClose, onDelete }: Props) {
  const state =
    el.kind === "input" ? "ran" : el.kind === "check" ? el.x.run.state : el.kind === "step" ? el.x.run.state : el.step.run.state;
  const waiting = state === "planned" || state === "running";
  const group = note ? groupOf(note, el) : null;
  const tag = el.kind === "step" ? TAGS[el.x.tag] : el.kind === "output" ? "Output" : el.kind === "check" ? "Check" : "Input";
  const other = otherName(el, names);
  const onName = el.kind === "check" && note ? label(find(note, el.x.on) ?? el, names) : "";
  return (
    <aside id="details" className="dpanel" style={{ width: 340 }}>
      <div className="d-top">
        <span className="k-meta">
          {el.kind === "input" ? `From ${el.x.file}` : (group?.name ?? "")}
          {el.kind === "check" && onName ? ` · on ${onName}` : ""}
        </span>
        <span className="d-act">
          <Tooltip label="Close details. Click the card to open them again" withArrow openDelay={300}>
            <button id="details-close" className="iconbtn sm" onClick={onClose}>
              <I n="close" s={10} />
            </button>
          </Tooltip>
        </span>
      </div>
      <div className="d-body">
        <h2 className="d-title">{names === "desc" && el.kind !== "input" ? label(el, names) : <span className="mono">{label(el, names)}</span>}</h2>
        {el.kind !== "check" && (
          <div className={"d-nmrow" + (names === "table" ? " d-plain" : "")}>
            <span className={names === "table" ? "" : "mono d-nm fixed"}>{other}</span>
          </div>
        )}
        <div className="d-meta">
          <span className={"k-tag" + (waiting ? " solo" : "")}>{tag}</span>
          <Facts el={el} />
        </div>
        {el.kind === "input" && !el.x.used && (
          <button id="delete-table" className="k-link k-meta" style={{ marginTop: 8 }} onClick={() => onDelete(el.x)}>
            Delete this table
          </button>
        )}
        {el.kind === "check" && <CheckBody check={el.x} note={note} names={names} view={view} />}
        {el.kind === "step" && (
          <How step={el.x} parts={view.parts} allCode={view.allCode} onPart={view.togglePart} onAllCode={() => view.setAllCode(!view.allCode)} section={view.section("how")} />
        )}
        {el.kind === "input" && <InputColumns table={el.x} section={view.section("cols")} />}
        {el.kind === "output" && note && !waiting && el.x.columns.length > 0 && (
          <OutputColumns note={note} output={el.x} names={names} section={view.section("cols")} onOpen={view.open} onPeek={view.setPeek} />
        )}
        {el.kind !== "check" && note && find(note, el.id) && (
          <Lineage note={note} id={el.id} input={el.kind === "input"} names={names} section={view.section("flow")} onOpen={view.open} onPeek={view.setPeek} />
        )}
      </div>
    </aside>
  );
}
