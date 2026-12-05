// What Details holds for a check: the rule, its query, and the cards it reads.
import { plural } from "../base/format";
import { find, label, type Names } from "../page/elements";
import type { CheckView, NoteView } from "../types";
import type { View } from "../useView";
import { Acc } from "./Acc";
import { CodeLines } from "./CodeLines";

type Props = { check: CheckView; note: NoteView | null; names: Names; view: View };

export function CheckBody({ check, note, names, view }: Props) {
  return (
    <>
      <div className="k-meta px-rule">A check is one query. It passes when the query returns no rows.</div>
      {check.run.state === "error" && (
        <div className="k-meta px-rule">
          The query could not run, so nothing was checked. Ask for the check again in other words.
        </div>
      )}
      <Acc id="sec-how" name="Query" sum={plural(check.sql.split("\n").length, "line")} {...view.section("how")}>
        <div className="how-code" style={{ marginLeft: 0 }}>
          <CodeLines text={check.sql} />
        </div>
      </Acc>
      {note && (
        <div className="dl">
          <span className="dt">Reads</span>
          <span className="dd">
            {check.reads.map((id) => {
              const read = find(note, id);
              return (
                <button key={id} className="k-link" onClick={() => view.open(id)} onMouseEnter={() => view.setPeek(id)} onMouseLeave={() => view.setPeek(null)}>
                  {read ? label(read, names) : id}
                </button>
              );
            })}
          </span>
        </div>
      )}
    </>
  );
}
