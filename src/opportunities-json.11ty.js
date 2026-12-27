// /opportunities/wicip-opportunities.json: the open opportunities as data.
export const data = { permalink: "/opportunities/wicip-opportunities.json", eleventyExcludeFromCollections: true };
export function render({ openOpportunities, opportunities, today }) {
  return JSON.stringify({ updated: opportunities.updated, built: today, items: openOpportunities }, null, 1);
}
