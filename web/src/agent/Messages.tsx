// The chat: what you said, what the agent said, and under it the result the server wrote.
import { Fragment } from "react";

import { plural } from "../base/format";
import type { Busy, ChatItem } from "../types";
import { Block, DraftBlock, type Moves } from "./Result";

export type Said = { ok: number; bad: number };

function Working({ busy }: { busy: Busy }) {
  return (
    <div className="msg">
      <div className="who">Agent</div>
      <div className="k-meta st">
        <span className="dotpulse" />
        {busy.status}
      </div>
    </div>
  );
}

type Props = Moves & {
  said: Said[];
  chat: ChatItem[];
  busy: Busy | null;
  version: number | null;
  canUndo: boolean;
};

export function Messages({ said, chat, busy, version, canUndo, ...moves }: Props) {
  const last = [...chat].reverse().find((m) => m.result?.changed);
  return (
    <>
      {said.map((m, i) => (
        <div key={"f" + i} className="msg">
          <div className="who">Agent</div>
          <div>
            {plural(m.ok, "table")} loaded
            {m.bad ? `. ${plural(m.bad, "file")} could not be read: the reason is on the page.` : "."}
          </div>
        </div>
      ))}
      {chat.map((m) => (
        <Fragment key={m.id}>
          <div className="msg me">
            <div className="who">You</div>
            {m.attached.length > 0 && (
              <div className="att in">
                {m.attached.map((a) => (
                  <span key={a.key} className="ba-chip plain">
                    {a.label}
                  </span>
                ))}
              </div>
            )}
            <div>{m.text}</div>
          </div>
          {m.status !== "running" && (
            <div className="msg">
              <div className="who">Agent</div>
              {m.reply && <div>{m.reply}</div>}
              {m.result && (
                <div style={{ marginTop: m.reply ? 8 : 0 }}>
                  {m.result.changed && m.result.draft ? (
                    <DraftBlock done={m.result} status={m.draft} undo={canUndo && m === last && m.result.version === version} moves={moves} />
                  ) : (
                    <Block
                      result={m.result}
                      undo={canUndo && m === last && m.result.changed && m.result.version === version}
                      latest={m === last}
                      moves={moves}
                    />
                  )}
                </div>
              )}
            </div>
          )}
        </Fragment>
      ))}
      {busy && <Working busy={busy} />}
    </>
  );
}
