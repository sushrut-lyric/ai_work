// How wide the agent and Details are, and the agent giving way on a narrow window. Plain state.
import { useEffect, useRef, useState } from "react";

import { WIDE } from "./agent/Agent";

const AGENT = { start: 360, min: 280, max: 680, wide: 520 };
const DETAILS = { start: 340, min: 300, max: 620 };
const PAGE_MIN = 880; // narrower than this between the panels, and the agent folds while Details is open

const clamp = (x: number, r: { min: number; max: number }) => Math.max(r.min, Math.min(r.max, x));

export function usePanels(detailsShown: boolean) {
  const [agentOpen, setAgentOpen] = useState(true);
  const [agentW, setAgentW] = useState(AGENT.start);
  const [detW, setDetW] = useState(DETAILS.start);
  const [winW, setWinW] = useState(window.innerWidth);
  const autoFold = useRef(false);
  useEffect(() => {
    const resize = () => setWinW(window.innerWidth);
    window.addEventListener("resize", resize);
    return () => window.removeEventListener("resize", resize);
  }, []);
  const tight = winW - agentW - detW < PAGE_MIN;
  useEffect(() => {
    if (detailsShown && tight && agentOpen) {
      autoFold.current = true;
      setAgentOpen(false);
    }
    if ((!detailsShown || !tight) && autoFold.current) {
      autoFold.current = false;
      setAgentOpen(true);
    }
  }, [detailsShown, tight, agentOpen]);
  return {
    agentOpen,
    setAgentOpen: (open: boolean) => {
      autoFold.current = false;
      setAgentOpen(open);
    },
    agentW,
    detW,
    dragAgent: (x: number) => setAgentW(clamp(x, AGENT)),
    resetAgent: () => setAgentW(AGENT.start),
    toggleWide: () => setAgentW((w) => (w >= WIDE ? AGENT.start : AGENT.wide)),
    dragDetails: (x: number) => setDetW(clamp(winW - x, DETAILS)),
    resetDetails: () => setDetW(DETAILS.start),
  };
}
