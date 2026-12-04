// The six tags of a step, and what each one means in a tooltip.
import type { Tag } from "../types";

export const TAGS: Record<Tag, string> = {
  clean: "Clean",
  filter: "Filter",
  join: "Join",
  union: "Union",
  aggregate: "Aggregate",
  calculate: "Calculate",
};

export const TAG_HELP: Record<Tag, string> = {
  clean: "Fixes names, types or spellings. Rows stay the same.",
  filter: "Keeps some rows and drops the rest.",
  join: "Joins another table to add columns.",
  union: "Stacks tables on top of each other.",
  aggregate: "Groups rows and aggregates them.",
  calculate: "Works out new columns from the ones it has.",
};
