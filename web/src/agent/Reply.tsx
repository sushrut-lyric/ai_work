// The agent's words, drawn as short paragraphs and lists, with **bold** and `code` (G13). No Markdown library.
import type { ReactNode } from "react";

type Block = { list: false; lines: string[] } | { list: true; items: string[] };

const ITEM = /^\s*(?:[-*•]|\d+[.)])\s+/;

/** Blank lines part paragraphs. A line that starts with "- ", "* " or "1." is a list item. */
export function blocksOf(text: string): Block[] {
  const blocks: Block[] = [];
  for (const line of text.replace(/\r/g, "").split("\n")) {
    const last = blocks.at(-1);
    if (!line.trim()) {
      if (last) blocks.push({ list: false, lines: [] });
    } else if (ITEM.test(line)) {
      if (last?.list) last.items.push(line.replace(ITEM, ""));
      else blocks.push({ list: true, items: [line.replace(ITEM, "")] });
    } else if (last && !last.list && last.lines.length) last.lines.push(line.trim());
    else blocks.push({ list: false, lines: [line.trim()] });
  }
  return blocks.filter((b) => (b.list ? b.items.length : b.lines.length));
}

/** **bold** and `code` inside one line; anything else stays as written. */
export function inline(text: string): ReactNode[] {
  return text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g).map((bit, i) =>
    bit.startsWith("**") && bit.endsWith("**") && bit.length > 4 ? (
      <b key={i}>{bit.slice(2, -2)}</b>
    ) : bit.startsWith("`") && bit.endsWith("`") && bit.length > 2 ? (
      <code key={i}>{bit.slice(1, -1)}</code>
    ) : (
      bit
    ),
  );
}

export function Reply({ text }: { text: string }) {
  return (
    <div className="reply">
      {blocksOf(text).map((b, i) =>
        b.list ? (
          <ul key={i}>
            {b.items.map((t, j) => (
              <li key={j}>{inline(t)}</li>
            ))}
          </ul>
        ) : (
          <p key={i}>{inline(b.lines.join(" "))}</p>
        ),
      )}
    </div>
  );
}
