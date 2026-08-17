# Scoring Rules

Score each job against the confirmed per-user profile. Do not score against bundled candidate data.

## Components

- Target relevance, 40 points: confirmed target-role hits and strong-match-term hits.
- Candidate match, 35 points: confirmed skill and strength hits.
- Supporting match, 15 points: useful secondary-term hits.
- Conditions and risk, 10 points: confirmed city evidence, description quality, and risk deductions.

The deterministic scorer uses keyword evidence. Treat salary, years of experience, education, company quality, and nuanced responsibility fit as visible-page checks because keywords alone cannot verify them reliably.

## Passing rules

Click `立即沟通` only when all are true:

- `profile_manager.py status` reports `complete: true`.
- `contact_log.py status` reports at least one remaining greeting for the current local date.
- The current user explicitly requested automatic communication.
- The score meets the user's `total_threshold` and `relevance_threshold`.
- No confirmed excluded term appears.
- Visible salary, location, experience, education, and responsibilities satisfy the user's preferences.
- The job has not already been communicated with.
- The page has no captcha, slider, login expiration, account-risk, or unusual-traffic prompt.
- The visible `立即沟通` button clearly belongs to the current job.

## Stop conditions

Stop immediately for:

- 验证码、滑块验证、安全验证、账号异常、风控、登录失效或 App 验证。
- Repeated click failures on the same button.
- Phone, app, or manual verification.
- A page that blocks reading the job description.
- A missing, incomplete, invalid, or unconfirmed user profile.
- The daily greeting count reaches 150, a lower user-configured limit, or a lower limit shown by BOSS.

## Report format

Return job title, company, total score, target relevance, decision, short reasons, matching evidence, and visible click feedback. For skipped jobs, identify the main missing or conflicting factor.
