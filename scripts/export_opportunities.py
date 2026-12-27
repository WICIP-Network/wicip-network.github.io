"""Publish the WICIP opportunities spreadsheet to the website.

Reads "WICIP Opportunities and Calls.xlsx" (written by the newsletter scraper),
keeps open and relevant rows, and writes src/_data/opportunities.json.

Run from the repo root after each newsletter cycle:
    python3 scripts/export_opportunities.py [path/to/xlsx]

Privacy: the contact-email column is never exported, and every title is run
through the scraper's NEWSLETTER_EXCLUDE filter again before it is written.
"""
import importlib.util
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path

import pandas as pd

WICIP = Path.home() / "Documents/Academic Work/Assistant Professor/Spring 2026/WICIP"
XLSX = Path(sys.argv[1]) if len(sys.argv) > 1 else WICIP / "WICIP Opportunities and Calls.xlsx"
OUT = Path(__file__).resolve().parent.parent / "src/_data/opportunities.json"
TODAY = date.today()

# Reuse the scraper's own expiry and privacy rules, so the site and the
# newsletter never disagree about what is open or what is private.
spec = importlib.util.spec_from_file_location("wicip_scraper", WICIP / "newsletter/wicip_scraper.py")
scraper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scraper)

# The job boards return a lot of off-topic posts (engineering PhDs, admin
# roles). A job is shown when it has a category or its title matches a field
# WICIP members work in. Everything stays in the full Google Sheet.
RELEVANT = re.compile(
    r"politic|international|government|governance|policy|public affairs|social science|sociolog|"
    r"conflict|peace|security|migration|refugee|development studies|democra|human rights|"
    r"area studies|global|european|africa|asia|latin america|middle east|comparative|"
    r"economics|political economy|law and|methods|computational social|data science|climate",
    re.I,
)
# Natural-science and engineering titles that slip through on "climate" or
# "migration" (animal migration, climate modelling, infrastructure).
OFFTOPIC = re.compile(
    r"cloud|precipitation|rainfall|hydrolog|mangrove|seal\b|biodiversity|"
    r"aircraft|railway|historic buildings|climate model|extreme weather|air pollution|"
    r"\bCENTA\b|EPSRC|\bCDT\b|elite sport",
    re.I,
)


def clean(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    if isinstance(v, (datetime, pd.Timestamp)):
        return v.date().isoformat()
    s = str(v).strip()
    return "" if s.lower() == "nan" else s


def deadline_fields(v):
    """ISO date for sorting when the deadline parses, plus text to display."""
    d = scraper._parse_cell_date(v)
    if d is not None:
        return d.isoformat(), d.strftime("%B %-d, %Y")
    return "", clean(v)


def safe_link(url):
    url = clean(url)
    return url if url.startswith(("http://", "https://")) else ""


def private(title):
    return bool(scraper.is_excluded_entry(title))


sheets = pd.read_excel(XLSX, sheet_name=None)
rows, dropped = [], {"expired": 0, "off-topic": 0, "private": 0}

for _, r in sheets["Job Postings"].iterrows():
    title = clean(r.get("Job Title"))
    if not title:
        continue
    iso, text = deadline_fields(r.get("Deadline"))
    if iso and iso < TODAY.isoformat():
        dropped["expired"] += 1; continue
    if private(title):
        dropped["private"] += 1; continue
    blob = " ".join(clean(r.get(k)) for k in ("Job Title", "Department/School", "Category"))
    if OFFTOPIC.search(blob) or (not clean(r.get("Category")) and not RELEVANT.search(blob)):
        dropped["off-topic"] += 1; continue
    jt = clean(r.get("Job Type"))
    rows.append({
        "kind": "PhD funding" if jt.startswith("PhD") else "Job",
        "type": "Postdoc" if jt in ("Post-Doc", "Postdoc") else jt,
        "title": title,
        "org": clean(r.get("Institution")),
        "unit": clean(r.get("Department/School")),
        "region": clean(r.get("Region")),
        "field": clean(r.get("Category")),
        "deadline": iso, "deadlineText": text,
        "posted": clean(r.get("Date Posted")),
        "link": safe_link(r.get("Application Link")),
    })

for sheet, kind in (("Grants", "Grant"), ("Conferences & CFPs", "Call for papers")):
    for _, r in sheets[sheet].iterrows():
        title = clean(r.get("Grant Name"))
        if not title:
            continue
        if scraper._grant_is_expired(r.get("Deadline")):
            dropped["expired"] += 1; continue
        if private(title):
            dropped["private"] += 1; continue
        iso, text = deadline_fields(r.get("Deadline"))
        rows.append({
            "kind": kind,
            "type": clean(r.get("Field/Focus")) if kind == "Call for papers" else "",
            "title": title,
            "org": clean(r.get("Funder/Organization")),
            "unit": "",
            "region": clean(r.get("Country/Region")),
            "field": clean(r.get("Field/Focus")) if kind == "Grant" else "",
            "amount": clean(r.get("Amount")) if kind == "Grant" else "",
            "eligibility": clean(r.get("Eligibility")),
            "deadline": iso, "deadlineText": text,
            "link": safe_link(r.get("Link/Application")),
        })

# Dated deadlines first, soonest at the top; rolling and undated calls after.
rows.sort(key=lambda x: (x["deadline"] == "", x["deadline"], x["title"].lower()))
OUT.write_text(json.dumps({"updated": TODAY.isoformat(), "items": rows}, ensure_ascii=False, indent=1) + "\n")
counts = {k: sum(1 for x in rows if x["kind"] == k) for k in ("Job", "PhD funding", "Grant", "Call for papers")}
print(f"Wrote {len(rows)} opportunities to {OUT.relative_to(OUT.parents[2])}: {counts}. Left out: {dropped}.")
