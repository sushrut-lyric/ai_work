// A CSV of rows the page already holds: the rows something followed came from, which no rows call can read.
import type { RowsView } from "../types";

const cell = (v: string | null): string => (v === null ? "" : /[",\n]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v);

export function saveCsv(name: string, rows: RowsView, hide: string[]): void {
  const keep = rows.columns.map((c, j) => (hide.includes(c.name) ? -1 : j)).filter((j) => j >= 0);
  const lines = [keep.map((j) => cell(rows.columns[j].name)).join(","), ...rows.rows.map((r) => keep.map((j) => cell(r[j])).join(","))];
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([lines.join("\n") + "\n"], { type: "text/csv" }));
  link.download = name.replace(/[^\w .-]+/g, "_") + ".csv";
  link.click();
  URL.revokeObjectURL(link.href);
}
