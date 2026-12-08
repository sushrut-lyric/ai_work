// The count line of the table under the page, in words, and the two ways to start a follow from it.
// Every number is the server's: the total of the rows call, or of what was followed.
import { Button, Tooltip } from "@mantine/core";

import { fmt, plural } from "../base/format";
import type { El } from "../page/elements";
import type { Lens, RowsView } from "../types";
import type { FollowState } from "../useFollow";
import type { Tab } from "../useView";

const SHOWN = 100;

type Props = {
  el: El;
  rows: RowsView;
  tab: Tab;
  lens: Lens | undefined;
  find: FollowState;
  matched: string[] | null; // set when these are the rows something followed came from
  canPick: boolean;
  picked: number | null;
};

export function RowsCount({ el, rows, tab, lens, find, matched, canPick, picked }: Props) {
  const total = rows.total;
  const filtered = !!lens?.filter.rules.length;
  const first = `Showing the first ${fmt(Math.min(SHOWN, rows.rows.length))}${canPick ? ". Click a row to follow it back" : ""}`;
  const words =
    el.kind === "check" && total === 0
      ? "No rows. The check passed."
      : matched
        ? total === 0
          ? "No row here matches what you follow"
          : `${plural(total, "row")} ${find.follow?.filter || find.follow?.ask.all ? "these rows" : "this row"} came from`
        : filtered
          ? `${fmt(total)} ${total === 1 ? "row matches" : "rows match"}`
          : plural(total, "row");
  const following = find.follow !== null;
  return (
    <>
      <span className="k-meta num">
        <Tooltip label={matched ? `Matched on ${matched.join(", ")}` : first} withArrow openDelay={300}>
          <span>{words}</span>
        </Tooltip>
      </span>
      {tab === "data" && canPick && filtered && total > 0 && !following && (
        <Button id="follow-filter" size="compact-xs" variant="default" onClick={(e) => { e.stopPropagation(); void find.followFilter(el.id, lens!.filter, total); }}>
          Follow {total === 1 ? "it" : `these ${fmt(total)}`} back
        </Button>
      )}
      {el.kind === "check" && canPick && picked === null && total > 0 && find.follow?.shown !== el.id && (
        <Tooltip label="Walk back from every table the check reads: where these rows come from, and where they have no match" withArrow multiline w={260} openDelay={300}>
          <Button id="follow-all" size="compact-xs" variant="default" onClick={(e) => { e.stopPropagation(); void find.followAll(el.id, total); }}>
            Follow {total === 1 ? "it" : `all ${fmt(total)}`} back
          </Button>
        </Tooltip>
      )}
      {picked !== null && find.pick && find.follow?.shown !== el.id && (
        <Button id="follow-btn" size="compact-xs" variant="default" onClick={(e) => { e.stopPropagation(); void find.followRow(el.id, find.pick!); }}>
          Follow this row back
        </Button>
      )}
    </>
  );
}
