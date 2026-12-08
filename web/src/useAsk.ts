// The ask box and what goes with the next ask: the words typed, what @ points at, Plan first, Fewer
// or More steps, and what the page said about uploads. Plain state: the server's lives in useServer.
import { useState } from "react";

import type { Said } from "./agent/Agent";
import type { Attached, Steps } from "./types";
import type { useServer } from "./useServer";

type Props = {
  server: ReturnType<typeof useServer>;
  openAgent: () => void;
  onAsk: () => void; // an ask clears the marks a change left (G9)
};

export function useAsk({ server, openAgent, onAsk }: Props) {
  const [text, setText] = useState(""); // a slot or a menu can start it for the builder
  const [said, setSaid] = useState<Said[]>([]);
  const [att, setAtt] = useState<Attached[]>([]);
  const [planFirst, setPlanFirst] = useState(false);
  const [steps, setSteps] = useState<Steps>("clear");
  return {
    text, setText, said, att, planFirst, setPlanFirst, steps, setSteps,
    /** Fills the ask box and points it at `at`, for the builder to finish and send. */
    prefill: (words: string, at: Attached[]) => {
      setText(words);
      setAtt(at);
      openAgent();
      setTimeout(() => document.querySelector<HTMLTextAreaElement>("#composer textarea")?.focus(), 80);
    },
    toggleAtt: (item: Attached) => {
      setAtt((a) => (a.some((x) => x.key === item.key) ? a.filter((x) => x.key !== item.key) : [...a, item]));
      openAgent();
    },
    ask: async (words: string) => {
      onAsk();
      const started = await server.ask(words, att, planFirst && !server.state?.note, steps);
      if (started) setAtt([]);
      return started;
    },
    upload: async (files: File[]) => {
      const done = await server.upload(files);
      if (done) setSaid((before) => [...before, done]);
    },
    /** Another note: nothing said or pointed at carries over. */
    reset: () => {
      setSaid([]);
      setAtt([]);
    },
  };
}
