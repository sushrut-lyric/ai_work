// The lens in words: what an empty one is, whether one is on, and how a filter reads. Nothing is counted here.
import type { Lens, LensFilter, LensOp, LensRule } from "../types";

export const OPS: [LensOp, string][] = [["is", "is"], ["not", "is not"], ["has", "contains"], ["gt", "is more than"], ["lt", "is less than"], ["blank", "is empty"]];
export const NUMBER_TYPES = ["integer", "decimal"]; // the words the server uses for number columns

export const noLens = (): Lens => ({ hide: [], sort: [], filter: { any: false, rules: [] } });
export const lensOn = (l: Lens | undefined): boolean => !!l && (l.hide.length > 0 || l.sort.length > 0 || l.filter.rules.length > 0);
/** What the server reads: a sort or a filter. Hiding a column is the page's own. */
export const lensAsks = (l: Lens | undefined): boolean => !!l && (l.sort.length > 0 || l.filter.rules.length > 0);
const opWord = (op: LensOp): string => (OPS.find((o) => o[0] === op) ?? [op, op])[1];
export const ruleWord = (r: LensRule): string => (r.op === "blank" ? `${r.column} is empty` : `${r.column} ${opWord(r.op)} ${r.value}`);
export const filterWord = (f: LensFilter): string => f.rules.map(ruleWord).join(f.any ? " or " : " and ");
