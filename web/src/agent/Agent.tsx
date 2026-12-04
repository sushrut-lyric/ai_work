// The agent panel on the left: what happened to your files, and the ask box. The agent itself arrives in M2.
import { Button, Textarea, Tooltip } from "@mantine/core";
import { useState } from "react";

import { plural } from "../base/format";
import { I } from "../base/icons";

export type Said = { ok: number; bad: number };

type Props = { open: boolean; onOpen: (open: boolean) => void; said: Said[]; tables: number; width: number };

export function Agent({ open, onOpen, said, tables, width }: Props) {
  const [text, setText] = useState("");
  if (!open) {
    return (
      <aside className="arail">
        <Tooltip label="Open the agent" position="right" withArrow>
          <button id="agent-open" className="iconbtn" onClick={() => onOpen(true)}>
            <I n="panelOpen" s={16} />
          </button>
        </Tooltip>
      </aside>
    );
  }
  return (
    <aside id="agent" className="apanel" style={{ width }}>
      <div className="ap-h">
        <span className="k-h2" style={{ margin: 0 }}>
          Agent
        </span>
        <Tooltip label="Fold the agent" withArrow openDelay={300}>
          <button id="agent-fold" className="iconbtn sm" style={{ marginLeft: "auto" }} onClick={() => onOpen(false)}>
            <I n="panelClose" s={16} />
          </button>
        </Tooltip>
      </div>
      <div className="ap-body">
        <div className="chat">
          {!said.length && (
            <div className="k-meta" style={{ lineHeight: 1.5 }}>
              Upload your tables, then say what you need. I write the steps and the checks, and run them.
              You read them.
            </div>
          )}
          {said.map((m, i) => (
            <div key={i} className="msg">
              <div className="who">Agent</div>
              <div>
                {plural(m.ok, "table")} loaded
                {m.bad ? `. ${plural(m.bad, "file")} could not be read: the reason is on the page.` : "."}
              </div>
            </div>
          ))}
        </div>
      </div>
      <div id="composer" className="composer">
        <Textarea
          size="xs"
          autosize
          minRows={3}
          maxRows={8}
          disabled={!tables}
          value={text}
          onChange={(e) => setText(e.currentTarget.value)}
          placeholder={tables ? "Say what you need. Naming the columns you want helps" : "Upload a table first"}
        />
        <div className="cmp-foot">
          {tables > 0 && <span className="k-meta">The agent arrives in the next milestone.</span>}
          <Button id="send" size="compact-xs" variant="filled" color="dark" ml="auto" disabled>
            Send
          </Button>
        </div>
      </div>
    </aside>
  );
}
