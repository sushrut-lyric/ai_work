// A section of the details panel that opens and folds, with a one-line summary while folded.
import type { ReactNode } from "react";

import { Sub } from "../base/parts";

type Props = {
  id: string;
  name: string;
  sum: string;
  open: boolean;
  onToggle: () => void;
  right?: ReactNode; // shown at the right of the heading while the section is open
  children: ReactNode;
};

export function Acc({ id, name, sum, open, onToggle, right, children }: Props) {
  return (
    <div id={id} className={"acc" + (open ? " open" : "")}>
      <div className="disc acc-h" onClick={onToggle}>
        <Sub n={open ? "chevDown" : "chevronRight"} s={12} />
        <span className="nm">{name}</span>
        {!open && <span className="k-meta sum">{sum}</span>}
        {open && right && (
          <span className="r" onClick={(e) => e.stopPropagation()}>
            {right}
          </span>
        )}
      </div>
      {open && <div className="acc-b">{children}</div>}
    </div>
  );
}
