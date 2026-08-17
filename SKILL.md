---
name: boss-zhipin-auto-apply
description: Use Kimi WebBridge to initialize a user's personal job-search profile, inspect and score BOSS Zhipin jobs against that confirmed profile, and click "立即沟通" for suitable roles. Use when the user asks to set up or update their BOSS job preferences, match a resume to BOSS jobs, automate job search, apply for jobs, or run a BOSS "立即沟通" workflow for any profession.
---

# BOSS Zhipin Auto Apply

## Safety boundary

Operate only the user's visible, logged-in BOSS Zhipin session. Never bypass captcha, slider checks, login verification, private APIs, anti-bot controls, or account-risk prompts. Stop and report any verification or risk prompt.

Treat `立即沟通` as an external action. Click it only when the user has requested automatic communication in the current conversation, onboarding is complete, the job passes the confirmed thresholds, and all page safety checks pass. This skill does not claim to send a resume attachment unless the visible BOSS flow confirms that separately.

## First-run onboarding

Before opening BOSS or starting WebBridge, run:

```powershell
python scripts/profile_manager.py status
```

If the result is incomplete or the profile is missing, do not inspect jobs and do not click anything. Read `references/profile-fields.md`, then collect the missing information conversationally in small batches:

1. Ask for the candidate's name and one or more local resume files.
2. Read the resumes with the appropriate document tools. Ask for target roles and cities, then optional salary, experience, and education preferences.
3. Draft a factual career summary, skills, strengths, strong match terms, support terms, risk terms, and excluded terms. Never invent facts.
4. Show a concise profile summary, thresholds, per-run communication cap, and the daily hard cap of 150 greetings. The user may lower but never raise the daily cap. Ask the user to confirm or correct the profile.
5. Set `confirmed` to `true` only after explicit confirmation. Save the JSON through `scripts/profile_manager.py save --input <json-file>` and rerun `status`.

Use `python scripts/profile_manager.py template` to obtain the JSON structure and `python scripts/profile_manager.py path` to locate the per-user file. Store personal information only at that resolved user path, never inside the skill folder. Respect `BOSS_ZHIPIN_PROFILE` when the user chooses a custom location.

If an existing profile is incomplete, ask only for the fields listed in `missing`. If the user asks to update their profile or preferences, show the current profile with `python scripts/profile_manager.py show`, edit it, reconfirm it, and save it again.

## Required setup

1. Ensure Kimi WebBridge is installed and running.
2. Resolve its executable under the current user's home directory instead of assuming a username.
3. Verify the daemon reports `running:true` and `extension_connected:true`.
4. Use one WebBridge session name for the whole run, such as `boss-auto-apply`.

Prefer `scripts/webbridge_command.py` for commands so Chinese text is encoded safely on Windows:

```powershell
python scripts/webbridge_command.py list_tabs
```

## Job workflow

1. Require a successful `profile_manager.py status` result. Run `python scripts/contact_log.py status` and stop if `remaining` is zero. Read the confirmed target roles, cities, thresholds, exclusions, and communication caps from the profile.
2. Locate the BOSS Zhipin tab with `list_tabs` or open `https://www.zhipin.com/` if no tab exists.
3. Search or switch to a confirmed target role and retain the user's confirmed filters.
4. Use `snapshot` to read visible job cards, detail text, and the current `立即沟通` button reference.
5. Process one job at a time:
   - Read title, company, salary, city, experience, education, tags, description, and requirements.
   - Run `python scripts/score_job.py --text <job-text>`. The script refuses to score when onboarding is incomplete.
   - Reject any job containing an excluded term. Click only when `passed` is true and the visible job satisfies preferences that the keyword scorer cannot verify reliably.
   - Check the daily status again immediately before clicking. Prefer `python scripts/boss_fast.py click-contact`; it sends the greeting and handles the success dialog.
   - When the `已向BOSS发送消息` dialog appears, click `留在此页`. **Never click `继续沟通`**: that opens the chat view and breaks the sequential job-list workflow. If `留在此页` is unavailable, leave the dialog untouched and stop for inspection.
   - After visible confirmation of a successful greeting and confirmation that the dialog stayed on the job page, run `python scripts/contact_log.py record --job-key <stable-job-url-or-title-company>`. Do not record failed or ambiguous clicks.
   - Wait for visible page feedback before moving to the next job.
6. Stop at the earliest of: `automation.max_contacts_per_run`, the configured daily limit, 150 greetings in the local day, or any lower remaining quota shown by BOSS. The 150 limit includes all successful greetings known to this workflow across multiple runs.
7. Return a compact table with job, company, score, decision, reasons, evidence, and click feedback.

## Page safety rules

- Do not use BOSS private APIs or reverse-engineered endpoints.
- Do not scrape concurrently or run batch click loops.
- Do not communicate with the same job twice.
- Never send more than 150 successful greetings per local calendar day. Treat the local ledger as a minimum count; if BOSS shows that manual or other greetings consumed quota, honor BOSS's lower remaining value.
- Do not click a missing, disabled, hidden, already-used, or obscured button.
- In the post-send dialog, the only permitted navigation action is `留在此页`. Treat `继续沟通` as forbidden even though it is enabled and visible.
- Stop on captcha, slider verification, login expiration, account-risk warning, unusual traffic warning, or forced phone/app verification.
- If a synthetic click is ignored, use CDP only for one visible button click with a human-like press/release delay around 400 ms. Never use CDP to bypass verification.

## Resources

- `references/profile-fields.md`: onboarding fields and privacy boundary.
- `references/scoring-rules.md`: score interpretation, stop conditions, and report format.
- `scripts/profile_manager.py`: per-user profile creation, storage, and validation.
- `scripts/contact_log.py`: persistent daily greeting count and 150-limit enforcement.
- `scripts/webbridge_command.py`: WebBridge command helper for Windows.
- `scripts/boss_fast.py`: compact page operations; `click-contact` automatically selects `留在此页` after a confirmed send.
- `scripts/score_job.py`: deterministic scoring against the confirmed user profile.
