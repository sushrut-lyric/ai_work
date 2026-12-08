// The page: header, agent, the note's page with its cards, details, the table under it, and the code.
import { useState } from "react";

import { Agent, type Said } from "./agent/Agent";
import { openNote } from "./api";
import { LyricHeader, LyricSecondaryHeader } from "./base/header";
import { Toast } from "./base/parts";
import { CodeView } from "./details/CodeView";
import { Details } from "./details/Details";
import { TableBelow } from "./details/TableBelow";
import { checkLookOf } from "./checkLook";
import { Login } from "./Login";
import { find, readersOf, label, refOf, type El } from "./page/elements";
import type { Look } from "./page/look";
import { FreshStrip } from "./page/FreshStrip";
import { FollowStrip } from "./page/FollowStrip";
import { menusOf } from "./page/Menus";
import { Page } from "./page/Page";
import { ClearBox } from "./page/ClearBox";
import { pathOf } from "./page/path";
import { Stale } from "./page/Stale";
import { stateWord, Title } from "./page/Title";
import type { Attached, Steps, Table } from "./types";
import { useEdit } from "./useEdit";
import { useFresh } from "./useFresh";
import { followLook, useFollow } from "./useFollow";
import { useOpening } from "./useOpening";
import { usePanels } from "./usePanels";
import { useServer } from "./useServer";
import { useView } from "./useView";

