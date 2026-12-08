// What a check from Explore needs of the page (G12): when Add is refused and why, the names on the
// note, Add with its mark and Undo, and Something else, which fills the ask box.
import type { CheckLook } from "./details/NewCheck";
import { refOf, type Names } from "./page/elements";
import type { Attached, NoteView } from "./types";
import type { useFresh } from "./useFresh";
import type { useServer } from "./useServer";

type Props = {
  server: ReturnType<typeof useServer>;
  note: NoteView | null; // the current version, or the draft while one waits
  draft: boolean;
  busy: boolean;
  names: Names;
  fresh: ReturnType<typeof useFresh>;
  say: (text: string, undo?: (() => void) | null) => void;
  prefill: (words: string, at: Attached[]) => void;
  open: (id: string) => void;
};

/** Why Add is refused now, in the builder's words, or null. */
function offWhy(note: NoteView | null, draft: boolean, busy: boolean): string | null {
  if (busy) return "The agent is working. Wait for it to finish";
  if (draft) return "A draft waits. Accept or reject it first";
  if (!note || note.status !== "current") return "Build the note first. Or tell the agent: it adds the check with the build";
  return null;
}

export function checkLookOf({ server, note, draft, busy, names, fresh, say, prefill, open }: Props): CheckLook {
  return {
    off: offWhy(note, draft, busy),
    titles: (note?.checks ?? []).map((c) => c.title.toLowerCase()),
    add: async (on, rule, title) => {
      const made = await server.addCheck(on, rule, title);
      if (!made) return null;
      fresh.mark(made.version, made.id);
      say(`Check added: ${title}. Version ${made.version}.`, () => {
        fresh.clear();
        void server.undo();
      });
      return made.id;
    },
    tell: (words, on) => prefill(words, note ? [refOf(note, on, names)] : []),
    open,
  };
}
