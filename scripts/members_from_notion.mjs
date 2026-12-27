// Rebuild src/_data/members.json from the "WICIP Members" Notion database.
// Runs in the deploy workflow when the NOTION_TOKEN secret is set. Without it,
// or if Notion fails, the committed members.json is used unchanged.
// Only rows with "Show on site" ticked are published, and no email is ever read.
import { writeFileSync } from "node:fs";

const TOKEN = process.env.NOTION_TOKEN;
const SOURCE = process.env.NOTION_MEMBERS_SOURCE || "4434de74-2e9e-8125-a777-000b0b65ec7a";
if (!TOKEN) { console.log("NOTION_TOKEN not set, keeping members.json as committed."); process.exit(0); }

const text = (p) => (p?.title || p?.rich_text || []).map((t) => t.plain_text).join("").trim();
const multi = (p) => (p?.multi_select || []).map((o) => o.name);
// Sort by surname, ignoring pronouns in brackets.
const surname = (n) => n.replace(/\(.*?\)/g, "").trim().split(/\s+/).pop().toLowerCase();

async function query() {
  const rows = [];
  let cursor;
  do {
    const res = await fetch(`https://api.notion.com/v1/data_sources/${SOURCE}/query`, {
      method: "POST",
      headers: { Authorization: `Bearer ${TOKEN}`, "Notion-Version": "2025-09-03", "Content-Type": "application/json" },
      body: JSON.stringify({ filter: { property: "Show on site", checkbox: { equals: true } }, start_cursor: cursor, page_size: 100 }),
    });
    if (!res.ok) throw new Error(`Notion ${res.status}: ${await res.text()}`);
    const data = await res.json();
    rows.push(...data.results);
    cursor = data.has_more ? data.next_cursor : undefined;
  } while (cursor);
  return rows;
}

try {
  const members = (await query())
    .map(({ properties: p }) => ({
      name: text(p["Name"]),
      institution: text(p["Institution"]),
      stage: p["Career stage"]?.select?.name || "",
      collab: (p["Open to collaboration"]?.select?.name || "").toLowerCase(),
      interests: text(p["Research interests"]),
      areas: multi(p["Interest areas"]),
      groups: multi(p["Groups"]),
      link: p["Link"]?.url || "",
    }))
    .filter((m) => m.name)
    .sort((a, b) => surname(a.name).localeCompare(surname(b.name)) || a.name.localeCompare(b.name));
  if (members.length < 10) throw new Error(`only ${members.length} members returned, refusing to overwrite`);
  writeFileSync("src/_data/members.json", JSON.stringify({ updated: new Date().toISOString().slice(0, 10), members }, null, 1) + "\n");
  console.log(`Wrote ${members.length} members from Notion.`);
} catch (e) {
  console.log(`Notion sync skipped (${e.message}); keeping members.json as committed.`);
}
