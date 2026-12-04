// How the page writes a number and a count, the same everywhere.
export const fmt = (n: number): string => Number(n).toLocaleString("en-US");
export const plural = (n: number, word: string): string => `${fmt(n)} ${word}${n === 1 ? "" : "s"}`;
