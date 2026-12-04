// SQL as numbered lines. Used for the piece behind a plain line and for the whole query.
export function CodeLines({ text, start = 1, glue }: { text: string; start?: number; glue?: boolean }) {
  return (
    <div className={"codewrap" + (glue ? " glue" : "")}>
      {text.split("\n").map((line, i) => (
        <div key={i} className="cl">
          <span className="ln">{start + i}</span>
          <span>{line}</span>
        </div>
      ))}
    </div>
  );
}
