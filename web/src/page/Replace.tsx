// A file whose table exists: replace it only after a yes, since the note goes out of date.
import { Button } from "@mantine/core";

import { I } from "../base/icons";

type Props = { files: File[]; onYes: () => void; onNo: () => void };

export function Replace({ files, onYes, onNo }: Props) {
  return (
    <div id="replace" className="rej px-confirm">
      <span className="k-ic">
        <I n="warn" s={13} />
      </span>
      <div>
        <div className="t">{files.map((f) => f.name).join(", ")}</div>
        <div className="k-meta">A table with this name exists. Replace it? The note will be out of date until you run it.</div>
        <div className="px-line" style={{ marginTop: 6 }}>
          <Button id="replace-no" size="compact-xs" variant="default" onClick={onNo}>
            Cancel
          </Button>
          <Button id="replace-yes" size="compact-xs" variant="filled" color="dark" onClick={onYes}>
            Replace
          </Button>
        </div>
      </div>
    </div>
  );
}
