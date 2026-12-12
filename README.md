# Internship Bot

Finds internship postings on Greenhouse and Lever company boards, scores them,
tailors your resume with Gemini, fills the application form with Playwright,
and publishes a dashboard at docs/index.html (GitHub Pages).

## Setup (once)
1. Create a private GitHub repo and push this folder.
2. Settings > Secrets and variables > Actions > Secrets, add:
   GEMINI_API_KEY, APPLICANT_NAME, APPLICANT_EMAIL, APPLICANT_PHONE
3. Settings > Secrets and variables > Actions > Variables, add APPLY_LIVE = 0
   (dry run: forms are filled and screenshotted, not submitted). Set to 1 to submit.
4. Settings > Pages: deploy from branch main, folder /docs.
5. Actions tab > internship-bot > Run workflow to test.

## Edit
- config.json: target companies, minimum score, daily cap, keywords.
- resume_master.txt: the only resume the bot uses. Never add experience you don't have.

## Limits
- LinkedIn, Indeed and Unstop block automated applications and need logins, so they are not included.
- Forms with CAPTCHAs, logins, or extra required questions are marked needs_review.
- Selectors were written from the public Greenhouse and Lever form layouts; run a dry run first and check docs/shots/.
