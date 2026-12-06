// The result block under a reply, written from what the tools did: a build, a change, or a draft.
import { Fragment } from "react";

import { fmt, plural } from "../base/format";
import { MarkCounts } from "../base/marks";
import { Sub, Warn } from "../base/parts";
import type { CardRef, Own, Result, VisualMade } from "../types";

type Done = Extract<Result, { changed: true }>;
export type Moves = {
  onSee: (id: string) => void;
  onUndo: () => void;
  onAssume: ((text: string, step: string) => void) | null; // Change on an assumption, null when not offered
  onExplore: (id: string) => void; // opens Explore under the page on that card
};

const KIND_WORD: Record<string, string> = { kpi: "a KPI", bar: "a bar", pivot: "a pivot" };

/** Built from a pasted query: the server ran both and compared them. */
function OwnLine({ own }: { own: Own }) {
  return (
    <div id="own-same" className="px-line">
      {own.same ? <Sub n="tick" s={12} /> : <Warn s={12} />}
      <span>
        {own.same
          ? `Same rows as your query: ${fmt(own.rows_after)} of ${fmt(own.rows_before)}. I ran both and compared them.`
          : `Not the same as your query: ${plural(own.only_before, "row")} only in yours, ${fmt(own.only_after)} only here.`}
      </span>
    </div>
  );
}

/** Visuals the agent added to Explore. They make no version. */
function VisualsLine({ made, onExplore }: { made: VisualMade[]; onExplore: (id: string) => void }) {
  if (!made.length) return null;
  const kinds = [...new Set(made.map((v) => v.kind))];
  const word = made.length === 1 ? KIND_WORD[made[0].kind] ?? "a visual" : `${made.length} ${kinds.length === 1 ? kinds[0] + "s" : "visuals"}`;
  return (
    <div id="visuals-added">
      Added {word} under the page, in Explore:{" "}
      {made.map((v, i) => (
        <Fragment key={v.id}>
          {i > 0 && ", "}
          <button className="k-link" onClick={() => onExplore(v.on)}>
            {v.title}
          </button>
        </Fragment>
      ))}
      . Nothing in the note changed.
    </div>
  );
}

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

const DRAFT_WORDS: Record<string, string> = {
  draft: "draft, waiting for you",
  rejected: "rejected",
  replaced: "replaced by the next draft",
  failed: "did not run",
};

/** A change that came back as a draft, and what became of it. */
export function DraftBlock({ done, status, undo, moves }: { done: Done; status: string | null; undo: boolean; moves: Moves }) {
  const diff = done.diff ?? { added: [], modified: [], removed: [] };
  const c = { added: diff.added.length, modified: diff.modified.length, deleted: diff.removed.length };
  const word = status === "current" || status === "old" ? `accepted, version ${done.version}` : DRAFT_WORDS[status ?? ""] ?? "";
  return (
    <div className="done">
      <div className="px-line k-meta">
        <MarkCounts c={c} words />
        <span>· {word}</span>
      </div>
      {status === "draft" && <Changes done={done} onSee={moves.onSee} />}
      {undo && (
        <button id="undo" className="k-link" onClick={moves.onUndo}>
          Undo
        </button>
      )}
    </div>
  );
}

export function Block({ result, undo, latest, moves }: { result: Result; undo: boolean; latest: boolean; moves: Moves }) {
  if (!result.changed)
    return result.visuals?.length ? (
      <VisualsLine made={result.visuals} onExplore={moves.onExplore} />
    ) : (
      <div className="k-meta">Nothing changed. {result.reason}</div>
    );
  const said = result.own ? "Built from your query. " : result.plan ? "Planned. " : result.version > 1 ? `Rebuilt as version ${result.version}. ` : "Built. ";
  return (
    <div className="done">
      <div>
        {said}
        {plural(result.steps.length, "step")}, {plural(result.outputs, "output")}.{result.plan && " Nothing has run."}
      </div>
      {result.own && <OwnLine own={result.own} />}
      <Changes done={result} onSee={moves.onSee} />
      {result.visuals && <VisualsLine made={result.visuals} onExplore={moves.onExplore} />}
      {result.checks && <Checks checks={result.checks} onSee={moves.onSee} />}
      {result.assumptions.length > 0 && <div className="k-meta" style={{ marginTop: 6 }}>I assumed:</div>}
      {result.assumptions.map((a, i) => (
        <div key={i} className="asm">
          <span>{a.text}</span>
          <span className="px-line">
            {latest && moves.onAssume && (
              <button className="k-link k-meta" onClick={() => moves.onAssume?.(a.text, a.step)}>
                Change
              </button>
            )}
            <button className="k-link k-meta" onClick={() => moves.onSee(a.step)}>
              See the step
            </button>
          </span>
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
