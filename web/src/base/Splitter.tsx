// The edge between a side panel and the page. Drag it, or double-click to put it back.
import type { MouseEvent } from "react";

type Props = { side: "agent" | "details"; onDrag: (x: number) => void; onReset: () => void };

export function Splitter({ side, onDrag, onReset }: Props) {
  const down = (e: MouseEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    const edge = e.currentTarget;
    edge.classList.add("on");
    const move = (ev: globalThis.MouseEvent) => onDrag(ev.clientX);
    const up = () => {
      document.removeEventListener("mousemove", move);
      document.removeEventListener("mouseup", up);
      document.body.classList.remove("dragging");
      edge.classList.remove("on");
    };
    document.addEventListener("mousemove", move);
    document.addEventListener("mouseup", up);
    document.body.classList.add("dragging");
  };
  return (
    <div
      id={"split-" + side}
      className={"split " + side}
      role="separator"
      title="Drag to resize. Double-click to put it back"
      onMouseDown={down}
      onDoubleClick={(e) => {
        e.stopPropagation();
        onReset();
      }}
      onClick={(e) => e.stopPropagation()}
    />
  );
}
