"""Runs one discovery + tailor + apply cycle and rebuilds the dashboard."""
import datetime
import json
import os
import pathlib
import re

from apply import apply
from sources import fetch_internships
from tailor import tailor

ROOT = pathlib.Path(__file__).parent
CFG = json.loads((ROOT / "config.json").read_text())
DB = ROOT / "data" / "jobs.json"
OUT = ROOT / "out"
OUT.mkdir(exist_ok=True)
LIVE = os.environ.get("APPLY_LIVE", "0") == "1"


def load_db():
    return json.loads(DB.read_text()) if DB.exists() else {}


def save_db(db):
    DB.parent.mkdir(exist_ok=True)
    DB.write_text(json.dumps(db, indent=2))


def score(job):
    text = f"{job['title']} {job['description']}".lower()
    hits = sum(1 for k in CFG["keywords"] if re.search(rf"\b{re.escape(k)}\b", text))
    s = min(hits * 6, 70)
    if re.search(r"intern", job["title"], re.I):
        s += 15
    if re.search(r"software|backend|python|ai|ml|web", job["title"], re.I):
        s += 15
    return min(s, 100)


def main():
    resume = (ROOT / "resume_master.txt").read_text()
    db = load_db()
    today = datetime.date.today().isoformat()
    applied_today = sum(1 for j in db.values()
                        if j.get("status") == "applied" and j.get("applied_on") == today)

    for job in fetch_internships(CFG):
        if job["url"] in db:
            continue
        s = score(job)
        record = {"company": job["company"], "title": job["title"], "url": job["url"],
                  "location": job["location"], "source": job["source"], "score": s,
                  "found_on": today, "status": "skipped_low_score"}
        if s >= CFG["min_score"]:
            tailored = tailor(resume, job, CFG["gemini_model"])
            path = OUT / f"{job['company']}_{abs(hash(job['url'])) % 10**8}.txt"
            path.write_text(tailored)
            if LIVE and applied_today >= CFG["daily_apply_cap"]:
                record["status"] = "ready_to_apply"
            else:
                record["status"] = apply(job, str(path), live=LIVE)
                if record["status"] == "applied":
                    applied_today += 1
                    record["applied_on"] = today
        db[job["url"]] = record
        print(f"{record['status']:>18}  {s:>3}  {job['company']} - {job['title']}")

    save_db(db)
    build_dashboard(db)


def build_dashboard(db):
    rows = sorted(db.values(), key=lambda r: (-r["score"], r["found_on"]))
    trs = "\n".join(
        f"<tr><td>{r['found_on']}</td><td>{r['company']}</td><td>{r['title']}</td>"
        f"<td>{r['score']}</td><td>{r['status']}</td>"
        f"<td><a href='{r['url']}' target='_blank'>open</a></td></tr>"
        for r in rows)
    counts = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    summary = " | ".join(f"{k}: {v}" for k, v in counts.items()) or "No jobs yet"
    page = f"""<!doctype html><html><head><meta charset="utf-8">
<title>Internship Tracker</title>
<style>body{{font-family:system-ui,sans-serif;margin:2rem;color:#111}}
table{{border-collapse:collapse;width:100%}}th,td{{border-bottom:1px solid #ddd;padding:8px;text-align:left;font-size:14px}}
th{{background:#f5f5f5}}</style></head><body>
<h1>Internship Tracker</h1><p>{summary}</p>
<table><tr><th>Found</th><th>Company</th><th>Role</th><th>Score</th><th>Status</th><th>Link</th></tr>
{trs}</table></body></html>"""
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "index.html").write_text(page)


if __name__ == "__main__":
    main()
