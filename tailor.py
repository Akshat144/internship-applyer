"""Tailors the master resume to a job using the Gemini API (free tier key)."""
import os

import requests

PROMPT = """Rewrite the resume below to target the job description.
Rules:
- Reorder and reword the EXISTING experience, projects and skills only.
- Never invent employers, projects, skills, metrics, or credentials.
- Put the most relevant skills and projects first.
- Keep it to one page. Output plain text only, no commentary.

JOB TITLE: {title} at {company}
JOB DESCRIPTION:
{description}

MASTER RESUME:
{resume}
"""


def tailor(resume, job, model):
    key = os.environ["GEMINI_API_KEY"]
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = {"contents": [{"parts": [{"text": PROMPT.format(
        title=job["title"], company=job["company"],
        description=job["description"][:6000], resume=resume)}]}]}
    r = requests.post(url, params={"key": key}, json=body, timeout=120)
    r.raise_for_status()
    return r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
