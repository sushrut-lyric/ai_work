// Small parts every area uses: a quiet icon, a warning icon, and the note that says what you just did.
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

const TOAST_MS = 7000;

export function Toast({ text, onClose }: { text: string | null; onClose: () => void }) {
  useEffect(() => {
    if (!text) return;
    const timer = setTimeout(onClose, TOAST_MS);
    return () => clearTimeout(timer);
  }, [text, onClose]);
  if (!text) return null;
  return (
    <div id="toast" className="toast" onClick={(e) => e.stopPropagation()}>
      <span className="tx">{text}</span>
      <button className="x" onClick={onClose}>
        <I n="close" s={9} />
      </button>
    </div>
  );
}
