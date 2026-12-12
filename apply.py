"""Fills public Greenhouse/Lever application forms with Playwright.

Dry run by default: fills the form, takes a screenshot, does NOT submit.
Set APPLY_LIVE=1 to submit. Forms with extra required questions are
marked needs_review instead of being submitted.
"""
import os
import pathlib

from playwright.sync_api import sync_playwright

SHOTS = pathlib.Path("docs/shots")
SHOTS.mkdir(parents=True, exist_ok=True)


def _fill(page, source, applicant, resume_path):
    if source == "greenhouse":
        page.fill("#first_name", applicant["first"])
        page.fill("#last_name", applicant["last"])
        page.fill("#email", applicant["email"])
        page.fill("#phone", applicant["phone"])
        submit = "button[type=submit], input[type=submit]"
    else:  # lever
        page.fill("input[name=name]", applicant["name"])
        page.fill("input[name=email]", applicant["email"])
        page.fill("input[name=phone]", applicant["phone"])
        submit = "button[type=submit]"
    page.set_input_files("input[type=file]", resume_path)
    return submit


def apply(job, resume_path, live=False):
    name = os.environ["APPLICANT_NAME"].split(" ", 1)
    applicant = {
        "first": name[0], "last": name[1] if len(name) > 1 else "",
        "name": os.environ["APPLICANT_NAME"],
        "email": os.environ["APPLICANT_EMAIL"],
        "phone": os.environ["APPLICANT_PHONE"],
    }
    slug = f"{job['company']}_{abs(hash(job['url'])) % 10**8}"
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            form_url = job["url"].rstrip("/")
            if job["source"] == "greenhouse" and not form_url.endswith("/apply"):
                form_url += "/apply"
            if job["source"] == "lever" and not form_url.endswith("/apply"):
                form_url += "/apply"
            page.goto(form_url, timeout=60000)
            submit_sel = _fill(page, job["source"], applicant, resume_path)
            page.screenshot(path=str(SHOTS / f"{slug}.png"), full_page=True)

            # Forms with extra required questions can't be completed automatically.
            if page.locator("[aria-required=true]:not([type=file])").count() > 3:
                browser.close()
                return "needs_review"
            if not live:
                browser.close()
                return "ready_to_apply"

            page.click(submit_sel)
            page.wait_for_timeout(5000)
            body = page.inner_text("body").lower()
            browser.close()
            if "thank you" in body or "application submitted" in body or "thanks for applying" in body:
                return "applied"
            return "needs_review"
    except Exception as e:
        print(f"apply error for {job['url']}: {e}")
        return "needs_review"
