"""Gather everything made on one day into documents/exports/<date>/ (git-ignored).

Usage: python tools/export_day.py [YYYY-MM-DD]   (default: today)
Per company folder: First_Last_<Company>_CV.pdf, ..._Cover_Letter.pdf, Outreach_Drafts.md.
In the date folder: APPLY_LIST.md (links, contacts), the Outlook compose links, contacts.csv.
Working files keep their names; this only copies.
"""
import csv, datetime, json, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
day = sys.argv[1] if len(sys.argv) > 1 else datetime.date.today().isoformat()
out = os.path.join("documents", "exports", day)
rows = [r for r in csv.DictReader(open("job_search_tracker.csv", encoding="utf-8")) if r["date"] == day and r["cv_file"]]
contacts = [r for r in csv.DictReader(open("job_search_outreach.csv", encoding="utf-8")) if r["date_added"] == day] if os.path.exists("job_search_outreach.csv") else []
os.makedirs(out, exist_ok=True)
bank = os.path.join("documents", "applications", "_engine", "bank.json")
contact = json.load(open(bank, encoding="utf-8"))["contact"] if os.path.exists(bank) else {"first": "My", "last": "Application"}
who = re.sub(r"[^A-Za-z0-9]+", "_", f"{contact['first']} {contact['last']}").strip("_")

order = []
old = os.path.join(out, "APPLY_LIST.md")
if os.path.exists(old):
    order = [m.group(1).strip() for m in re.finditer(r"^\| \d+ \| ([^|]+) \|", open(old, encoding="utf-8").read(), re.M)]
rows.sort(key=lambda r: order.index(r["company"]) if r["company"] in order else len(order))

lines = [f"# Apply list and links, {day}", "Oldest postings first. Files are in each company folder here. Send emails from `Outlook_Compose_Links_{day}.html` after you apply.\n",
         "| # | Company | Role | Status | Posting link | Notes |", "|---|---|---|---|---|---|"]
for i, r in enumerate(rows, 1):
    key = re.sub(r"^cv/main_|\.tex$", "", r["cv_file"])
    co = re.sub(r"[^A-Za-z0-9]+", "_", r["company"]).strip("_")
    d = os.path.join(out, co); os.makedirs(d, exist_ok=True)
    for src, name in ((r["cv_file"].replace(".tex", ".pdf"), f"{who}_{co}_CV.pdf"),
                      (r["cover_letter_file"].replace(".tex", ".pdf"), f"{who}_{co}_Cover_Letter.pdf"),
                      (os.path.join("documents", "applications", key, "outreach.md"), "Outreach_Drafts.md")):
        if os.path.exists(src):
            try:
                shutil.copy2(src, os.path.join(d, name))
            except PermissionError:
                print(f"WARNING: could not overwrite {os.path.join(d, name)} (file is open elsewhere). Close it and rerun.")
    lines.append(f"| {i} | {r['company']} | {r['role']} | {r['status']} | {r['source']} | {r['notes'].replace('|', '/')[:140]} |")
lines += ["\n## Contacts (Apollo; emails verified unless noted)\n", "| Company | Name | Title | Email | LinkedIn |", "|---|---|---|---|---|"]
for c in contacts:
    lines.append(f"| {c['company']} | {c['name']} | {c['title']} | {c['email'] or 'none found'} | {c['linkedin_url'] or 'search needed'} |")
extra = os.path.join(out, "EXTRA_LINKS.md")
if os.path.exists(extra):
    lines += ["", open(extra, encoding="utf-8").read()]
open(old, "w", encoding="utf-8").write("\n".join(lines) + "\n")
if contacts:
    with open(os.path.join(out, "contacts.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(contacts[0].keys())); w.writeheader(); w.writerows(contacts)
for src, name in ((f"outlook_links_{day}.html", f"Outlook_Compose_Links_{day}.html"), (f"outlook_links_{day}.md", f"Outlook_Compose_Links_{day}.md"), ("outlook_links.html", "Outlook_Compose_Links.html") if day <= "2026-11-12" else (None, None), ("outlook_links.md", "Outlook_Compose_Links.md") if day <= "2026-11-12" else (None, None)):
    if not src:
        continue
    p = os.path.join("documents", "applications", "_outreach", src)
    if os.path.exists(p):
        shutil.copy2(p, os.path.join(out, name))
print(f"{day}: {len(rows)} packages, {len(contacts)} contacts -> {out}")
