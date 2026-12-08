// The chat: what you said, what the agent said, and under it the result the server wrote.
import { Fragment } from "react";

import { plural } from "../base/format";
import type { Busy, ChatItem, Current, Ran, Result } from "../types";
import { CurrentBlock } from "./CurrentBlock";
import { RanBlock } from "./RanBlock";
import { Reply } from "./Reply";
import { Block, DraftBlock, type Moves } from "./Result";

const isRan = (r: Result | Ran | Current): r is Ran => "kind" in r && r.kind === "ran";
const isCurrent = (r: Result | Ran | Current): r is Current => "kind" in r && r.kind === "current";
const isAgent = (r: Result | Ran | Current): r is Result => !isRan(r) && !isCurrent(r);

export type Said = { ok: number; bad: number; replaced: string | null };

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
  const last = [...chat].reverse().find((m) => m.result && isAgent(m.result) && m.result.changed);
  return (
    <>
      {said.map((m, i) => (
        <div key={"f" + i} className="msg">
          <div className="who">Agent</div>
          {m.replaced ? (
            <div>{m.replaced} replaced. The note is out of date until you run it.</div>
          ) : (
            <div>
              {plural(m.ok, "table")} loaded
              {m.bad ? `. ${plural(m.bad, "file")} could not be read: the reason is on the page.` : "."}
            </div>
          )}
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
            {m.steps === "fewest" && <div className="k-meta" style={{ marginTop: 4 }}>Fewer steps</div>}
          </div>
          {m.status !== "running" && (
            <div className="msg">
              <div className="who">Agent</div>
              {m.reply && <Reply text={m.reply} />}
              {m.result && (
                <div style={{ marginTop: m.reply ? 8 : 0 }}>
                  {isRan(m.result) ? (
                    <RanBlock ran={m.result} onSee={moves.onSee} />
                  ) : isCurrent(m.result) ? (
                    <CurrentBlock made={m.result} onUndo={canUndo && m === chat.at(-1) && m.result.version === version ? moves.onUndo : null} />
                  ) : m.result.changed && m.result.draft ? (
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
