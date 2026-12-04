// Columns: of an input with its types, or of an output with the card where each column first appears.
import { plural } from "../base/format";
import { Warn } from "../base/parts";
import type { NoteView, OutputView, Table } from "../types";
import { Acc } from "./Acc";
import { find, label, type Names } from "../page/elements";

type Section = { open: boolean; onToggle: () => void };
const snake = (text: string) => text.toLowerCase().replace(/[^a-z0-9]+/g, "_");

export function InputColumns({ table, section }: { table: Table; section: Section }) {
  return (
    <Acc id="sec-cols" name="Columns" sum={plural(table.columns.length, "column")} {...section}>
      {table.columns.map((c) => (
        <div key={c.name} className="k-in">
          <span>
            <span className="mono">{c.name}</span>
            {snake(c.label) !== c.name && <span className="k-meta hdr">{c.label}</span>}
          </span>
          <span className="n">{c.type}</span>
        </div>
      ))}
    </Acc>
  );
}

type OutputProps = {
  note: NoteView;
  output: OutputView;
  names: Names;
  section: Section;
  onOpen: (id: string) => void;
  onPeek: (id: string | null) => void;
};

export function OutputColumns({ note, output, names, section, onOpen, onPeek }: OutputProps) {
  const gap = output.missing.length ? ` · ${output.missing.length} with no source` : "";
  return (
    <Acc id="sec-cols" name="Columns" sum={plural(output.columns.length, "column") + gap} {...section}>
      {output.columns.map((c) => {
        const from = find(note, c.first_seen);
        return (
          <div key={c.name} className="k-in">
            <span className="mono">{c.name}</span>
            <span className="n">
              {c.type} · first in{" "}
              {from && (
                <button
                  className="k-link"
                  onClick={() => onOpen(c.first_seen)}
                  onMouseEnter={() => onPeek(c.first_seen)}
                  onMouseLeave={() => onPeek(null)}
                >
                  {label(from, names)}
                </button>
              )}
            </span>
          </div>
        );
      })}
      {output.missing.map((c) => (
        <div key={c} className="k-in">
          <span className="mono">{c}</span>
          <span className="n miss">
            <Warn s={11} />
            no source
          </span>
        </div>
      ))}
    </Acc>
  );
}
