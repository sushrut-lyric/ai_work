// The version the note is on, top right of the title, and the list of every built or accepted
// version: Make current points the note at an older one. Nothing is deleted.
import { useEffect, useState } from "react";

import { api } from "../api";
import { plural } from "../base/format";
import { I } from "../base/icons";
import type { VersionItem } from "../types";

type Props = {
  version: number;
  busy: boolean;
  onPick: (n: number) => void;
};

/** What a version did, in words: the ask that made it, else what changed by rule. */
function what(v: VersionItem): string {
  if (v.ask) return v.ask;
  if (!v.changed) return "The first version.";
  const words = (["added", "modified", "removed"] as const).filter((k) => v.changed![k] > 0).map((k) => `${plural(v.changed![k], "card")} ${k}`);
  return words.length ? words.join(", ") + "." : "Names only.";
}

function when(at: string): string {
  return new Date(at).toLocaleString(undefined, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}

export function VersionsMenu({ version, busy, onPick }: Props) {
  const [list, setList] = useState<VersionItem[] | null>(null);
  useEffect(() => {
    const close = () => setList(null);
    window.addEventListener("click", close);
    return () => window.removeEventListener("click", close);
  }, []);
  const toggle = async () => {
    if (list) return setList(null);
    try {
      setList(await api.versions()); // read each time it opens: the note read stays as it is
    } catch {
      setList(null);
    }
  };
  return (
    <span className="more-w">
      <button
        id="versions-btn"
        className="k-link k-meta"
        onClick={(e) => {
          e.stopPropagation();
          void toggle();
        }}
      >
        Version {version}
        <I n="chevDown" s={11} />
      </button>
      {list && (
        <div id="versions" className="menu px-notes px-vers" onClick={(e) => e.stopPropagation()}>
          {list.map((v) => (
            <div key={v.n} className="px-ver">
              <div style={{ minWidth: 0, flex: 1 }}>
                <div className="t">
                  Version {v.n}
                  {v.current ? " · current" : ""}
                </div>
                <div className="k-meta">{what(v)}</div>
                <div className="k-meta">{when(v.at)}</div>
              </div>
              {!v.current && (
                <button
                  id={"current-" + v.n}
                  className="k-link k-meta"
                  disabled={busy}
                  onClick={() => {
                    setList(null);
                    onPick(v.n);
                  }}
                >
                  Make current
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </span>
  );
}
