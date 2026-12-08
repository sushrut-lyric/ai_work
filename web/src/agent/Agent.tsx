// The agent panel on the left: the chat, what the agent is doing, and the ask box.
import { Button, SegmentedControl, Switch, Textarea, Tooltip } from "@mantine/core";
import { useEffect, useRef } from "react";

import { I } from "../base/icons";
import { Splitter } from "../base/Splitter";
import type { Attached, Busy, ChatItem, NoteView, Steps } from "../types";
import { Messages, type Said } from "./Messages";
import { PlanTray } from "./PlanTray";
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
  plan: NoteView | null; // a plan that waits: nothing has run
  onPlan: (build: boolean) => Promise<void>;
  planFirst: boolean | null; // null once a note exists: the switch is only for the first build
  onPlanFirst: (on: boolean) => void;
  steps: Steps;
  onSteps: (steps: Steps) => void;
  onWide: () => void;
  onDrag: (x: number) => void;
  onReset: () => void;
  onAssume: ((text: string, step: string) => void) | null; // Change on an assumption
  onExplore: (id: string) => void;
};

const ADD_OUTPUT = /^add an output:?\s*$/i;
const OUTPUT_CHIPS: [string, string][] = [
  ["Paste its columns", "Add an output with these columns: "],
  ["Match a table", "Add an output with the same columns as the table "],
  ["Describe it", "Add an output: for each port and container size, the cheapest carrier and its cost."],
];

const OWN_SQL = "Here is my SQL:\n\n"; // before the first build: paste a query and it is cut into steps

export const WIDE = 500; // at this width or more the button makes the agent narrower

export function Agent(props: Props) {
  const { open, onOpen, said, chat, busy, tables, width, version, canUndo, text, onText, onAsk, onSee, onUndo } = props;
  const { draft, att, onToggleAtt, onDecide, plan, onPlan, planFirst, onPlanFirst, steps, onSteps, onWide, onAssume, onDrag, onReset, onExplore } = props;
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
      : plan
        ? "Say what to change in the plan"
        : draft
        ? "Say what to change in the draft"
        : version
        ? "Ask about this note, or say what to change"
        : "Say what you need. Naming the columns you want helps";
  return (
    <aside id="agent" className="apanel" style={{ width }}>
      <Splitter side="agent" onDrag={onDrag} onReset={onReset} />
      <div className="ap-h">
        <span className="k-h2" style={{ margin: 0 }}>
          Agent
        </span>
        <Tooltip label={width >= WIDE ? "Narrower" : "Wider"} withArrow openDelay={300}>
          <button id="agent-wide" className="iconbtn sm" style={{ marginLeft: "auto" }} onClick={onWide}>
            <I n={width >= WIDE ? "narrower" : "wider"} s={15} />
          </button>
        </Tooltip>
        <Tooltip label="Fold the agent" withArrow openDelay={300}>
          <button id="agent-fold" className="iconbtn sm" onClick={() => onOpen(false)}>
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
          <Messages said={said} chat={chat} busy={busy} version={version} canUndo={canUndo} onSee={onSee} onUndo={onUndo} onAssume={onAssume} onExplore={onExplore} />
          <span ref={end} />
        </div>
      </div>
      {draft && <Tray draft={draft} busy={busy !== null} onSee={onSee} onDecide={onDecide} />}
      {plan && <PlanTray plan={plan} busy={busy !== null} onPlan={onPlan} />}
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
        {!busy && ADD_OUTPUT.test(text.trim()) && (
          <div className="qp">
            {OUTPUT_CHIPS.map(([chip, words]) => (
              <button key={chip} className="chipbtn" onClick={() => onText(words)}>
                {chip}
              </button>
            ))}
          </div>
        )}
        {!busy && planFirst !== null && tables > 0 && !text.trim() && (
          <div className="qp">
            <button id="own-sql" className="chipbtn" onClick={() => onText(OWN_SQL)}>
              I have the SQL
            </button>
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
          {planFirst !== null && tables > 0 && (
            <Switch id="plan-first" size="xs" label="Plan first" checked={planFirst} onChange={(e) => onPlanFirst(e.currentTarget.checked)} />
          )}
          {tables > 0 && !draft && <StepsToggle steps={steps} onSteps={onSteps} />}
          <Button id="send" size="compact-xs" variant="filled" color="dark" ml="auto" disabled={off || !text.trim()} onClick={() => void send()}>
            {busy ? "Working" : "Send"}
          </Button>
        </div>
      </div>
    </aside>
  );
}

const FEWER = "Fewer steps. For a quick check or a one-off answer: the agent does the work in as few steps as it can, and builds no output when you only asked to check something.";
const MORE = "One idea per step. For a pipeline you will keep and change: each step does one thing, so you can read it, follow a row through it and change one part without touching the rest.";

/** G8: sent with each ask. Small, beside Plan first. */
function StepsToggle({ steps, onSteps }: { steps: Steps; onSteps: (steps: Steps) => void }) {
  const tip = (id: string, label: string, words: string) => (
    <Tooltip label={words} withArrow multiline w={250} openDelay={250}>
      <span id={id}>{label}</span>
    </Tooltip>
  );
  return (
    <SegmentedControl
      id="steps-mode"
      className="px-steps"
      size="xs"
      value={steps}
      onChange={(v) => onSteps(v as Steps)}
      data={[
        { value: "fewest", label: tip("steps-fewest", "Fewer steps", FEWER) },
        { value: "clear", label: tip("steps-clear", "More steps", MORE) },
      ]}
    />
  );
}
