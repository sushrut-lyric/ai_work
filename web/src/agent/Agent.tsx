// The agent panel on the left: the chat, what the agent is doing, and the ask box.
import { Button, Textarea, Tooltip } from "@mantine/core";
import { useEffect, useRef } from "react";

import { I } from "../base/icons";
import type { Attached, Busy, ChatItem, NoteView } from "../types";
import { Messages, type Said } from "./Messages";
import { Tray } from "./Tray";

export type { Said };

type Props = {
  open: boolean;
  onOpen: (open: boolean) => void;
  said: Said[];
  chat: ChatItem[];
  busy: Busy | null;
  tables: number;
  width: number;
  version: number | null;
  canUndo: boolean;
  text: string;
  onText: (text: string) => void;
  onAsk: (text: string) => Promise<boolean>;
  onSee: (id: string) => void;
  onUndo: () => void;
  draft: NoteView | null;
  att: Attached[];
  onToggleAtt: (item: Attached) => void;
  onDecide: (accept: boolean) => Promise<void>;
};

export function Agent(props: Props) {
  const { open, onOpen, said, chat, busy, tables, width, version, canUndo, text, onText, onAsk, onSee, onUndo } = props;
  const { draft, att, onToggleAtt, onDecide } = props;
  const end = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    end.current?.scrollIntoView({ block: "end" });
  }, [chat.length, busy?.status, open, draft !== null]);
  const off = !tables || busy !== null;
  const send = async () => {
    const words = text.trim();
    if (!words || off) return;
    if (await onAsk(words)) onText("");
  };
  if (!open) {
    return (
      <aside className="arail">
        <Tooltip label="Open the agent" position="right" withArrow>
          <button id="agent-open" className="iconbtn" onClick={() => onOpen(true)}>
            <I n="panelOpen" s={16} />
          </button>
        </Tooltip>
        {draft && (
          <Tooltip label="A draft waits for you" position="right" withArrow>
            <span className="px-dot" />
          </Tooltip>
        )}
      </aside>
    );
  }
  const empty = !said.length && !chat.length;
  const placeholder = !tables
    ? "Upload a table first"
    : busy
      ? "Working"
      : draft
        ? "Say what to change in the draft"
        : version
        ? "Ask about this note, or say what to change"
        : "Say what you need. Naming the columns you want helps";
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
          {empty && (
            <div className="k-meta" style={{ lineHeight: 1.5 }}>
              Upload your tables, then say what you need. I write the steps and run them. You read them.
            </div>
          )}
          <Messages said={said} chat={chat} busy={busy} version={version} canUndo={canUndo} onSee={onSee} onUndo={onUndo} />
          <span ref={end} />
        </div>
      </div>
      {draft && <Tray draft={draft} busy={busy !== null} onSee={onSee} onDecide={onDecide} />}
      <div id="composer" className="composer">
        {att.length > 0 && (
          <div id="att" className="att in">
            {att.map((a) => (
              <button key={a.key} className="ba-chip" onClick={() => onToggleAtt(a)}>
                {a.label}
                <I n="close" s={8} />
              </button>
            ))}
          </div>
        )}
        <Textarea
          size="xs"
          autosize
          minRows={3}
          maxRows={8}
          disabled={off}
          value={text}
          onChange={(e) => onText(e.currentTarget.value)}
          placeholder={placeholder}
          onKeyDown={(e) => {
            if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) void send();
          }}
        />
        <div className="cmp-foot">
          <Button id="send" size="compact-xs" variant="filled" color="dark" ml="auto" disabled={off || !text.trim()} onClick={() => void send()}>
            {busy ? "Working" : "Send"}
          </Button>
        </div>
      </div>
    </aside>
  );
}
