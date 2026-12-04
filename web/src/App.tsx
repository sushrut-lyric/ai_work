// The page: header, agent, the note's page with its table cards, details, and the table under it.
import { useState } from "react";

import { Agent, type Said } from "./agent/Agent";
import { LyricHeader, LyricSecondaryHeader } from "./base/header";
import { plural } from "./base/format";
import { Toast } from "./base/parts";
import { Details } from "./details/Details";
import { TableBelow } from "./details/TableBelow";
import { Login } from "./Login";
import type { Names } from "./page/Card";
import { Page } from "./page/Page";
import { Title } from "./page/Title";
import type { Table } from "./types";
import { useServer } from "./useServer";

const AGENT_WIDTH = 340;

export function App() {
  const server = useServer();
  const { tables } = server;
  const [sel, setSel] = useState<string | null>(null);
  const [detailsOpen, setDetailsOpen] = useState(true);
  const [folded, setFolded] = useState(false);
  const [agentOpen, setAgentOpen] = useState(true);
  const [names, setNames] = useState<Names>("desc");
  const [showChecks, setShowChecks] = useState(true);
  const [said, setSaid] = useState<Said[]>([]);
  const [told, setTold] = useState<string | null>(null);

  if (server.signedOut) return <Login onDone={() => window.location.reload()} />;

  const selected = tables.find((t) => t.id === sel) ?? null;
  const open = (id: string) => {
    setSel(id);
    setDetailsOpen(true);
  };
  const upload = async (files: File[]) => {
    const done = await server.upload(files);
    if (done) setSaid((before) => [...before, done]);
  };
  const remove = async (table: Table) => {
    if (await server.remove(table.id)) {
      setSel(null);
      setTold(`Deleted ${table.name}. Upload the file again to bring it back.`);
    }
  };
  const state = tables.length ? `${plural(tables.length, "table")}, nothing built` : "New note";
  const nameOf = (t: Table) => (names === "desc" ? t.name : t.table);

  return (
    <div className="app">
      <LyricHeader title="Studio" />
      <LyricSecondaryHeader
        workflowName="AI-first transform"
        pageName="[NCT] Untitled transform"
        rightSection={
          <span id="state" className="k-meta">
            {state}
          </span>
        }
      />
      <div className="app-body">
        <Agent open={agentOpen} onOpen={setAgentOpen} said={said} tables={tables.length} width={AGENT_WIDTH} />
        <div className="center">
          <div className="center-main">
            <div className="center-scroll" onClick={() => setSel(null)}>
              <div className="page4" onClick={(e) => e.stopPropagation()}>
                <Title tables={tables.length} names={names} onNames={setNames} />
                <Page
                  tables={tables}
                  rejected={server.rejected}
                  loading={server.loading}
                  loaded={server.loaded}
                  names={names}
                  selected={sel}
                  showChecks={showChecks}
                  onShowChecks={setShowChecks}
                  onOpen={open}
                  onFiles={upload}
                />
              </div>
            </div>
            <Toast text={told ?? server.error} onClose={() => (told ? setTold(null) : server.clearError())} />
          </div>
          {selected && <TableBelow table={selected} name={nameOf(selected)} folded={folded} onFold={setFolded} />}
        </div>
        {selected && detailsOpen && (
          <Details
            key={selected.id}
            table={selected}
            names={names}
            onClose={() => setDetailsOpen(false)}
            onDelete={remove}
          />
        )}
      </div>
    </div>
  );
}
