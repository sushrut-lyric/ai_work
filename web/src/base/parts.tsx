// Small parts every area uses: a quiet icon, a warning icon, the add slot, and the note that says what you just did.
import { Tooltip } from "@mantine/core";
import { useEffect } from "react";

import { I } from "./icons";

export const Sub = ({ n, s = 13 }: { n: string; s?: number }) => (
  <span className="k-ic" style={{ color: "var(--other-text-subtle)" }}>
    <I n={n} s={s} />
  </span>
);

export const Warn = ({ s = 13 }: { s?: number }) => (
  <span className="sev-warning" style={{ display: "inline-flex" }}>
    <I n="warn" s={s} />
  </span>
);

/** One way to add, everywhere: a dashed slot at the end of the list it adds to. */
type SlotProps = { id: string; label: string; hint: string; onClick: () => void; quiet?: boolean; disabled?: boolean };

export const Slot = ({ id, label, hint, onClick, quiet, disabled }: SlotProps) => (
  <Tooltip label={hint} withArrow openDelay={400} multiline w={230}>
    <button
      id={id}
      className={"add-logic slim" + (quiet ? " quiet" : "")}
      disabled={disabled}
      onClick={(e) => {
        e.stopPropagation();
        onClick();
      }}
    >
      <I n="plus" s={12} />
      {label}
    </button>
  </Tooltip>
);

const TOAST_MS = 7000;

/** What you just did. With undo, said once with an Undo button, then gone. */
export function Toast({ text, onClose, undo }: { text: string | null; onClose: () => void; undo?: (() => void) | null }) {
  useEffect(() => {
    if (!text) return;
    const timer = setTimeout(onClose, TOAST_MS);
    return () => clearTimeout(timer);
  }, [text, onClose]);
  if (!text) return null;
  return (
    <div id="toast" className="toast" onClick={(e) => e.stopPropagation()}>
      <span className="tx">{text}</span>
      {undo && (
        <button
          id="toast-undo"
          className="k-link"
          onClick={() => {
            undo();
            onClose();
          }}
        >
          Undo
        </button>
      )}
      <button className="x" onClick={onClose}>
        <I n="close" s={9} />
      </button>
    </div>
  );
}
