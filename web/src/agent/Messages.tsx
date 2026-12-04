// The chat: what you said, what the agent said, and under it the result the server wrote.
import { plural } from "../base/format";
import type { Busy, ChatItem, Result } from "../types";

export type Said = { ok: number; bad: number };

function Block({ result }: { result: Result }) {
  if (!result.changed) {
    return <div className="k-meta">Nothing changed. {result.reason}</div>;
  }
  return (
    <div className="done">
      <div>
        {result.version > 1 ? `Rebuilt as version ${result.version}. ` : "Built. "}
        {plural(result.steps.length, "step")}, {plural(result.outputs, "output")}.
      </div>
      {result.assumptions.length > 0 && <div className="k-meta" style={{ marginTop: 6 }}>I assumed:</div>}
      {result.assumptions.map((a, i) => (
        <div key={i} className="asm">
          <span>{a.text}</span>
        </div>
      ))}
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

type Props = { said: Said[]; chat: ChatItem[]; busy: Busy | null };

export function Messages({ said, chat, busy }: Props) {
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
        <div key={m.id}>
          <div className="msg me">
            <div className="who">You</div>
            <div>{m.text}</div>
          </div>
          {m.status !== "running" && (
            <div className="msg">
              <div className="who">Agent</div>
              {m.reply && <div>{m.reply}</div>}
              {m.result && <Block result={m.result} />}
            </div>
          )}
        </div>
      ))}
      {busy && <Working busy={busy} />}
    </>
  );
}
