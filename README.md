# WICIP Network website

The public site of the Women in Comparative & International Politics (WICIP) Network.
Built with [Eleventy](https://www.11ty.dev/) and published by GitHub Pages through
the Actions workflow in `.github/workflows/deploy.yml` on every push to `main`.

## Run it locally

```
npm install
npm start          # http://localhost:8080, rebuilds on save
npm run build      # writes _site/
```

## Where the content lives

| Page | File | Data |
|---|---|---|
| Home | `src/index.njk` | `site.json`, `meetings.json` |
| Schedule | `src/schedule.njk` | `meetings.json` |
| Session library, session pages, advice | `src/sessions.njk`, `src/session.njk`, `src/advice.njk` | `wicipSessions.json`, `wicipTranscripts.json` |
| Opportunities | `src/opportunities.njk` | `opportunities.json` (generated) |
| Members, Groups | `src/members.njk`, `src/groups.njk` | `members.json` (from Notion) |

All meetings are stored as 15:00 UTC. The page shows each visitor their own local
time with `src/assets/js/localtime.js`. Never type local times into the site.

## Monthly upkeep

1. **Opportunities.** The newsletter runner (`newsletter/run_newsletter.py` in the WICIP
   folder) offers this as its last step. To run it by hand:
   `python3 scripts/export_opportunities.py`, then commit `src/_data/opportunities.json`.
   The export drops expired rows, off-topic job-board posts, anything matching the
   newsletter's private-item filter, and the contact email column.
2. **New session.** Add the entry to `src/_data/wicipSessions.json` (and the transcript to
   `wicipTranscripts.json`), the public slides to `src/assets/files/wicip/`, and run
   `python3 scripts/wicip_og.py` for the link-preview image. Then
   `python3 scripts/sync_personal_site.py` copies the session to elisadamico.net.
3. **Schedule.** Add or edit meetings in `src/_data/meetings.json` (ISO dates).
4. **Members.** Members are kept in the "WICIP Members" Notion database (Show on site
   ticked). `members.json` is regenerated from it on request. Never add email addresses.

## Privacy

This repo is public. Do not commit the member roster, email exports, newsletter drafts,
or anything with personal contact details. Before pushing a data change, a quick check:
`grep -rhoE "[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}" _site | sort -u` should list only
the organizer's address.

## Domain

`src/CNAME` sets the custom domain once it is bought. Without it, the site is served at
the organization's `github.io` address.
