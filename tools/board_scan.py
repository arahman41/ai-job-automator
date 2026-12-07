"""Scan public employer job boards (Ashby, Greenhouse, Lever, Workable) for fresh roles.

Usage: python tools/board_scan.py
Boards are discovered from the public SimplifyJobs listings. Companies already in
job_search_tracker.csv are skipped. Results go to job_scraper/board_scan.txt (screened)
and job_scraper/board_scan.json (every match with its description).
The dates come from the employer's own board, so they double as the freshness check.

Edit the SETTINGS block to match your own search.
"""
import concurrent.futures as cf
import csv
import datetime
import html
import json
import re
import urllib.request
from pathlib import Path

# --- SETTINGS: edit these -------------------------------------------------
TITLE = r"software|developer|\bqa\b|quality|sdet|test|\bai\b|machine learning|\bml\b|data (analyst|engineer|scientist)|analytics|forward deployed|solutions engineer|support engineer|product analyst|business analyst|full.?stack|back.?end|front.?end|automation|devops|platform engineer|new grad"
SKIP_TITLE = r"senior|staff|principal|\blead\b|manager|director|head of|\bsr\b|\bsr\.|\bii+\b|counsel|account exec|recruit|marketing|mechanical|hardware|electrical|firmware|phd|manufactur|nurse|technician|chief|\bvp\b|architect"
LOCATION = r"remote|united states|\bus\b|\busa\b|, [A-Z]{2}\b|new york|san francisco|boston|seattle|austin|chicago|los angeles|denver|atlanta"
SKIP_LOCATION = r"london|india|canada|toronto|germany|france|ireland|israel|singapore|japan|australia|poland|spain|mexico|brazil|united kingdom|emea|apac|latam"
SKILLS = [r"python", r"\bjava\b", r"\bsql\b", r"typescript|javascript|react", r"\baws\b|azure|kubernetes|docker", r"test automation|selenium|playwright|pytest", r"machine learning|\bllm"]
MAX_AGE_DAYS = 7
MAX_YEARS = 2  # drop postings whose lowest stated experience is above this
# --------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]
SEED_REPOS = ("New-Grad-Positions/dev", "Summer2026-Internships/dev", "Summer2027-Internships/dev")
BOARD_URL = (
    ("ashby", r"ashbyhq\.com/([^/?]+)"),
    ("greenhouse", r"(?:job-boards|boards)\.greenhouse\.io/([^/?]+)"),
    ("lever", r"jobs\.lever\.co/([^/?]+)"),
    ("workable", r"apply\.workable\.com/([^/?]+)"),
)
NO_SPONSOR = re.compile(r"(not|unable to|cannot|can't|won't|will not|do not|does not|no)\b.{0,60}sponsor|without (the need for )?(current or future )?(visa )?sponsorship|sponsorship.{0,40}not (available|offered|provided)|u\.?s\.? citizen|citizenship (is )?required|security clearance|\bitar\b|export control|u\.?s\.? person|permanent resident|ts/sci", re.I)
YEARS = re.compile(r"(\d{1,2})\s*(?:\+|-\s*\d+\+?|to \d+|or more)?\s*years?\b[^.]{0,60}?experience|experience[^.]{0,20}?(\d{1,2})\s*\+\s*years", re.I)


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def text(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(s or "")))


def title_ok(title):
    return bool(re.search(TITLE, title, re.I)) and not re.search(SKIP_TITLE, title, re.I)


def location_ok(location):
    return bool(re.search(LOCATION, location, re.I)) and not re.search(SKIP_LOCATION, location, re.I)


def passes(role, done, needs_sponsorship):
    body = role["body"]
    if role["age"] > MAX_AGE_DAYS or norm(role["slug"]) in done or not body:
        return False
    if needs_sponsorship and NO_SPONSOR.search(body):
        return False
    years = [int(a or b) for a, b in YEARS.findall(body) if int(a or b) <= 15]
    return not years or min(years) <= MAX_YEARS


