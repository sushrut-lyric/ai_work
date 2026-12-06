// Make current, as the server wrote it: the version the note is on now, what had to run, and Undo
// back to the version you were on.
import { plural } from "../base/format";
import type { Current } from "../types";

export function CurrentBlock({ made, onUndo }: { made: Current; onUndo: (() => void) | null }) {
  if (!made.ok) return <div className="k-meta">Version {made.version} could not be made current: {made.reason}. The note is as it was.</div>;
  const ran = made.ran ?? 0;
  const reused = made.reused ?? 0;
  return (
    <div id="made-current" className="done">
      <div>Version {made.version} is current again. Nothing was deleted: every version stays in the list.</div>
      {ran + reused > 0 && (
        <div className="k-meta" style={{ marginTop: 6 }}>
          Its tables had gone, so it ran first: {plural(ran, "step")} ran, {plural(reused, "step")} did not need to.
        </div>
      )}
      {onUndo && (
        <button id="undo" className="k-link" onClick={onUndo}>
          Undo
        </button>
      )}
    </div>
  );
}
