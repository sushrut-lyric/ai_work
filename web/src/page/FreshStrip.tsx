// After Accept: what the version changed, marked on the cards until the next ask or Clear marks (G9).
import { MarkCounts } from "../base/marks";
import type { Fresh } from "../useFresh";

export function FreshStrip({ fresh, onClear }: { fresh: Fresh; onClear: () => void }) {
  return (
    <div id="fresh" className="tt-strip px-fresh">
      <MarkCounts c={fresh.counts} words />
      <span className="t k-meta">in version {fresh.version}, marked on the cards</span>
      <button id="fresh-clear" className="tt-link" onClick={onClear}>
        Clear marks
      </button>
    </div>
  );
}
