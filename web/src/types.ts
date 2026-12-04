// The shapes the API sends. Keep in step with api/tables/schema.py.
export type Column = { name: string; label: string; type: string };

export type Table = {
  id: string;
  table: string; // the SQL name
  name: string; // what the builder sees
  file: string;
  rows: number;
  columns: Column[];
  hash: string;
};

export type UploadResult = {
  ok: boolean;
  table: Table | null;
  file: string | null;
  reason: string | null;
};

export type RowsView = {
  total: number;
  columns: { name: string; type: string }[];
  rows: (string | null)[][];
};

export type Rejection = { file: string; reason: string };
