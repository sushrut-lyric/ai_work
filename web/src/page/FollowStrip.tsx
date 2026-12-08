// The one line at the top while following: what is followed, and Clear all, which ends the follow
// and clears every filter.
import { I } from "../base/icons";
import { plural } from "../base/format";
import { filterWord } from "../details/lens";
import type { Followed } from "../useFollow";

type Props = { follow: Followed; from: string; filtersOn: boolean; onClear: () => void };

export function FollowStrip({ follow, from, filtersOn, onClear }: Props) {
  const what = follow.ask.all ? `all ${plural(follow.n, "row")} of ${from}` : follow.filter ? `${plural(follow.n, "row")} of ${from}` : `1 row of ${from}`;
  const which = follow.ask.all
    ? "every row that breaks it"
    : follow.filter
      ? filterWord(follow.filter)
      : Object.values(follow.ask.row ?? {}).map((v) => v ?? "empty").join(" · ");
  return (
    <div id="follow" className="tt-strip">
      <I n="lineage" s={13} />
      <span className="t">
        <b>Following {what}</b>
        <span className="k-meta">
          {" "}· {which}
          {filtersOn && !follow.filter && !follow.ask.all ? " · filters on" : ""}
        </span>
      </span>
      <button id="follow-stop" className="tt-link" onClick={onClear}>
        Clear all
      </button>
    </div>
  );
}
