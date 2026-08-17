# User Profile Fields

Store each person's data outside the skill folder. Resolve the default location with:

```powershell
python scripts/profile_manager.py path
```

## Required before automation

- `candidate.name`: candidate name.
- `candidate.resume_files`: one or more local resume paths.
- `candidate.summary`: factual career summary extracted from the resumes and confirmed by the user.
- `candidate.skills`: concrete skills, tools, industries, and capabilities.
- `targets.roles`: desired job titles.
- `targets.cities`: desired cities or `不限`.
- `matching.strong_terms`: high-value job-description terms for this candidate.
- `confirmed`: set to `true` only after showing the completed profile to the user and receiving confirmation.

## Optional preferences

- `candidate.strengths`: achievements, domain experience, and differentiators.
- `targets.salary_min_k` and `salary_max_k`: monthly salary range in thousands of RMB.
- `targets.experience` and `education`: acceptable job requirements.
- `targets.excluded_terms`: roles, industries, companies, or conditions to reject.
- `matching.support_terms`: useful but non-essential match signals.
- `matching.risk_terms`: negative or misleading match signals.
- `matching.total_threshold`: total passing score, default `75`.
- `matching.relevance_threshold`: target relevance passing score, default `25`.
- `automation.max_contacts_per_run`: successful communication cap, default `10`.
- `automation.daily_contact_limit`: daily successful greeting cap. Default `150`; it may be lowered but must never exceed `150`.

Do not collect phone numbers, identity numbers, account credentials, or other data that the workflow does not need. Never invent resume facts or infer preferences without telling the user.