export function App() {
  const server = useServer();
  const view = useView();
  const { tables, state } = server;
  const draft = state?.draft ?? null;
  const note = draft ?? state?.note ?? null; // the page shows the draft while one waits
  const plan = note?.status === "plan" ? note : null;
  const busy = state?.busy ?? null;
  const [showChecks, setShowChecks] = useState(true);
  const [text, setText] = useState(""); // what is typed in the ask box, which a slot can start for the builder
  const [said, setSaid] = useState<Said[]>([]);
  const [att, setAtt] = useState<Attached[]>([]); // what @ points the next ask at
  const [planFirst, setPlanFirst] = useState(false);
  const [steps, setSteps] = useState<Steps>("clear");
  const [clearAsk, setClearAsk] = useState(false);
  const fresh = useFresh();
  const { open, explore } = useOpening(note, view, state?.chat.at(-1));

  const table = tables.find((t) => t.id === view.sel);
  const el: El | null = !view.sel ? null : note ? find(note, view.sel) : table ? { kind: "input", id: table.id, x: { ...table, used: false, read_by: [] } } : null;
  const panels = usePanels(el !== null && view.detailsOpen && view.mode === "flow", () => view.setDetailsOpen(false));
  const prefill = (words: string, at: Attached[]) => {
    setText(words);
    setAtt(at);
    panels.setAgentOpen(true);
    setTimeout(() => document.querySelector<HTMLTextAreaElement>("#composer textarea")?.focus(), 80);
  };
  const built = note !== null && (note.status === "current" || note.status === "draft");
  const ed = useEdit({ server, note, canEdit: built && !draft && !busy, names: view.names, prefill, onGone: () => view.setSel(null) });
  const stamp = `${openNote.current()}:${state?.version ?? 0}:${note?.status ?? ""}:${state?.chat.length ?? 0}`; // rows are read again when it moves
  const trace = useFollow(stamp, (t) => ed.say(t));

  if (server.signedOut) return <Login onDone={() => window.location.reload()} />;

  const focus = view.hov ?? view.sel;
  const toggleAtt = (item: Attached) => {
    setAtt((a) => (a.some((x) => x.key === item.key) ? a.filter((x) => x.key !== item.key) : [...a, item]));
    panels.setAgentOpen(true);
  };
  const canPoint = note !== null && note.status !== "building" && !busy;
  const atLook = canPoint ? { keys: att.map((a) => a.key), toggle: toggleAtt, refOf: (id: string) => refOf(note, id, view.names) } : null;
  const look: Look = {
    names: view.names,
    sel: view.sel,
    focus,
    peek: view.peek,
    path: note && focus ? pathOf(note.edges, focus) : null,
    onOpen: open,
    onHover: view.setHov,
    draft: draft !== null,
    at: atLook,
    edit: ed.edit,
    fresh: draft ? null : fresh.fresh?.marks ?? null,
    tables: busy || draft ? null : { remove: (id, name) => void ed.deleteTable(id, name), readers: (id) => readersOf(note, id) },
    follow: followLook(trace.follow, note),
  };
  const nameOf = (id: string) => {
    const found = note ? find(note, id) : null;
    return found ? label(found, view.names) : id;
  };
  const ask = async (words: string) => {
    fresh.clear();
    const started = await server.ask(words, att, planFirst && !state?.note, steps);
    if (started) setAtt([]);
    return started;
  };
  const upload = async (files: File[]) => {
    const done = await server.upload(files);
    if (done) setSaid((before) => [...before, done]);
  };
  const remove = (target: Table) => void ed.deleteTable(target.id, target.name);
  const switchNote = async (act: () => Promise<unknown>) => {
    view.setSel(null);
    fresh.clear();
    setSaid([]);
    setAtt([]);
    await act();
  };
  const allOpen = view.shut.length === 0;
  const title = state?.title ?? note?.title ?? "Untitled transform";
  const canRename = server.loaded && !busy && !draft;
  const clearNote = async () => {
    setClearAsk(false);
    await switchNote(async () => (await server.clearNote()) && ed.say("Note cleared. It is empty, with its name."));
  };
  const word = stateWord(server.loaded, note, state?.version ?? null, tables.length);
  const menus = menusOf({ server, busy: busy !== null || ed.running, switchNote, say: ed.say, onMakeCurrent: (n) => { fresh.clear(); void ed.makeCurrent(n); }, canRename, onClear: () => setClearAsk(true) });

  return (
    <div className="app">
      <LyricHeader title="Studio" />
      <LyricSecondaryHeader
        workflowName="AI-first transform"
        pageName={server.loaded ? `[NCT] ${title}` : "[NCT]"}
        views={note && !plan ? [{ value: "flow", label: "Flow" }, { value: "code", label: "Code" }] : undefined}
        view={view.mode}
        onView={(mode) => view.setMode(mode as "flow" | "code")}
        rightSection={
          <span id="state" className="k-meta">
            {word}
          </span>
        }
      />
      <div className="app-body">
        <Agent
          open={panels.agentOpen}
          onOpen={panels.setAgentOpen}
          said={said}
          chat={state?.chat ?? []}
          busy={busy}
          tables={tables.length}
          width={panels.agentW}
          version={state?.version ?? null}
          canUndo={state?.can_undo ?? false}
          text={text}
          onText={setText}
          onAsk={ask}
          onSee={open}
          onExplore={explore}
          onUndo={() => { fresh.clear(); void ed.undo(); }}
          draft={draft}
          att={att}
          onToggleAtt={toggleAtt}
          onDecide={async (accept) => {
            const was = draft;
            const version = await ed.decide(accept);
            if (accept && version && was) fresh.keep(was, version);
          }}
          plan={plan}
          onPlan={ed.plan}
          planFirst={server.loaded && !note ? planFirst : null}
          onPlanFirst={setPlanFirst}
          steps={steps}
          onSteps={setSteps}
          onWide={panels.toggleWide}
          onDrag={panels.dragAgent}
          onReset={panels.resetAgent}
          onAssume={ed.edit ? (words, step) => prefill(`Change this: "${words}". Instead, `, [refOf(note!, step, view.names)]) : null}
        />
        <div className={"center" + (panels.tableMax && el && !plan && view.mode === "flow" ? " tb-max" : "")}>
          {view.mode === "code" && state?.note && !plan ? (
            <CodeView note={state.note} stamp={stamp} onOpen={open} />
          ) : (
            <>
              <div className="center-main">
                <div className="center-scroll" onClick={() => view.setSel(null)}>
                  <div className="page4" onClick={(e) => e.stopPropagation()}>
                    {!server.loaded ? (
                      <div id="note-loading" className="k-meta">
                        Loading the note
                      </div>
                    ) : (
                      <>
                        <Title
                          title={title}
                          tables={tables.length}
                          note={note}
                          version={state?.version ?? null}
                          names={view.names}
                          onNames={view.setNames}
                          allOpen={allOpen}
                          onExpandAll={() => view.setShut(allOpen && note ? note.groups.map((g) => g.id) : [])}
                          onRename={canRename ? (name) => ed.rename("note", name, title) : null}
                          notesMenu={menus.notes}
                          versionsMenu={menus.versions}
                          onFind={open}
                          strip={trace.follow ? <FollowStrip follow={trace.follow} from={nameOf(trace.follow.shown)} filtersOn={trace.filtersOn} onClear={trace.clear} /> : !draft && fresh.fresh && <FreshStrip fresh={fresh.fresh} onClear={fresh.clear} />}
                          stale={state?.stale && state.note && <Stale stale={state.stale} tables={tables} running={ed.running || busy !== null || draft !== null} onRun={() => void ed.run()} />}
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
                        />
                      </>
                    )}
                  </div>
                </div>
                <Toast
                  key={ed.told?.id ?? "error"}
                  text={ed.told?.t ?? server.error}
                  undo={ed.told?.undo}
                  onClose={() => (ed.told ? ed.clear() : server.clearError())}
                />
              </div>
              {el && !plan && (
                <TableBelow
                  el={el}
                  name={label(el, view.names)}
                  stamp={stamp}
                  folded={view.folded}
                  onFold={view.setFolded}
                  tab={view.tab}
                  onTab={view.setTab}
                  say={ed.say}
                  find={trace}
                  nameOf={nameOf}
                  onKeep={ed.edit ? (words, id) => prefill(words, [refOf(note!, id, view.names)]) : null}
                  at={atLook}
                  check={checkLookOf({ server, note, draft: draft !== null, busy: busy !== null || ed.running, names: view.names, fresh, say: ed.say, prefill, open })}
                  size={{ max: panels.tableMax, setMax: panels.setTableMax, height: panels.tableH, drag: panels.dragTable }}
                />
              )}
            </>
          )}
        </div>
        {el && view.detailsOpen && view.mode === "flow" && (
          <Details
            key={el.id}
            el={el}
            note={note}
            names={view.names}
            view={view}
            at={atLook}
            onClose={() => view.setDetailsOpen(false)}
            onDelete={remove}
            edit={ed.edit}
            width={panels.detW}
            onDrag={panels.dragDetails}
            onReset={panels.resetDetails}
          />
        )}
      </div>
      {clearAsk && <ClearBox tables={tables.length} onYes={() => void clearNote()} onNo={() => setClearAsk(false)} />}
    </div>
  );
}
