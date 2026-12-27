// /opportunities/wicip-opportunities.csv: every open opportunity, one row each.
const COLUMNS = [
  ["Kind", "kind"], ["Type", "type"], ["Title", "title"], ["Organization", "org"], ["Department", "unit"],
  ["Region", "region"], ["Field", "field"], ["Amount", "amount"], ["Deadline", "deadlineText"],
  ["Deadline (ISO)", "deadline"], ["Link", "link"], ["Date posted", "posted"], ["Date added", "added"],
];
const cell = (v) => {
  const s = String(v ?? "");
  return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
};
export const data = { permalink: "/opportunities/wicip-opportunities.csv", eleventyExcludeFromCollections: true };
export function render({ openOpportunities }) {
  const lines = [COLUMNS.map(([h]) => h).join(",")];
  for (const o of openOpportunities) lines.push(COLUMNS.map(([, k]) => cell(o[k])).join(","));
  // The byte-order mark makes Excel read accented names correctly.
  return "\uFEFF" + lines.join("\r\n") + "\r\n";
}