def get(url, timeout=15):
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        return json.load(urllib.request.urlopen(request, timeout=timeout))
    except Exception:  # a dead or renamed board must not stop the scan
        return None


def postings(ats, slug):
    """Yield (title, date, location, url, description) for one board."""
    if ats == "ashby":
        for j in (get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}") or {}).get("jobs", []):
            yield j["title"], j.get("publishedAt"), j.get("location"), j.get("jobUrl"), j.get("descriptionHtml")
    elif ats == "greenhouse":
        for j in (get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true") or {}).get("jobs", []):
            yield j["title"], j.get("first_published"), j.get("location", {}).get("name"), j["absolute_url"], j.get("content")
    elif ats == "lever":
        for j in get(f"https://api.lever.co/v0/postings/{slug}?mode=json") or []:
            body = " . ".join([j.get("descriptionPlain", "")] + [i.get("content", "") for i in j.get("lists", [])] + [j.get("additionalPlain", "")])
            location = (j.get("categories", {}).get("location") or "") + (" US" if j.get("country") == "US" else "")
            yield j["text"], str(datetime.date.fromtimestamp(j["createdAt"] / 1000)), location, j["hostedUrl"], body
    else:
        for j in (get(f"https://apply.workable.com/api/v1/widget/accounts/{slug}?details=true") or {}).get("jobs", []):
            location = f"{j.get('city', '')}, {j.get('state', '')} {j.get('country', '')}" + (" remote" if j.get("telecommuting") else "")
            yield j["title"], j.get("published_on"), location, j.get("url"), j.get("description")


def scan_board(board):
    ats, slug = board
    found = []
    try:
        for title, date, location, url, body in postings(ats, slug):
            if not date or not title_ok(title) or not location_ok(location or ""):
                continue
            age = (datetime.date.today() - datetime.date.fromisoformat(date[:10])).days
            found.append(dict(slug=slug, title=title.strip(), date=date[:10], age=age, location=location, url=url, body=text(body)))
    except (KeyError, ValueError, TypeError):  # unexpected payload from one board
        pass
    return found


def seed_boards():
    boards = set()
    for repo in SEED_REPOS:
        for job in get(f"https://raw.githubusercontent.com/SimplifyJobs/{repo}/.github/scripts/listings.json", 90) or []:
            for ats, pattern in BOARD_URL:
                m = re.search(pattern, job.get("url", ""))
                if m and m.group(1) not in ("embed", "j"):
                    boards.add((ats, m.group(1)))
    return boards


def main():
    tracker = ROOT / "job_search_tracker.csv"
    done = set()
    if tracker.exists():
        with tracker.open(encoding="utf-8-sig") as f:
            done = {norm(r["company"].split("(")[0]) for r in csv.DictReader(f)}
    answers = ROOT / "documents" / "applications" / "_engine" / "answers.json"
    needs_sponsorship = answers.exists() and json.loads(answers.read_text(encoding="utf-8")).get("requires_sponsorship") == "Yes"

    boards = seed_boards()
    with cf.ThreadPoolExecutor(32) as pool:
        roles = [r for found in pool.map(scan_board, boards) for r in found]
    keep = [r for r in roles if passes(r, done, needs_sponsorship)]
    for r in keep:
        r["score"] = sum(bool(re.search(p, r["title"] + " " + r["body"], re.I)) for p in SKILLS)
    keep.sort(key=lambda r: (-r["score"], r["age"]))

    out = ROOT / "job_scraper"
    out.mkdir(exist_ok=True)
    (out / "board_scan.json").write_text(json.dumps(roles), encoding="utf-8")
    lines = [f"{r['date']} | {r['slug']} | {r['title']} | {r['location'][:30]} | {r['url']}" for r in keep]
    (out / "board_scan.txt").write_text("\n".join(lines), encoding="utf-8")
    summary = f"{len(boards)} boards | {len(roles)} matching titles | {len(keep)} fresh and pass the screen"
    print(summary + "\n" + "\n".join(lines[:60]).encode("ascii", "replace").decode())


if __name__ == "__main__":
    main()
