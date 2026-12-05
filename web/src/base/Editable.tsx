// A name you can change in place. A name changes no result, so it is not a change to review.
import { Tooltip } from "@mantine/core";
import { useState } from "react";

import { I } from "./icons";

type Props = { value: string; can: boolean; onSave: (name: string) => void; id?: string; cls?: string; hint?: string };

export function Editable({ value, can, onSave, id, cls, hint }: Props) {
  const [typed, setTyped] = useState<string | null>(null);
  if (!can) return <>{value}</>;
  const done = (save: boolean) => {
    const name = (typed ?? value).trim();
    setTyped(null);
    if (save && name && name !== value) onSave(name);
  };
  if (typed !== null)
    return (
      <input
        autoFocus
        id={id ? id + "-in" : undefined}
        className={"edit-in" + (cls ? " " + cls : "")}
        value={typed}
        onClick={(e) => e.stopPropagation()}
        onFocus={(e) => e.currentTarget.select()}
        onChange={(e) => setTyped(e.currentTarget.value)}
        onBlur={() => done(true)}
        onKeyDown={(e) => {
          if (e.key === "Enter") done(true);
          if (e.key === "Escape") done(false);
        }}
      />
    );
  return (
    <Tooltip label={hint ?? "Click to rename. A name changes no result"} withArrow openDelay={400}>
      <span
        id={id}
        className="editable"
        onClick={(e) => {
          e.stopPropagation();
          setTyped(value);
        }}
      >
        {value}
        <span className="pen">
          <I n="edit" s={11} />
        </span>
      </span>
    </Tooltip>
  );
}
