// Details of the selected card on the right: where it sits, its two names, its facts, then its sections.
import { Tooltip } from "@mantine/core";

import { fmt, plural } from "../base/format";
import { I } from "../base/icons";
import { Editable } from "../base/Editable";
import { At } from "../base/marks";
import { More } from "../base/More";
import { Splitter } from "../base/Splitter";
import type { AtLook, EditLook } from "../page/look";
import { find, groupOf, label, otherName, stateOf, type El, type Names } from "../page/elements";
import { TAGS } from "../page/tags";
import type { NoteView, Table } from "../types";
import { checkFact } from "../page/CheckCard";
import { CheckBody } from "./CheckBody";
import { InputColumns, OutputColumns } from "./Columns";
import { Compared } from "./Compared";
import { How } from "./How";
import { Lineage } from "./Lineage";
import { Strip } from "./Strip";
import type { View } from "../useView";

type Props = {
  el: El;
  note: NoteView | null;
  names: Names;
  view: View;
  at: AtLook | null;
  onClose: () => void;
  onDelete: (table: Table) => void;
  edit: EditLook | null;
  width: number;
  onDrag: (x: number) => void;
  onReset: () => void;
};

function Facts({ el, draft }: { el: El; draft: boolean }) {
  if (el.kind === "check") {
    const was = draft ? el.x.was : null;
    return (
      <span className="num">
        {checkFact(el.x.run)}
        {was && ` · was ${was.state === "failed" ? plural(was.rows ?? 0, "row") : "passing"}`}
      </span>
    );
  }
  if (el.kind === "input") return <span className="num">{plural(el.x.rows, "row")}</span>;
  const step = el.kind === "step" ? el.x : el.step;
  const rows = el.x.run.rows;
  if (step.run.state === "planned" || step.run.state === "running") return <span className="num">{step.run.state}</span>;
  if (rows === null) return <span className="num">failed</span>;
  return (
    <span className="num">
      {plural(rows, "row")}
      {step.removed && el.kind === "step" ? ` · ${fmt(step.removed)} removed` : ""}
      {draft && el.x.was && el.x.was.rows !== null && el.x.was.rows !== rows ? ` · was ${fmt(el.x.was.rows)}` : ""}
    </span>
  );
}

export function Details({ el, note, names, view, at, onClose, onDelete, edit, width, onDrag, onReset }: Props) {
  const draft = note?.status === "draft";
  const gone = el.kind !== "input" && el.x.mark === "deleted";
  const state = stateOf(el);
  const waiting = state === "planned" || state === "running";
  const group = note ? groupOf(note, el) : null;
  const tag = el.kind === "step" ? TAGS[el.x.tag] : el.kind === "output" ? "Output" : el.kind === "check" ? "Check" : "Input";
  const other = otherName(el, names);
  const onName = el.kind === "check" && note ? label(find(note, el.x.on) ?? el, names) : "";
  const items = edit && !gone ? edit.menuFor(el.id) : [];
  return (
    <aside id="details" className="dpanel" style={{ width }}>
      <Splitter side="details" onDrag={onDrag} onReset={onReset} />
      <div className="d-top">
        <span className="k-meta">
          {el.kind === "input" ? `From ${el.x.file}` : (group?.name ?? "")}
          {el.kind === "check" && onName ? ` · on ${onName}` : ""}
        </span>
        <span className="d-act">
          {at && el.kind !== "input" && !gone && <At item={at.refOf(el.id)} on={at.keys.includes(el.id)} onToggle={at.toggle} />}
          {edit && items.length > 0 && <More id={"d:" + el.id} items={items} open={edit.menu === "d:" + el.id} onOpen={edit.setMenu} />}
          <Tooltip label="Close details. Click the card to open them again" withArrow openDelay={300}>
            <button id="details-close" className="iconbtn sm" onClick={onClose}>
              <I n="close" s={10} />
            </button>
          </Tooltip>
        </span>
      </div>
      <div className="d-body">
        <h2 className={"d-title" + (gone ? " gone" : "")}>
          {names === "desc" && el.kind !== "input" ? (
            <Editable id="d-name" value={label(el, names)} can={edit !== null} onSave={(name) => edit?.rename(el.id, name, label(el, names))} />
          ) : (
            <span className="mono">{label(el, names)}</span>
          )}
        </h2>
        {el.kind !== "check" && (
          <div className={"d-nmrow" + (names === "table" ? " d-plain" : "")}>
            <span className={names === "table" ? "" : "mono d-nm fixed"}>{other}</span>
          </div>
        )}
        <div className="d-meta">
          <span className={"k-tag" + (waiting ? " solo" : "")}>{tag}</span>
          <Facts el={el} draft={draft} />
        </div>
        {draft && note && <Strip el={el} note={note} onOpen={view.open} />}
        {el.kind === "input" && !el.x.used && (
          <button id="delete-table" className="k-link k-meta" style={{ marginTop: 8 }} onClick={() => onDelete(el.x)}>
            Delete this table
          </button>
        )}
        {el.kind === "check" && <CheckBody check={el.x} note={note} names={names} view={view} />}
        {el.kind === "step" && (
          <How step={el.x} draft={draft} at={at} parts={view.parts} allCode={view.allCode} onPart={view.togglePart} onAllCode={() => view.setAllCode(!view.allCode)} section={view.section("how")} />
        )}
        {el.kind === "input" && <InputColumns table={el.x} section={view.section("cols")} />}
        {el.kind === "output" && note && !waiting && !gone && el.x.columns.length > 0 && (
          <OutputColumns note={note} output={el.x} names={names} section={view.section("cols")} onOpen={view.open} onPeek={view.setPeek} />
        )}
        {el.kind === "output" && el.x.compare && (
          <Compared
            compare={el.x.compare}
            section={view.section("cmp")}
            onSide={(side) => {
              view.setTab(side);
              view.setFolded(false);
            }}
          />
        )}
        {el.kind !== "check" && note && find(note, el.id) && (
          <Lineage note={note} id={el.id} input={el.kind === "input"} names={names} section={view.section("flow")} onOpen={view.open} onPeek={view.setPeek} />
        )}
      </div>
    </aside>
  );
}
