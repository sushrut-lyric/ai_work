// The chat: what you said, what the agent said, and under it the result the server wrote.
import { Fragment } from "react";

import { plural } from "../base/format";
import type { Busy, CardRef, ChatItem, Result } from "../types";

export type Said = { ok: number; bad: number };

type Done = Extract<Result, { changed: true }>;
type Moves = { onSee: (id: string) => void; onUndo: () => void };

function Cards({ word, cards, onSee }: { word: string; cards: CardRef[]; onSee?: (id: string) => void }) {
  if (!cards.length) return null;
  return (
    <div>
      {word}:{" "}
      {cards.map((c, i) => (
        <Fragment key={c.id}>
          {i > 0 && ", "}
          {onSee ? (
            <button className="k-link" onClick={() => onSee(c.id)}>
              {c.title}
            </button>
          ) : (
            c.title
          )}
        </Fragment>
      ))}
      .
    </div>
  );
}

function Checks({ checks, onSee }: { checks: NonNullable<Done["checks"]>; onSee: (id: string) => void }) {
  if (checks.n === 0) return null;
  const link = (c: { id: string; title: string }) => (
    <button key={c.id} className="k-link" onClick={() => onSee(c.id)}>
      {c.title}
    </button>
  );
  const list = (cards: { id: string; title: string }[]) =>
    cards.map((c, i) => (
      <Fragment key={c.id}>
        {i > 0 && ", "}
        {link(c)}
      </Fragment>
    ));
  const passed = checks.n - checks.failed.length - checks.errored.length;
  return (
    <>
      <div>
        {plural(checks.n, "check")}:{" "}
        {checks.failed.length || checks.errored.length ? `${passed} passed, ${checks.failed.length} failed` : "all passed"}
        {checks.failed.length > 0 && <>: {list(checks.failed)}</>}.
      </div>
      {checks.errored.length > 0 && (
        <div>
          Could not run: {list(checks.errored)}. The card says why.
        </div>
      )}
    </>
  );
}

function Changes({ done, onSee }: { done: Done; onSee: (id: string) => void }) {
  const { diff, reran } = done;
  if (!diff) return null;
  const none = !diff.added.length && !diff.modified.length && !diff.removed.length;
  return (
    <>
      <Cards word="Added" cards={diff.added} onSee={onSee} />
      <Cards word="Changed" cards={diff.modified} onSee={onSee} />
      <Cards word="Removed" cards={diff.removed} />
      <div className="k-meta">
        {none ? "No card changed. " : ""}
        {reran ? `${plural(reran, "step")} downstream ran again. ` : ""}The rest were not run again.
      </div>
    </>
  );
}

function Block({ result, undo, moves }: { result: Result; undo: boolean; moves: Moves }) {
  if (!result.changed) return <div className="k-meta">Nothing changed. {result.reason}</div>;
  return (
    <div className="done">
      <div>
        {result.version > 1 ? `Rebuilt as version ${result.version}. ` : "Built. "}
        {plural(result.steps.length, "step")}, {plural(result.outputs, "output")}.
      </div>
      <Changes done={result} onSee={moves.onSee} />
      {result.checks && <Checks checks={result.checks} onSee={moves.onSee} />}
      {result.assumptions.length > 0 && <div className="k-meta" style={{ marginTop: 6 }}>I assumed:</div>}
      {result.assumptions.map((a, i) => (
        <div key={i} className="asm">
          <span>{a.text}</span>
          <button className="k-link k-meta" onClick={() => moves.onSee(a.step)}>
            See the step
          </button>
        </div>
      ))}
      {undo && (
        <button id="restore" className="k-link" style={{ marginTop: 8 }} onClick={moves.onUndo}>
          Back to the previous version
        </button>
      )}
    </div>
  );
}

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
            <div>{m.text}</div>
          </div>
          {m.status !== "running" && (
            <div className="msg">
              <div className="who">Agent</div>
              {m.reply && <div>{m.reply}</div>}
              {m.result && (
                <div style={{ marginTop: m.reply ? 8 : 0 }}>
                  <Block
                    result={m.result}
                    undo={canUndo && m === last && m.result.changed && m.result.version === version}
                    moves={moves}
                  />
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
