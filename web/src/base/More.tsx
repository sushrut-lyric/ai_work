// A card's menu, drawn on the body so no card or panel can clip it.
import { Tooltip } from "@mantine/core";
import { useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";

import type { MenuItem } from "../page/look";
import { I } from "./icons";

type Props = { id: string; items: MenuItem[]; open: boolean; onOpen: (id: string | null) => void; hover?: boolean };

export function More({ id, items, open, onOpen, hover }: Props) {
  const wrap = useRef<HTMLSpanElement>(null);
  const box = useRef<HTMLDivElement>(null);
  const [pos, setPos] = useState<{ left: number; top: number } | null>(null);
  useLayoutEffect(() => {
    if (!open || !wrap.current || !box.current) return setPos(null);
    const r = wrap.current.getBoundingClientRect();
    const m = box.current.getBoundingClientRect();
    const up = r.bottom + m.height + 12 > window.innerHeight;
    const left = Math.max(8, Math.min(r.right - m.width, window.innerWidth - m.width - 8));
    setPos({ left: Math.round(left), top: Math.round(up ? r.top - m.height - 4 : r.bottom + 4) });
  }, [open]);
  return (
    <span className="more-w" ref={wrap}>
      <Tooltip label="More" withArrow openDelay={400} disabled={open}>
        <button
          id={"more-" + id}
          className={"ask more" + (open ? " open" : "")}
          style={hover && !open ? undefined : { opacity: 1 }}
          onClick={(e) => {
            e.stopPropagation();
            onOpen(open ? null : id);
          }}
        >
          <I n="more" s={13} />
        </button>
      </Tooltip>
      {open &&
        createPortal(
          <div className="menu" ref={box} style={pos ?? { left: 0, top: 0, visibility: "hidden" }} onClick={(e) => e.stopPropagation()}>
            {items.map((it, i) =>
              it === "-" ? (
                <div key={i} className="sep" />
              ) : (
                <button
                  key={i}
                  className="mi"
                  disabled={Boolean(it.off)}
                  title={it.off ?? ""}
                  onClick={() => {
                    onOpen(null);
                    it.do();
                  }}
                >
                  <span>{it.t}</span>
                  {it.agent && (
                    <Tooltip label="The agent makes the change. You accept or reject it" withArrow position="right">
                      <span className="via">
                        <I n="at" s={11} />
                      </span>
                    </Tooltip>
                  )}
                </button>
              ),
            )}
          </div>,
          document.body,
        )}
    </span>
  );
}
