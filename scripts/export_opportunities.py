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
XLSX = Path(sys.argv[1]) if len(sys.argv) > 1 else WICIP / "newsletter" / "data" / "WICIP Opportunities and Calls.xlsx"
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
    r"economics|economist|economic analysis|digital public|political economy|law and|methods|computational social|data science|climate",
    re.I,
)
# Natural-science and engineering titles that slip through on "climate" or
# "migration" (animal migration, climate modelling, infrastructure).
# Calls from outside the social sciences that reach the inbox through
# interdisciplinary lists.
OFFTOPIC_CALLS = re.compile(
    r"quaternary|art and the city|huntington library|infectious|exposures and health|"
    r"cluster (1 )?health|travel medicine|history of discoveries|cyber security innovation|open-source software", re.I)
OFFTOPIC = re.compile(
    r"cloud|precipitation|rainfall|hydrolog|mangrove|seal\b|biodiversity|"
    r"aircraft|railway|historic buildings|climate model|extreme weather|air pollution|"
    r"\bCENTA\b|EPSRC|\bCDT\b|elite sport",
    re.I,
)

# Professional-services and technical posts that pass the field check because
# the employer is a politics school or the title says "international".
# Kept only if the title is also plainly academic.
STAFF = re.compile(
    r"advis[eo]r|manager|engineer|coordinator|administrator|officer|specialist|"
    r"recruit|admissions|alumni|stakeholder|public affairs|communications|marketing|"
    r"finance|accountant|librarian|technician|assistant to|executive assistant|secretary", re.I)
ACADEMIC = re.compile(
    r"professor|lecturer|fellow|postdoc|post-doc|post doctoral|postdoctoral|researcher|"
    r"research (officer|associate|assistant|scientist|scholar)|scholar|phd|studentship|"
    r"doctoral|instructor|faculty|chair\b|\bdean\b|tenure", re.I)
# Academic posts in fields outside WICIP's (they match on "climate", "policy", etc.).
OFFTOPIC_JOBS = re.compile(
    r"climate (change )?and health|heritage climate|food studies|social care|wind and flood|"
    r"museum|objects, journeys|spatial data science|urban data science|offshore energy law|"
    r"farm transformation|educational research", re.I)
# Non-academic roles: policy, programme and analyst posts, and research posts
# at employers that are not universities (think tanks, academies, councils,
# NGOs). University admin and IT posts are still dropped by STAFF above.
NONACAD_TITLE = re.compile(
    r"policy (fellow|associate|analyst|officer|advis[eo]r|researcher)|programme? (manager|associate|assistant|officer|director)|"
    r"\banalyst\b|economist|research (&|and) policy|practitioner|head of country|country programmes", re.I)
NONACAD_OK = re.compile(r"programme? (manager|associate|assistant|officer|director)|analyst|economist|head of country", re.I)
ACAD_ORG = re.compile(r"universit|college|school|polytechn|naval academy|military academy|doctoral training|graduate center|"
                      r"\bLSE\b|\bUCL\b|\bKCL\b|\bIAST\b|\bITAM\b|instituto tecnol|fundação getulio|scuola", re.I)
ACAD_TITLE = re.compile(r"professor|lecturer|postdoc|post-doc|post doctoral|postdoctoral|phd|studentship|doctoral|faculty|tenure|\bdean\b", re.I)
REQ_CODE = re.compile(r"^(REQ_?\d+|R\d{5,}|JR\d+)\s*[-:]?\s*", re.I)

# ---- Cleaning for the Grants and Calls sheets -------------------------------
# Those sheets are filled from email, so they pick up personal mail, listserv
# names in place of funders, webinars, and last year's calls. Everything below
# is deliberately conservative: when in doubt an item is left out of the public
# site (it stays in the spreadsheet).

# Things that are someone's own correspondence, not a public call.
PERSONAL = re.compile(r"\bdecision\b|^deadline for\b|^fellowship at\b|your application|shortlist|interview", re.I)
# Events and notices that are not calls anyone can apply to.
NOISE = re.compile(
    r"webinar|info ?day|brokerage|registration open|to host the|jobs bulletin|"
    r"graduate studies information|virtual event|job opening|cluster and theme leader", re.I)
# Funder column values that are really the mailing list the item came through.
NOT_AN_ORG = {"email", "women in conflict studies", "h-net environment", "polmeth listserv", "listserv"}
PREFIX = re.compile(
    r"^(accepting applications|announcement|call for applications|deadline approaching|funding call|"
    r"reminder|new|open call|(one|two|three) (days?|weeks?|months?) left to app?l?y)\s*[:\u2013\u2014-]\s*", re.I)


def tidy_title(t):
    t = re.sub(r"\s+", " ", t).strip()
    t = PREFIX.sub("", t)
    return t[:1].upper() + t[1:]


