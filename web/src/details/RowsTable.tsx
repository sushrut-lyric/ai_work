// The rows of the table under the page, as the server sent them: the columns the lens hides are left
// out, the headers carry its marks, and a row of a step or an output can be picked to follow.
import type { Lens, LensRule, RowsView } from "../types";
import { LensMark } from "./TableTools";

type Props = {
  rows: RowsView;
  lens: Lens | null; // null where there are no table tools: a check, or rows only one side has
  locked: LensRule[];
  picked: number | null;
  onPick: ((i: number) => void) | null; // null where a row cannot be followed
};

export function RowsTable({ rows, lens, locked, picked, onPick }: Props) {
  const keep = rows.columns.map((c, j) => (lens?.hide.includes(c.name) ? -1 : j)).filter((j) => j >= 0);
  return (
    <table className="pv">
      <thead>
        <tr>
          {keep.map((j) => {
            const c = rows.columns[j];
            return (
              <th key={c.name}>
                {c.name}
                {lens && <LensMark lens={lens} column={c.name} locked={locked} />}
                <span className="ty">{c.type}</span>
              </th>
            );
          })}
        </tr>
      </thead>
      <tbody>
        {rows.rows.map((row, i) => (
          <tr key={i} className={(onPick ? "can" : "") + (picked === i ? " pk" : "")} onClick={onPick ? () => onPick(i) : undefined}>
            {keep.map((j) => (
              <td key={j} className={row[j] === null ? "blank" : ""}>
                {row[j] === null ? "null" : row[j]}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
