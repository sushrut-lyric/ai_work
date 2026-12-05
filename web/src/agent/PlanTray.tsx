// A plan waits the same way a draft does: pinned above the box, with Build it and Discard.
import { Button } from "@mantine/core";
import { useState } from "react";

import { plural } from "../base/format";
import type { NoteView } from "../types";

type Props = { plan: NoteView; busy: boolean; onPlan: (build: boolean) => Promise<void> };

export function PlanTray({ plan, busy, onPlan }: Props) {
  const [doing, setDoing] = useState<"build" | "discard" | null>(null);
  const act = async (build: boolean) => {
    setDoing(build ? "build" : "discard");
    try {
      await onPlan(build);
    } finally {
      setDoing(null);
    }
  };
  return (
    <div id="tray" className="tray">
      <div className="tr-h">
        <span className="tr-t">
          <b>Plan</b>
          <span className="k-meta">
            {plural(plan.steps.length, "step")}, {plural(plan.checks.length, "check")}. Nothing has run.
          </span>
        </span>
        <span className="tr-a">
          <Button id="discard" size="compact-xs" variant="default" disabled={busy || doing !== null} loading={doing === "discard"} onClick={() => void act(false)}>
            Discard
          </Button>
          <Button id="build-it" size="compact-xs" variant="filled" color="dark" disabled={busy || doing !== null} loading={doing === "build"} onClick={() => void act(true)}>
            Build it
          </Button>
        </span>
      </div>
      <div className="tr-l">
        <div className="tr-w in k-meta">Read the steps on the page. Say what to change, or build it.</div>
      </div>
    </div>
  );
}
