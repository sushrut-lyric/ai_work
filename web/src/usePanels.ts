// How wide the agent and Details are, how tall the table under the page is, and who gives way. Plain state.
import { useEffect, useRef, useState, type MouseEvent } from "react";

import { WIDE } from "./agent/Agent";

const AGENT = { start: 360, min: 280, max: 680, wide: 520 };
const DETAILS = { start: 340, min: 300, max: 620 };
const TABLE = { start: 300, min: 150, flow: 120 }; // flow: what the flow keeps above a dragged table
const PAGE_MIN = 880; // narrower than this between the panels, and the agent folds while Details is open

const clamp = (x: number, r: { min: number; max: number }) => Math.max(r.min, Math.min(r.max, x));

export function usePanels(detailsShown: boolean, closeDetails: () => void) {
  const [agentOpen, setAgentOpen] = useState(true);
  const [agentW, setAgentW] = useState(AGENT.start);
  const [detW, setDetW] = useState(DETAILS.start);
  const [winW, setWinW] = useState(window.innerWidth);
  const [tableMax, setTableMax] = useState(false);
  const [tableH, setTableH] = useState(TABLE.start); // kept for the session (G1)
  const autoFold = useRef(false);
  useEffect(() => {
    const esc = (e: KeyboardEvent) => e.key === "Escape" && setTableMax(false);
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, []);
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
    toggleWide: () => {
      const to = agentW >= WIDE ? AGENT.start : AGENT.wide;
      if (to > agentW && detailsShown && winW - to - detW < PAGE_MIN) closeDetails(); // G2: three do not fit
      setAgentW(to);
    },
    tableMax,
    setTableMax,
    tableH,
    dragTable: (e: MouseEvent<HTMLElement>) => dragTable(e, (h) => {
      setTableMax(false);
      setTableH(h);
    }),
    dragDetails: (x: number) => setDetW(clamp(winW - x, DETAILS)),
    resetDetails: () => setDetW(DETAILS.start),
  };
}

/** The table's top edge, dragged: its height follows the pointer, leaving the flow some room. */
function dragTable(e: MouseEvent<HTMLElement>, set: (h: number) => void) {
  e.preventDefault();
  e.stopPropagation();
  const box = e.currentTarget.parentElement!.parentElement!.getBoundingClientRect();
  document.body.classList.add("dragging");
  const move = (ev: globalThis.MouseEvent) =>
    set(Math.round(Math.max(TABLE.min, Math.min(box.bottom - ev.clientY, box.height - TABLE.flow))));
  const up = () => {
    document.removeEventListener("mousemove", move);
    document.removeEventListener("mouseup", up);
    document.body.classList.remove("dragging");
  };
  document.addEventListener("mousemove", move);
  document.addEventListener("mouseup", up);
}
