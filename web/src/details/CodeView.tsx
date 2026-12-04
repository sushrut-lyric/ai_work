// Code: one query for each output, its steps in order, the plain lines as comments. Read only.
import { useEffect, useState } from "react";

import { api } from "../api";
import { plural } from "../base/format";
import { I } from "../base/icons";
import type { CodeBlock, NoteView } from "../types";
import { CodeLines } from "./CodeLines";

type Props = { note: NoteView | null; stamp: string; onOpen: (id: string) => void };

const NOT_YET = (
  <div className="code-wrap">
    <div className="code-main">
      <div className="ghost" style={{ maxWidth: 420 }}>
        <div className="gh-t">No code yet</div>
        <div className="k-meta">The SQL shows here once the note is built: one query for each output.</div>
      </div>
    </div>
  </div>
);

export function CodeView({ note, stamp, onOpen }: Props) {
  const [blocks, setBlocks] = useState<{ stamp: string; list: CodeBlock[] } | null>(null);
  const [copied, setCopied] = useState<string | null>(null);
  const built = note?.status === "current";
  useEffect(() => {
    if (!built) return;
    let current = true;
    api.code().then(
      (list) => current && setBlocks({ stamp, list }),
      () => current && setBlocks({ stamp, list: [] }),
    );
    return () => {
      current = false;
    };
  }, [built, stamp]);
  if (!note || !built) return NOT_YET;
  const list = blocks && blocks.stamp === stamp ? blocks.list : [];
  const copy = (id: string, text: string) => {
    void navigator.clipboard?.writeText(text);
    setCopied(id);
    setTimeout(() => setCopied(null), 1600);
  };
  return (
    <div className="code-wrap">
      <div className="code-main">
        {list.map((b) => {
          const out = note.outputs.find((o) => o.id === b.output);
          return (
            <section key={b.output} id={"sql-" + b.output} className="sql-blk">
              <div className="sql-h">
                <span className="mono sql-nm">{b.table}</span>
                <span className="k-meta">
                  {out?.name} · {out?.run.rows !== null && out ? plural(out.run.rows ?? 0, "row") : ""} · {plural(b.steps, "step")}
                </span>
                <span className="sql-act">
                  <button id={"copy-" + b.output} className="ai-btn" onClick={() => copy(b.output, b.text)}>
                    <I n="copy" s={12} />
                    {copied === b.output ? "Copied" : "Copy"}
                  </button>
                  <button className="k-link k-meta" onClick={() => onOpen(b.output)}>
                    Open in Flow
                  </button>
                </span>
              </div>
              <CodeLines text={b.text} />
            </section>
          );
        })}
      </div>
      <aside className="code-side">
        <div className="k-h2">Outputs</div>
        <div className="k-meta" style={{ marginBottom: 6 }}>
          The tables this note saves
        </div>
        {list.map((b) => {
          const out = note.outputs.find((o) => o.id === b.output);
          return (
            <div key={b.output} className="sv" onClick={() => document.getElementById("sql-" + b.output)?.scrollIntoView({ block: "start" })}>
              <div className="mono sv-nm">{b.table}</div>
              <div className="k-meta">
                {out?.name} · {plural(out?.run.rows ?? 0, "row")}
              </div>
            </div>
          );
        })}
        <div className="k-meta" style={{ marginTop: 14, lineHeight: 1.5 }}>
          One query for each output, its steps in order. The comments are the plain lines. Read only: change it by asking the agent.
        </div>
      </aside>
    </div>
  );
}
