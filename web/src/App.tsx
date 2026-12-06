// The page: header, agent, the note's page with its cards, details, the table under it, and the code.
import { useEffect, useRef, useState } from "react";

import { Agent, type Said } from "./agent/Agent";
import { openNote } from "./api";
import { LyricHeader, LyricSecondaryHeader } from "./base/header";
import { Toast } from "./base/parts";
import { CodeView } from "./details/CodeView";
import { Details } from "./details/Details";
import { TableBelow } from "./details/TableBelow";
import { Login } from "./Login";
import { find, groupOf, label, refOf, type El } from "./page/elements";
import type { Look } from "./page/look";
import { FollowStrip } from "./page/FollowStrip";
import { NotesMenu } from "./page/NotesMenu";
import { Page } from "./page/Page";
import { pathOf } from "./page/path";
import { Stale } from "./page/Stale";
import { stateWord, Title } from "./page/Title";
import type { Attached, Table } from "./types";
import { useEdit } from "./useEdit";
import { useFollow } from "./useFollow";
import { usePanels } from "./usePanels";
import { useServer } from "./useServer";
import { useView } from "./useView";

const LARGE_NOTE = 12; // a note with more steps than this opens with its groups closed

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
  const closedFor = useRef<string | null>(null); // the note whose groups were closed when it first showed

  useEffect(() => {
    if (!note || note.status === "building" || closedFor.current === openNote.current()) return;
    closedFor.current = openNote.current();
    if (note.steps.length > LARGE_NOTE) view.setShut(note.groups.map((g) => g.id)); // a large note opens folded, so it reads at a glance
  }, [note, view]);

  const seen = useRef<number | null>(null); // the last ask this page has shown done
  const last = state?.chat.at(-1);
  useEffect(() => {
    if (!last) return;
    if (seen.current === null) {
      seen.current = last.status === "running" ? -1 : last.id; // what was done before the page opened is not opened again
      return;
    }
    if (last.status === "running" || seen.current === last.id) return;
    seen.current = last.id;
    const made = last.result && "visuals" in last.result ? last.result.visuals : undefined;
    if (made?.length) explore(made[made.length - 1].on); // a visual the agent added: show it where it is
  });

  const table = tables.find((t) => t.id === view.sel);
  const el: El | null = !view.sel ? null : note ? find(note, view.sel) : table ? { kind: "input", id: table.id, x: { ...table, used: false } } : null;
  const panels = usePanels(el !== null && view.detailsOpen && view.mode === "flow");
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

  const open = (id: string) => {
    const found = note ? find(note, id) : null;
    view.open(id, note && found ? groupOf(note, found)?.id : undefined);
  };
  const explore = (id: string) => {
    open(id);
    view.setTab("explore");
    view.setFolded(false);
  };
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
    follow: trace.follow && {
      shown: trace.follow.shown,
      start: note?.outputs.find((o) => o.id === trace.follow!.shown)?.step ?? trace.follow.shown,
      filter: trace.follow.filter !== null,
      at: trace.follow.at,
    },
  };
  const nameOf = (id: string) => {
    const found = note ? find(note, id) : null;
    return found ? label(found, view.names) : id;
  };
  const ask = async (words: string) => {
    const started = await server.ask(words, att, planFirst && !state?.note);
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
    setSaid([]);
    setAtt([]);
    await act();
  };
  const allOpen = view.shut.length === 0;
  const word = stateWord(server.loaded, note, state?.version ?? null, tables.length)
  const notesMenu = (
    <NotesMenu
      notes={server.notes}
      current={openNote.current()}
      onShow={() => void server.refreshNotes()}
      busy={busy !== null}
      onPick={(id) => void switchNote(() => server.openNote(id))}
      onNew={() => void switchNote(server.newNote)}
      onDelete={() => void switchNote(async () => (await server.deleteNote()) && ed.say("Note deleted."))}
    />
  );

  return (
    <div className="app">
      <LyricHeader title="Studio" />
      <LyricSecondaryHeader
        workflowName="AI-first transform"
        pageName={server.loaded ? `[NCT] ${note?.title ?? "Untitled transform"}` : "[NCT]"}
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
          onUndo={() => void ed.undo()}
          draft={draft}
          att={att}
          onToggleAtt={toggleAtt}
          onDecide={ed.decide}
          plan={plan}
          onPlan={ed.plan}
          planFirst={server.loaded && !note ? planFirst : null}
          onPlanFirst={setPlanFirst}
          onWide={panels.toggleWide}
          onDrag={panels.dragAgent}
          onReset={panels.resetAgent}
          onAssume={ed.edit ? (words, step) => prefill(`Change this: "${words}". Instead, `, [refOf(note!, step, view.names)]) : null}
        />
        <div className="center">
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
                          tables={tables.length}
                          note={note}
                          version={state?.version ?? null}
                          names={view.names}
                          onNames={view.setNames}
                          allOpen={allOpen}
                          onExpandAll={() => view.setShut(allOpen && note ? note.groups.map((g) => g.id) : [])}
                          onRename={ed.edit ? (name) => ed.edit!.rename("note", name, note?.title ?? "") : null}
                          notesMenu={notesMenu}
                          onFind={open}
                          strip={trace.follow && <FollowStrip follow={trace.follow} from={nameOf(trace.follow.shown)} filtersOn={trace.filtersOn} onClear={trace.clear} />}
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
    </div>
  );
}
