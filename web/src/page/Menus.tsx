// The two menus at the top right of the title: the notes of the workspace, and the versions of this one.
import { openNote } from "../api";
import type { useServer } from "../useServer";
import { NotesMenu } from "./NotesMenu";
import { VersionsMenu } from "./VersionsMenu";

type Props = {
  server: ReturnType<typeof useServer>;
  busy: boolean;
  switchNote: (act: () => Promise<unknown>) => Promise<void>;
  say: (text: string) => void;
  onMakeCurrent: (n: number) => void;
};

export function menusOf({ server, busy, switchNote, say, onMakeCurrent }: Props) {
  const { state } = server;
  const shown = state?.note;
  // the list is closed while a draft, a plan or a build waits (F23)
  const listed = shown && shown.status === "current" && !state?.draft && state?.version;
  return {
    notes: (
      <NotesMenu
        notes={server.notes}
        current={openNote.current()}
        onShow={() => void server.refreshNotes()}
        busy={busy}
        onPick={(id) => void switchNote(() => server.openNote(id))}
        onNew={() => void switchNote(server.newNote)}
        onDelete={() => void switchNote(async () => (await server.deleteNote()) && say("Note deleted."))}
      />
    ),
    versions: listed ? <VersionsMenu version={state.version!} busy={busy} onPick={onMakeCurrent} /> : null,
  };
}
