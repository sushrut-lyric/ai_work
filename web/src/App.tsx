// The page: header, agent, the note's page with its cards, details, the table under it, and the code.
import { useState } from "react";

import { Agent, type Said } from "./agent/Agent";
import { LyricHeader, LyricSecondaryHeader } from "./base/header";
import { plural } from "./base/format";
import { Toast } from "./base/parts";
import { CodeView } from "./details/CodeView";
import { Details } from "./details/Details";
import { TableBelow } from "./details/TableBelow";
import { Login } from "./Login";
import { find, groupOf, label, type El } from "./page/elements";
import type { Look } from "./page/look";
import { Page } from "./page/Page";
import { pathOf } from "./page/path";
import { Title } from "./page/Title";
import type { Table } from "./types";
import { useServer } from "./useServer";
import { useView } from "./useView";

const AGENT_WIDTH = 340;

export function App() {
  const server = useServer();
  const view = useView();
  const { tables, state } = server;
  const note = state?.note ?? null;
  const [agentOpen, setAgentOpen] = useState(true);
  const [showChecks, setShowChecks] = useState(true);
  const [text, setText] = useState(""); // what is typed in the ask box, which a slot can start for the builder
  const [said, setSaid] = useState<Said[]>([]);
  const [told, setTold] = useState<string | null>(null);

  if (server.signedOut) return <Login onDone={() => window.location.reload()} />;

  const table = tables.find((t) => t.id === view.sel);
  const el: El | null = !view.sel
    ? null
    : note
      ? find(note, view.sel)
      : table
        ? { kind: "input", id: table.id, x: { ...table, used: false } }
        : null;
  const open = (id: string) => {
    const found = note ? find(note, id) : null;
    view.open(id, note && found ? groupOf(note, found)?.id : undefined);
  };
  const focus = view.hov ?? view.sel;
  const look: Look = {
    names: view.names,
    sel: view.sel,
    focus,
    peek: view.peek,
    path: note && focus ? pathOf(note.edges, focus) : null,
    onOpen: open,
    onHover: view.setHov,
  };
  const upload = async (files: File[]) => {
    const done = await server.upload(files);
    if (done) setSaid((before) => [...before, done]);
  };
  const remove = async (target: Table) => {
    if (await server.remove(target.id)) {
      view.setSel(null);
      setTold(`Deleted ${target.name}. Upload the file again to bring it back.`);
    }
  };
  const undo = async () => {
    const back = await server.undo();
    if (back) {
      view.setSel(null);
      setTold(`Back on version ${back}.`);
    }
  };
  const allOpen = view.shut.length === 0;
  const stamp = `${state?.version ?? 0}:${note?.status ?? ""}`;
  const stateWord = note
    ? `Version ${state?.version}${note.status === "building" ? ", building" : ""}`
    : tables.length
      ? `${plural(tables.length, "table")}, nothing built`
      : "New note";

  return (
    <div className="app">
      <LyricHeader title="Studio" />
      <LyricSecondaryHeader
        workflowName="AI-first transform"
        pageName={`[NCT] ${note?.title ?? "Untitled transform"}`}
        views={note ? [{ value: "flow", label: "Flow" }, { value: "code", label: "Code" }] : undefined}
        view={view.mode}
        onView={(mode) => view.setMode(mode as "flow" | "code")}
        rightSection={
          <span id="state" className="k-meta">
            {stateWord}
          </span>
        }
      />
      <div className="app-body">
        <Agent
          open={agentOpen}
          onOpen={setAgentOpen}
          said={said}
          chat={state?.chat ?? []}
          busy={state?.busy ?? null}
          tables={tables.length}
          width={AGENT_WIDTH}
          version={state?.version ?? null}
          canUndo={state?.can_undo ?? false}
          text={text}
          onText={setText}
          onAsk={server.ask}
          onSee={open}
          onUndo={undo}
        />
        <div className="center">
          {view.mode === "code" && note ? (
            <CodeView note={note} stamp={stamp} onOpen={open} />
          ) : (
            <>
              <div className="center-main">
                <div className="center-scroll" onClick={() => view.setSel(null)}>
                  <div className="page4" onClick={(e) => e.stopPropagation()}>
                    <Title
                      tables={tables.length}
                      note={note}
                      version={state?.version ?? null}
                      names={view.names}
                      onNames={view.setNames}
                      allOpen={allOpen}
                      onExpandAll={() => view.setShut(allOpen && note ? note.groups.map((g) => g.id) : [])}
                    />
                    <Page
                      note={note}
                      tables={tables}
                      rejected={server.rejected}
                      loading={server.loading}
                      loaded={server.loaded}
                      look={look}
                      shut={view.shut}
                      onToggle={view.toggleGroup}
                      showChecks={showChecks}
                      onShowChecks={setShowChecks}
                      onFiles={upload}
                      onAddCheck={() => {
                        setText("Add a check: ");
                        setAgentOpen(true);
                      }}
                    />
                  </div>
                </div>
                <Toast text={told ?? server.error} onClose={() => (told ? setTold(null) : server.clearError())} />
              </div>
              {el && <TableBelow el={el} name={label(el, view.names)} stamp={stamp} folded={view.folded} onFold={view.setFolded} />}
            </>
          )}
        </div>
        {el && view.detailsOpen && view.mode === "flow" && (
          <Details key={el.id} el={el} note={note} names={view.names} view={view} onClose={() => view.setDetailsOpen(false)} onDelete={remove} />
        )}
      </div>
    </div>
  );
}
