// What the builder is doing on the page: the selected card, the pointer, folds, sections and Show. Plain state.
import { useState } from "react";

import type { Names } from "./page/elements";

const NAMES_KEY = "poc-names"; // Show is kept in the browser

type Mode = "flow" | "code";
export type Tab = "data" | "left" | "explore" | "before" | "after"; // the rows, Left out, Explore, or the rows only one side has

function savedNames(): Names {
  try {
    return window.localStorage.getItem(NAMES_KEY) === "table" ? "table" : "desc";
  } catch {
    return "desc";
  }
}

export function useView() {
  const [sel, setSel] = useState<string | null>(null);
  const [hov, setHov] = useState<string | null>(null); // the card under the pointer
  const [peek, setPeek] = useState<string | null>(null); // a card a link in Details points at
  const [detailsOpen, setDetailsOpen] = useState(true);
  const [folded, setFolded] = useState(false); // the table under the page
  const [tab, setTab] = useState<Tab>("data"); // what the table under the page shows
  const [shut, setShut] = useState<string[]>([]); // ids of folded groups
  const [sections, setSections] = useState<Record<string, boolean>>({});
  const [parts, setParts] = useState<number[]>([]); // How lines whose SQL is open
  const [allCode, setAllCode] = useState(false);
  const [mode, setMode] = useState<Mode>("flow");
  const [names, setNamesNow] = useState<Names>(savedNames);

  const open = (id: string, reveal?: string) => {
    setMode("flow");
    setSel(id);
    setTab("data");
    setDetailsOpen(true);
    setParts([]);
    setAllCode(false);
    setHov(null);
    if (reveal) setShut((s) => s.filter((g) => g !== reveal)); // a card in a folded group opens its group
  };
  const setNames = (value: Names) => {
    setNamesNow(value);
    try {
      window.localStorage.setItem(NAMES_KEY, value);
    } catch {
      // a browser that will not keep it still shows the choice
    }
  };
  const section = (name: string, auto = true) => ({
    open: sections[name] ?? auto,
    onToggle: () => setSections((s) => ({ ...s, [name]: !(s[name] ?? auto) })),
  });
  const togglePart = (i: number) => setParts((p) => (p.includes(i) ? p.filter((x) => x !== i) : [...p, i]));
  const toggleGroup = (id: string) => setShut((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]));

  return {
    sel, setSel, hov, setHov, peek, setPeek, detailsOpen, setDetailsOpen, folded, setFolded, tab, setTab,
    shut, setShut, toggleGroup, section, parts, togglePart, allCode, setAllCode,
    mode, setMode, names, setNames, open,
  };
}

export type View = ReturnType<typeof useView>;
