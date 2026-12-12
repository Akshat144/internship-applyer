"""Pulls public job postings from Greenhouse and Lever boards. No login required."""
import html
import re

import requests

TIMEOUT = 30


def _strip(text):
    return html.unescape(re.sub(r"<[^>]+>", " ", text or "")).strip()


def greenhouse(company):
    url = f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs"
    try:
        r = requests.get(url, params={"content": "true"}, timeout=TIMEOUT)
        r.raise_for_status()
    except requests.RequestException:
        return []
    return [{
        "source": "greenhouse",
        "company": company,
        "title": j["title"],
        "url": j["absolute_url"],
        "location": (j.get("location") or {}).get("name", ""),
        "description": _strip(j.get("content", "")),
    } for j in r.json().get("jobs", [])]


def lever(company):
    url = f"https://api.lever.co/v0/postings/{company}"
    try:
        r = requests.get(url, params={"mode": "json"}, timeout=TIMEOUT)
        r.raise_for_status()
    except requests.RequestException:
        return []
    return [{
        "source": "lever",
        "company": company,
        "title": j["text"],
        "url": j["hostedUrl"],
        "location": (j.get("categories") or {}).get("location", ""),
        "description": j.get("descriptionPlain", ""),
    } for j in r.json()]


def fetch_internships(cfg):
    pattern = re.compile(cfg["title_must_match"], re.I)
    jobs = []
    for c in cfg["greenhouse_companies"]:
        jobs += greenhouse(c)
    for c in cfg["lever_companies"]:
        jobs += lever(c)
    return [j for j in jobs if pattern.search(j["title"])]