def dedupe_key(kind, t):
    t = re.sub(r"\b(19|20)\d{2}(\s*[-/]\s*(19|20)?\d{2})?\b", " ", t.lower())
    t = re.sub(r"next deadline.*$|\b\d{2}\s*-\s*\d{2}\b|^ushmm\s+", " ", t)
    return kind + "|" + " ".join(re.findall(r"[a-z0-9]+", t))


def stale_by_title(title, has_deadline):
    """An undated item whose title names only this year or earlier is last
    cycle's call once we are in the second half of that year."""
    if has_deadline:
        return False
    years = [int(y) for y in re.findall(r"\b(20\d{2})\b", title)]
    if not years:
        return False
    cutoff = TODAY.year if TODAY.month >= 7 else TODAY.year - 1
    return max(years) <= cutoff


def email_month(notes):
    m = re.search(r"From email (\d{4}-\d{2}-\d{2})", notes or "")
    return datetime.fromisoformat(m.group(1)).date() if m else None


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
rows, dropped = [], {"expired": 0, "off-topic": 0, "private": 0, "not a call": 0, "stale": 0, "duplicate": 0, "no link or deadline": 0}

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
    org = clean(r.get("Institution"))
    nonacad = not ACAD_TITLE.search(title) and (NONACAD_TITLE.search(title) or not ACAD_ORG.search(org))
    if OFFTOPIC_JOBS.search(title) or (STAFF.search(title) and not ACADEMIC.search(title)
                                       and not (nonacad and NONACAD_OK.search(title))):
        dropped["off-topic"] += 1; continue
    title = REQ_CODE.sub("", title)
    jt = clean(r.get("Job Type"))
    rows.append({
        "kind": "PhD funding" if jt.startswith("PhD") else ("Non-academic" if nonacad else "Job"),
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
        org = clean(r.get("Funder/Organization"))
        link = safe_link(r.get("Link/Application"))
        if private(title) or PERSONAL.search(title) or (org.lower() == "email" and not link):
            dropped["private"] += 1; continue
        if NOISE.search(title):
            dropped["not a call"] += 1; continue
        if OFFTOPIC.search(title) or OFFTOPIC_CALLS.search(title + " " + org):
            dropped["off-topic"] += 1; continue
        iso, text = deadline_fields(r.get("Deadline"))
        sent = email_month(clean(r.get("Notes")))
        if stale_by_title(title, bool(iso)) or (not iso and not text and sent and (TODAY - sent).days > 180):
            dropped["stale"] += 1; continue
        if not link and not text:
            dropped["no link or deadline"] += 1; continue
        title = tidy_title(title)
        if org.lower() in NOT_AN_ORG:
            org = ""
        rows.append({
            "kind": kind,
            "type": clean(r.get("Field/Focus")) if kind == "Call for papers" else "",
            "title": title,
            "org": org,
            "unit": "",
            "region": clean(r.get("Country/Region")),
            "field": clean(r.get("Field/Focus")) if kind == "Grant" else "",
            "amount": clean(r.get("Amount")) if kind == "Grant" else "",
            "eligibility": clean(r.get("Eligibility")),
            "deadline": iso, "deadlineText": text,
            "posted": sent.isoformat() if sent else "",
            "link": link,
        })

# Keep one row per call: the version with a link, then a deadline, then the most detail.
best = {}
for x in rows:
    k = dedupe_key(x["kind"], x["title"]) if x["kind"] in ("Grant", "Call for papers") else id(x)
    score = (bool(x["link"]), bool(x["deadline"]), bool(x["deadlineText"]), len(x["org"]))
    if k in best:
        dropped["duplicate"] += 1
        if score <= best[k][0]:
            continue
    best[k] = (score, x)
rows = [x for _, x in best.values()]

# When each item first appeared on the site, shown as "Added" where there is
# no posted date. The record is kept in the repo so it survives each export.
SEEN = OUT.parent.parent.parent / "scripts/first_seen.json"
seen = json.loads(SEEN.read_text()) if SEEN.exists() else {}
for x in rows:
    k = x["link"] or f'{x["kind"]}|{x["title"].lower()}'
    x["added"] = seen.setdefault(k, TODAY.isoformat())
SEEN.write_text(json.dumps(dict(sorted(seen.items())), indent=0) + "\n")

# Dated deadlines first, soonest at the top; rolling and undated calls after.
rows.sort(key=lambda x: (x["deadline"] == "", x["deadline"], x["title"].lower()))
OUT.write_text(json.dumps({"updated": TODAY.isoformat(), "items": rows}, ensure_ascii=False, indent=1) + "\n")
counts = {k: sum(1 for x in rows if x["kind"] == k) for k in ("Job", "Non-academic", "PhD funding", "Grant", "Call for papers")}
print(f"Wrote {len(rows)} opportunities to {OUT.relative_to(OUT.parents[2])}: {counts}. Left out: {dropped}.")
