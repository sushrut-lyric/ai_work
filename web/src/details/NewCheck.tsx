// One new check before it is added (G12): its name, which you can change, and what it says about
// the rows as they are, from a try on the server. Add makes a version at once, with Undo.
import { Button, Tooltip } from "@mantine/core";
import { useEffect, useState } from "react";

import { api } from "../api";
import { plural } from "../base/format";
import { Sub, Warn } from "../base/parts";
import type { CheckRule, CheckTry } from "../types";

/** What a check from Explore needs of the page: null when no check can be made here. */
export type CheckLook = {
  off: string | null; // why Add is refused now: the agent works, a draft waits, nothing is built
  titles: string[]; // the checks on the note, so a second with the same name is refused
  add: (on: string, rule: CheckRule, title: string) => Promise<string | null>; // the new check's id
  tell: (words: string, on: string) => void; // Something else: pre-fills the ask
  open: (id: string) => void;
};

type Props = { on: string; rule: CheckRule; where: string; look: CheckLook; onDone: (id: string | null) => void };

export function NewCheck({ on, rule, where, look, onDone }: Props) {
  const key = JSON.stringify(rule);
  const [got, setGot] = useState<{ key: string; t: CheckTry } | { key: string; error: string } | null>(null);
  const [title, setTitle] = useState<string | null>(null);
  useEffect(() => {
    let current = true;
    api.tryCheck(on, JSON.parse(key) as CheckRule).then(
      (t) => current && setGot({ key, t }),
      (e: Error) => current && setGot({ key, error: e.message }),
    );
    return () => {
      current = false;
    };
  }, [key, on]);
  const found = got && got.key === key ? got : null;
  const tried = found && "t" in found ? found.t : null;
  const name = (title ?? tried?.title ?? "").trim();
  const dup = look.titles.includes(name.toLowerCase());
  const why = look.off ?? (dup ? "A check with this name is on the note already" : null);
  return (
    <div id="new-check" className="px-newck" onClick={(e) => e.stopPropagation()}>
      <div className="k-meta">New check on {where}</div>
      {found && "error" in found ? (
        <div className="k-meta">{found.error}</div>
      ) : !tried ? (
        <div className="k-meta">Trying it on the rows</div>
      ) : (
        <>
          <input id="ck-title" className="tt-in px-ck-t" value={title ?? tried.title} onChange={(e) => setTitle(e.target.value)} />
          <div id="ck-result" className="px-line k-meta px-ck-res">
            {tried.rows ? <Warn s={12} /> : <Sub n="tick" s={12} />}
            <span>
              {tried.rows
                ? `Fails now on ${plural(tried.rows, "row")}. It is added anyway and shows those rows, until the data changes.`
                : "Passes on the rows as they are. It runs again on every run."}
            </span>
          </div>
        </>
      )}
      <div className="cmp-foot" style={{ marginTop: 6 }}>
        <Button size="compact-xs" variant="default" ml="auto" onClick={() => onDone(null)}>
          Cancel
        </Button>
        <Tooltip label={why ?? "Added at once as a new version, with Undo. No step runs again"} withArrow multiline w={240} openDelay={200}>
          <span>
            <Button id="ck-add" size="compact-xs" variant="filled" color="dark" disabled={!!why || !tried || !name} onClick={async () => onDone(await look.add(on, rule, name))}>
              Add check
            </Button>
          </span>
        </Tooltip>
      </div>
    </div>
  );
}

/** After Add: a link to the new card. */
export const Added = ({ id, look }: { id: string; look: CheckLook }) => (
  <button className="k-link k-meta px-added" onClick={(e) => { e.stopPropagation(); look.open(id); }}>
    <Sub n="tick" s={11} />
    Check added. See it
  </button>
);
