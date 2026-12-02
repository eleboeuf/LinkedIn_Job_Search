# LinkedIn Job Search Automation

## Why this project exists

Job hunting on LinkedIn is time-consuming. This project automates it: every morning, Claude reads your LinkedIn job alert emails, scores each role against your CV and target criteria, and produces a ranked HTML dashboard so you spend your time applying — not searching.

**Report overview** — header stats, collapsible Open Interviews / Failed Interviews / Follow-up sections:

![Report overview — header stats, Open Interviews, Failed Interviews, Follow-up](_sample_data/screenshot-overview.png)

**High Priority & Other Roles** — top-scoring roles as cards, the rest in a ranked table:

![High Priority cards and Other Roles table](_sample_data/screenshot-high-priority.png)

**Already Applied & Excluded** — tracked outcomes, with NOGO/Closed/Low score decluttering checkboxes:

![Already Applied and Excluded sections with filter checkboxes](_sample_data/screenshot-excluded.png)

---

## How it works

The Claude desktop app runs the workflow daily, usually as a scheduled task. It reads your Gmail, visits each LinkedIn job page, scores roles, saves a dated HTML report to this folder, and publishes that same report as a private, persistent Claude Artifact — the link is given to you in chat every single run, so you don't need to download a fresh file each day (see `report_artifact_url.txt` in the File reference table below).

Ideally most people would love to search LinkedIn directly, however due to a lack of Open Interface, this is proving difficult. The workaround is to use LinkedIn job alerts. Having created several of these alerts set to daily frequency, I found that many roles appeared repeatedly across multiple alerts, some I had already applied to, and others were no longer accepting applications — resulting in a lot of time wasted checking the same jobs over and over again. This is now a thing of the past.

In order to overcome these challenges the automation looks at the LinkedIn Job alerts received in a set period (by default 7 days), creates a unique list of jobs (eliminating duplicates), scores the job against the CV profile, identifies those jobs already applied or rejected and displays relevant jobs in a prioritised list ready to apply.

Duplicates are identified by **company + job title + location**, not just company + title: the same role reposted under a new LinkedIn job ID (with the same location) is recognised as a repost and only scored once, while the same job title posted by the same company for two different locations (e.g. London and Manchester) is correctly treated as two separate roles and scored independently.

The report is organised into sections: 🔝 Top Priority, 🎯 Open Interviews, 💔 Failed Interviews, 📌 Follow-up, ⭐ High Priority, 📋 Other Roles, 📂 Already Applied, and 🚫 Excluded (see "Top Priority" just below for what that first section shows). A role you've already applied to or heard back from moves out of High Priority/Other Roles into its own 📂 Already Applied section (sorted by score by default — see "Sorting" below), so it doesn't clutter the roles you still need to act on, without losing visibility of it entirely. `follow-up` status is a single-section override: a role you're actively following up on appears **only** in 📌 Follow-up, regardless of score and regardless of whether it's also been applied to or rejected — it never also shows in Already Applied, High Priority, or Other Roles while flagged as follow-up. If a follow-up role is later rejected and you don't reapply, it's automatically dropped from the Follow-up table (it's no longer "active").

Every section can be expanded or collapsed by clicking its header, and each section's default state (open or collapsed) is configurable per section — see `report_section_defaults` in `config.json` below. The 🚫 Excluded section additionally has four checkboxes ("⛔ NOGO" / "🔒 Closed" / "🔽 Low score" / "❌ Excluded") to temporarily hide those rows for a cleaner view — this is just a decluttering aid for the current viewing session (unticking one doesn't persist while you keep clicking around the same open report, and never changes the header counters). Whether each checkbox starts ticked or unticked on a freshly generated report is configurable via `excluded_filter_defaults` in `config.json` (all four default to ticked). Similarly, 📂 Already Applied has two checkboxes ("🟠 Applied" / "🔴 Rejected"), configurable via `applied_filter_defaults` (both default to ticked). Every row in Excluded carries exactly one status: NOGO wins if a manual override says so, otherwise Closed if the listing no longer accepts applications, otherwise Low score if it simply didn't clear the scoring bar (see `other_roles_min_score` below), otherwise Excluded if its title matched a keyword in `title_exclusion_keywords` before it was ever scored.

### Top Priority

🔝 Top Priority sits above every other section and surfaces what needs your attention this week without scanning the whole report. It has two parts, side by side:

- **Interviews Timeline** — a lane-per-company SVG chart plotting your interview dates (past and upcoming), so you can see your interview pipeline at a glance.
- **Next Steps** — a Due / Company / Title / Next Step table, built from any 🎯 Interview, 📌 Follow-up, or 💔 Failed Interview entry in `inputs/job_feedback.json` that has a `next_step` note. Rows due outside the current calendar week (Monday–Sunday) are visually de-emphasised so this week's actions stand out. Add a next step the same way you give any other feedback — e.g. *"Acme Head of Partnerships: next step is to send a thank-you note, due Friday"* — and Claude records `next_step` (and `next_step_due_date`, when a date is given) on that entry.

Like every other section, its collapsed/expanded default is controlled in `config.json` — see `report_section_defaults.next_steps` below (default: `"open"`).

### Sorting

Three sections have client-side sort buttons ("Sort by:") above their table, letting you reorder rows without regenerating the report:

- **📂 Already Applied** — Score, Company, or Status Date. Default: Status Date, descending (`applied_table_sort_default`).
- **📋 Other Roles** — Score or Company. Default: Score, descending (`other_roles_table_sort_default`).
- **📌 Follow-up** — Applied or Company. Default: Applied, descending (`followup_table_sort_default`).

Clicking a button toggles ascending/descending on repeat clicks. This is purely a per-view reorder — it never touches the underlying cache/feedback data or the header counters, and doesn't persist between report opens (each freshly generated report starts at its configured default). Change any default by editing the corresponding key in `config.json` or telling Claude in chat (e.g. *"default the Other Roles table to sort by Company"*).

In addition to highlighting job opportunities, the automation is two-way and allows you to provide contextual information such as:

- NOGO on specific roles
- building a shortlist of opportunities to follow-up
- tracking ongoing interviews and outcomes

The Managing job feedback section shows examples of instructions. These will update the report without having to re-run the automation entirely, and will of course be taken into account in subsequent runs.

---

## File reference

| File | Purpose |
|------|---------|
| `TASK_prompt.txt` | The master prompt Claude follows every run. Defines the full workflow: what to read, how to score, what to output. |
| `prompts/CV_master.txt` | Your CV in plain text. Used for cover letters and outreach drafts. Only used for scoring if `use_cv_for_scoring` is set to `true` in `config.json` (default: false). |
| `prompts/scoring_rubric.txt` | Weighted scoring criteria (0–100). Defines what makes a role a strong match (seniority, function, industry, location, company quality). |
| `prompts/job_extraction_instructions.txt` | Tells Claude what fields to extract from each LinkedIn alert email (title, company, location, salary, apply link, etc.). |
| `config.json` | Configuration file. Defines Gmail label names, lookback periods, and feature toggles. Edit this to adapt the project to your own Gmail setup. |
| `inputs/job_feedback.json` | Your manual overrides. Add entries here to mark roles as NOGO (`skip`), `closed`, `interview`, or `follow-up`. Claude reads this on every run. Entries are matched to report jobs by company + title (+ location when known — see `location` field, added to disambiguate the same company+title posted in different cities). Each entry is automatically enriched with: the LinkedIn job URL (`url`), hiring team details (`hiring_manager_name`, `hiring_manager_linkedin`), and 1st-degree LinkedIn contacts at the company (`L1_contacts_url`, `L1_contacts`). |
| `cache/applications_cache.json` | Auto-generated cache of application and rejection history, built from your Gmail `Jobs` label. Created automatically on the first run. On subsequent runs only new emails (since the last run) are scanned, making status checks fast regardless of how long your job search has been running. Entries are matched by company + title (+ location when stated in the email, falling back to company + title otherwise). Do not edit manually. |
| `cache/applications_archive.json` | Auto-generated archive of stale application entries (no activity for longer than `applications_archive_after_months` months). Archived entries are moved back to the live cache if a new rejection email arrives. Do not edit manually. |
| `cache/jobs_seen_cache.json` | Auto-generated cache of every LinkedIn job ID scored to date. Prevents re-scoring the same job on subsequent runs when it reappears in alert emails, and catches reposts under a brand-new job ID by matching on company + title + location — the score is copied across, never recomputed, for a genuine repost. Stores score, reasons, flags, and location per job ID. Do not edit manually. |
| `cache/jobs_page_cache.json` | Auto-generated cache of LinkedIn page visit results (open/closed, salary, applicant count) per job ID. Eliminates redundant Chrome visits: closed jobs are never re-checked; open jobs appearing in the current report are re-checked after `job_page_recheck_days` days (default: 7). Kept per job ID intentionally (not deduped by role) since open/closed status and salary are specific to each individual posting. Do not edit manually. |
| `css/report-style-template.css` | The CSS template used when generating HTML reports. Claude reads this on every run and applies its styles to the output. Do not edit unless you want to change the visual design of all future reports. |
| `reports/daily-job-report-YYYY-MM-DD.html` | The output — a dark-blue HTML dashboard with scored, ranked jobs, split into collapsible sections (Top Priority, Open Interviews, Failed Interviews, Follow-up, High Priority, Other Roles, Already Applied, Excluded — see "How it works" above). Open in any browser. The footer shows the run's start/finish time and duration. Every run also strips and republishes this same content to a persistent Claude Artifact — see `report_artifact_url.txt` below. |
| `report_artifact_url.txt` | Auto-generated. The URL of the private, persistent Claude Artifact the report is published/updated to on every run (daily run or feedback update) — the same URL is reused every time rather than creating a new artifact each day. Claude gives you this link in chat after every run. Treat it like any other private link to your data; remove it before re-sharing this project (see "Re-sharing this project" below). |
| `logs/run_log.json` | Auto-generated history of run start/finish timestamps and duration, one record appended per run. Informational only — never read back as an input to scoring or the report. Do not edit manually. |
| `skills/` | Master skill instructions. Claude reads these directly on every run — they are the authoritative source. Contains `check-job-status` (verifies applied/rejected/NOGO status for every job) and `read-all-alert-emails` (ensures all alert emails, including confirmation emails, are fully processed). |
| [`_sample_data/daily-job-report-2026-07-08-anonymised.html`](_sample_data/daily-job-report-2026-07-08-anonymised.html) | An anonymised example of a generated report, so you can see the dashboard's layout and sections before running your own. |

**⚠️ DO NOT FORGET**

1. Copy your CV in plain text in `prompts/CV_master.txt` (currently blank)
2. Review `prompts/scoring_rubric.txt` and adapt the scoring to your ideal job profile.
3. Update `config.json` with your own Gmail label names if they differ from the defaults.

---

## Prerequisites

Before starting, you will need:
- **The Claude desktop app**, connected to this project folder. Visit [claude.ai](https://claude.ai) to get started. This automation has been tested and runs well on **Claude Sonnet 5** (`claude-sonnet-5`), which is recommended for its balance of capability and token efficiency.
- **Gmail connector** installed in Claude Desktop (Settings → Plugins).
- **A connected browser** — the Claude in Chrome extension, or Claude's own built-in browser — so Claude can visit LinkedIn job pages.
- **LinkedIn job alerts** configured for your target roles, set to daily frequency.

---

## Setup to reuse this project

### 1. Gmail — email redirection
- In Gmail, create a label called **`Linkedin Alerts`** or create your own (see step 2).
- Set up LinkedIn job alerts for your target roles. Gmail will receive them; create a filter to auto-label them `Linkedin Alerts`.
  The following filters can be used to redirect to **`Linkedin Alerts`**.

  ```
  Matches: from:(jobalerts-noreply@linkedin.com)
  Do this: Skip Inbox, Apply label "Linkedin Alerts", Never send it to Spam
  ```

  ```
  Matches: from:(jobs-noreply@linkedin.com) subject:(New jobs similar to)
  Do this: Skip Inbox, Apply label "Linkedin Alerts", Never send it to Spam
  ```
- Also create a **`Jobs`** label (or create your own) for application and rejection emails. These are managed manually: each time you submit an application or receive a recruiter response, move that email into the `Jobs` label. This keeps you in control of verifying each application was processed before Claude flags it as applied. If you prefer automation, a filter can be used, but you will also have to take account that some companies may confirm applications directly:
  ```
  Matches: from:(jobs-noreply@linkedin.com) Your application was
  Do this: Skip Inbox, Apply label "Jobs", Never send it to Spam
  ```

Note: keeping Job Alerts and Job Applications in separate labels is intentional for performance. Over time you can accumulate thousands of alert emails, but the task only searches those received within the period defined by `alerts_lookback_days` (default: 7 days). Application and rejection history is managed via `cache/applications_cache.json`: on the first run, Claude scans back `application_lookback_days` days to build the cache; on every subsequent run it only processes new emails since the last run, so performance stays fast regardless of history length.

### 2. Configure `config.json`
Edit `config.json` to match your Gmail label names:

```json
{
  "run_scheduled_pipeline_on_usage_credits": false,
  "gmail_job_alerts_label": "Linkedin Alerts",
  "gmail_job_applications_label": "Jobs",
  "alerts_lookback_days": 7,
  "application_lookback_days": 120,
  "use_cv_for_scoring": false,
  "job_page_recheck_days": 7,
  "applications_archive_after_months": 4,
  "other_roles_min_score": 35,
  "title_exclusion_keywords": ["marketing", "account executive", "enablement", "pre-sales", "presales", "solution consultant", "solutions consultant"],
  "report_section_defaults": {
    "next_steps": "open",
    "open_interviews": "open",
    "follow_up": "open",
    "failed_interviews": "collapsed",
    "high_priority": "open",
    "other_roles": "open",
    "already_applied": "collapsed",
    "excluded": "open"
  },
  "excluded_filter_defaults": {
    "nogo": true,
    "closed": true,
    "low_score": true,
    "title_keyword": true
  },
  "applied_filter_defaults": {
    "applied": true,
    "rejected": true
  },
  "applied_table_sort_default": {
    "key": "date",
    "direction": "desc"
  },
  "other_roles_table_sort_default": {
    "key": "score",
    "direction": "desc"
  },
  "followup_table_sort_default": {
    "key": "applied",
    "direction": "desc"
  }
}
```

- **`run_scheduled_pipeline_on_usage_credits`** — controls whether a SCHEDULED (automatic) daily run is allowed to proceed while your account is running on paid usage credits (extra usage beyond your plan's included limits), including a run that was paused by a usage limit and later resumed or continued. Default: `false` — the scheduled run stops immediately and does nothing that day (no file reads, no Gmail search, no report build, no notification) rather than silently spending usage credits. Set to `true` if you'd rather the scheduled run always proceed regardless of credit usage. This only gates the automatic scheduled firing: it never blocks a run you explicitly ask Claude to do in chat (e.g. *"run the report now"*), and never affects interactive feedback processing (NOGO/Applied/Rejected/etc.) within an already-active session.
- **`gmail_job_alerts_label`** — the Gmail label where LinkedIn job alert emails are stored
- **`gmail_job_applications_label`** — the Gmail label where application and rejection emails are stored
- **`alerts_lookback_days`** — how many days of alert emails to scan (default: 7). A week-wide window means a missed or delayed run (or a skipped weekend) never loses an alert email; the dedup cache (`cache/jobs_seen_cache.json` / `cache/seen_ids.json`) makes re-scanning already-seen days cheap, so there's no real cost to keeping this generous. Increase further if you've missed more than a week and want to catch up.
- **`application_lookback_days`** — how many days back Claude searches for past applications (default: 120)
- **`use_cv_for_scoring`** — if `true`, Claude includes your CV when scoring each role; if `false` (default), scoring uses the rubric only. The CV is always available for cover letters and outreach regardless of this setting.
- **`job_page_recheck_days`** — how many days before re-visiting an open job's LinkedIn page to refresh salary, applicant count, and open/closed status (default: 7). Only jobs appearing in the current report are re-checked; jobs that scored too low to appear are ignored.
- **`applications_archive_after_months`** — how many months of inactivity before an application/rejection entry is moved from `cache/applications_cache.json` to `cache/applications_archive.json` (default: 4). Archiving runs once per calendar month and keeps the live cache lean without losing history — archived entries still count toward the report's header totals and are restored automatically if a rejection email arrives for them later.
- **`other_roles_min_score`** — minimum score (0–100) a role must reach to appear in 📋 Other Roles at all (default: 35). This is a hard floor: previously, any partnership/channel/ecosystem/alliance/GTM-function role appeared in Other Roles regardless of score, which let very low-scoring, loosely-matched roles clutter the section. Now a role must score at least this threshold to appear there — partnership-function roles still don't need to clear the general 50-point bar (that non-partnership threshold is unchanged), but nothing below `other_roles_min_score` appears in Other Roles under any circumstances; it goes to 🚫 Excluded instead. To change it, edit this value directly or tell Claude in chat.
- **`title_exclusion_keywords`** — an array of case-insensitive substrings checked against every new job's title (shown above: `marketing`, `account executive`, `enablement`, `pre-sales`, `presales`, `solution consultant`, `solutions consultant`). A match short-circuits the whole pipeline for that job: it is never scored, never has its LinkedIn page visited, and goes straight to 🚫 Excluded with a "❌ Excluded" status badge — unless a higher-priority status already applies (NOGO, Closed-with-an-application, Interview, Follow-up, or Applied/Rejected), in which case that badge is shown instead. This is a permanent, one-time gate per job ID — a job already scored before a keyword was added is not retroactively re-evaluated automatically. To change the keyword list, edit this value directly or tell Claude in chat.
- **`report_section_defaults`** — controls whether each report section starts expanded (`"open"`) or collapsed (`"collapsed"`) when the HTML report is opened. Every section is independently configurable (`next_steps`, `open_interviews`, `follow_up`, `failed_interviews`, `high_priority`, `other_roles`, `already_applied`, `excluded`); `failed_interviews` and `already_applied` default to `"collapsed"` out of the box, everything else defaults to `"open"`. To change a section's default, just tell Claude in chat (e.g. *"collapse Other Roles by default from now on"*) — it will update this block for you. If this key is missing entirely (e.g. an older `config.json`), Claude falls back to the same defaults shown above.
- **`excluded_filter_defaults`** — controls whether the 🚫 Excluded section's "⛔ NOGO", "🔒 Closed", "🔽 Low score", and "❌ Excluded" checkboxes start ticked (`true`) or unticked (`false`) each time a fresh report is generated. All four default to `true`. To change one, tell Claude in chat (e.g. *"default the NOGO checkbox to unticked from now on"*). If this key or any individual entry is missing (e.g. an older `config.json`), Claude falls back to `true` for whichever is absent.
- **`applied_filter_defaults`** — same idea as `excluded_filter_defaults`, but for the 📂 Already Applied section's "🟠 Applied" / "🔴 Rejected" checkboxes. Both default to `true`.
- **`applied_table_sort_default`** / **`other_roles_table_sort_default`** / **`followup_table_sort_default`** — the default sort applied to each section's table when a fresh report is generated (see "Sorting" above). Each is `{"key": "...", "direction": "asc"|"desc"}`. Valid `key` values: Already Applied — `score` / `company` / `date`; Other Roles — `score` / `company`; Follow-up — `applied` / `company`. Defaults if any key is missing: Already Applied → date desc, Other Roles → score desc, Follow-up → applied desc. Change one by editing `config.json` directly or telling Claude in chat.

If you use different label names in Gmail, update these values here. Claude reads this file on every run and uses these values throughout.

### 3. Connect Gmail to Claude
- In Claude Desktop, install the Gmail connector (Settings → Plugins).
- Grant access to your Gmail account.

### 4. Install the custom skills
- This project includes two custom skills in the `skills/` folder.
- In Claude Desktop, go to Customize → Skills and install both `check-job-status` and `read-all-alert-emails`. This only needs to be done once to enable the skills in Claude Desktop.
- From that point on, Claude reads the skill instructions directly from the local `skills/` folder on every run — the local files are the master. Any future skill updates are made to the local files only; no further action in Customize → Skills is needed.

### 5. Connect a browser
- Install the Claude in Chrome extension, and/or make sure Claude's built-in browser is available (just have the Claude desktop app open).
- Claude uses whichever is available to visit each LinkedIn job page and check if roles are still open and whether a salary is listed.

### 6. Update your CV
- Open your CV in Word, select all, paste into Notepad (or any plain text editor), and save as `prompts/CV_master.txt`. No special formatting needed — plain text is sufficient.

### 7. Update the scoring rubric
Review `prompts/scoring_rubric.txt` and adapt the scoring to your ideal job profile. This is important so that the dashboard can prioritise job opportunities based on the criteria that matter to you: role type, industry, experience, location, and company characteristics. Feel free to add or remove scoring categories based on your requirements.

### 8. Set this folder as your project folder
- In the Claude desktop app, open this folder as your project.
- Claude will read `TASK_prompt.txt` automatically at the start of each session.

### 9. Run it
- Open Claude and say: **"Run the daily job report"**.
- Claude will scan LinkedIn alert emails for the number of days defined in `alerts_lookback_days` (default: 7 days), score all roles, visit each LinkedIn page, save a dated HTML report in this folder, and publish/update the live Claude Artifact dashboard — giving you a clickable link in chat.

### 10. Schedule it (recommended)
The real value of this project is waking up to a ready-made job list every morning. Once your first report runs successfully, automate it by asking Claude: *"Run the daily job report every morning at 8am"*, or use Claude's built-in scheduled tasks feature.

**Usage-credit gate.** By default (`run_scheduled_pipeline_on_usage_credits: false` in `config.json`), the scheduled run will refuse to do anything on a day your account is running on paid usage credits (i.e. beyond your plan's included usage) — it exits immediately with no emails scanned, no report built, and no notification, so the automation never silently burns extra credits on your behalf. You'll still get your daily report on any day you're within your plan's normal usage. If you'd rather the scheduled run always go ahead regardless, set this to `true`. Either way, asking Claude to run or refresh the report yourself in chat always works, and processing feedback (NOGO/Applied/etc.) in an active session is never gated by this.

---

## Managing job feedback

As you interact with job opportunities — applying, interviewing, or deciding to pass — it's important to keep the automation informed. This serves two purposes: first, it keeps the daily report accurate and actionable (no point seeing roles you've already rejected or applied to); second, it builds a persistent memory across runs, so Claude can correctly flag statuses even as new alert emails arrive days later.

You don't edit `inputs/job_feedback.json` directly — just tell Claude in plain English and it updates the file and regenerates the report automatically. There are two ways to do this:

### Quick feedback from the report itself

Every ⭐ High Priority card and every row in the 📋 Other Roles table has a small "— Feedback —" dropdown (NOGO / Applied / Closed). Pick an option and the report:

1. Builds a ready-made prompt — `<Company> <Title> <Location> <Value> Comment: ` — and shows it next to the dropdown.
2. Automatically copies that text to your clipboard (a brief "✓ Copied!" confirms it).

Just paste it into chat with Claude, type your optional comment after `Comment:` (e.g. the reason for a NOGO), and send. Claude parses it exactly like a plain-English feedback message below, updates `inputs/job_feedback.json`, and refreshes/republishes the report and live Artifact. This dropdown only covers NOGO / Applied / Closed — for Interview, Follow-up, On Hold, or anything else, use a plain-English message instead (see below).

### Plain-English feedback

You can always just tell Claude directly, with no need to open the report at all:

**Examples:**

- `"Channel Manager @ Acme: NOGO, the role is too junior"` → flags as ⛔ NOGO
- `"Head of Partnerships @ Acme: applied"` → adds to follow-up tracking
- `"Head of Partnerships @ Acme: interview"` → moves to Open Interviews section
- `"Head of Partnerships @ Acme: failed interview"` → removes from interview list

If the same company posts the same job title in more than one location, mention the location in your command (e.g. `"Head of Partnerships @ Acme (Manchester): NOGO"`) so Claude flags only that specific posting and not an identically-titled role at a different location.

Supported statuses Claude understands:

- ⛔ **NOGO** — role stays visible in the Excluded section but is not actionable
- 🔒 **Closed** — moved to the Excluded section
- 📌 **Follow-up** — tracked in the Follow-up table with application date; this is a single-section override, so it appears only in Follow-up even if also applied to or rejected (see "How it works" above); if later rejected with no reapplication, it's automatically removed from Follow-up
- 🎯 **Interview** — shown at the top of the report in Open Interviews; if the entry has an `interview_round` value (e.g. "3rd round"), it's shown right-aligned on the same row as the company name, in yellow — no brackets/parentheses. If the field is blank or missing, no round indicator is shown
- 💔 **Failed Interview** — shown in the collapsible Failed Interviews section, sorted most recent first
- 🟠 **Applied** / 🔴 **Rejected** (no override) — moved out of High Priority/Other Roles into the 📂 Already Applied section, regardless of score
- ⏸ **On Hold** — purely a cosmetic badge; it never changes which section a role appears in. Use it when a role you've already applied to (or are tracking) goes quiet without being formally rejected (e.g. "the role is on hold" from the recruiter)

### Automatic enrichment

Every time a new entry is added to `inputs/job_feedback.json`, Claude automatically enriches it with additional context at no extra effort from you:

**LinkedIn job URL** — Claude searches LinkedIn using the company name and job title, extracts the job ID, and stores the URL in the `url` field. The Job Title in the Follow-up table links directly to the listing. If the listing cannot be found, the field is left blank.

**1st-degree contacts (L1 Contacts)** — Claude finds your LinkedIn 1st-degree connections who currently work at the company and stores them in `L1_contacts`. In the Follow-up tracker, if there are 3 or fewer contacts their names are displayed as clickable profile links; if there are 4 or more, a single "N contacts" link is shown. If no connections are found, the field is left blank.

**Hiring Team** — When you provide a hiring manager's LinkedIn profile URL (e.g. from the "Meet the hiring team" section on the job page), Claude resolves their full name from their profile and stores both in `hiring_manager_name` and `hiring_manager_linkedin`. The Hiring Team column in the Follow-up table shows their name as a clickable link. You can provide this in your feedback command: e.g. `"Acme: hiring manager is https://linkedin.com/in/janedoe/"`.

### Follow-up tracker columns

The Follow-up table in the report shows 6 columns:

| Column | Source |
|---|---|
| Applied | Date extracted from the comment field |
| Company | Company name |
| Job Title | Job title, linked to the LinkedIn listing |
| Comment | Any additional notes (application date excluded) |
| Hiring Team | Name linked to LinkedIn profile (from `hiring_manager_linkedin`) |
| L1 Contacts | 1st-degree connections at the company |

---

## Troubleshooting

**No jobs appearing in the report** — Check that your LinkedIn alerts are set to daily frequency and that at least one alert email has arrived in Gmail under the label defined in `gmail_job_alerts_label` in `config.json`, in the last 24h.

**Chrome extension errors** — Make sure the Claude in Chrome extension is installed and the browser is open when running the report. Claude needs an active browser to visit LinkedIn job pages.

**Wrong label name** — The Gmail label names in `config.json` must exactly match what you created in Gmail (case-sensitive). If Claude finds no emails, open `config.json` and verify `gmail_job_alerts_label` and `gmail_job_applications_label` match your Gmail labels precisely.

**Same job title appears twice in the report** — This is expected if the same company has posted that title for two different locations (e.g. London and Manchester) — they're scored and shown as separate roles. If they're genuinely the same posting appearing twice, check that their location text matches exactly (or normalises to the same place); if not, this is a role that needs a NOGO/feedback entry scoped to the correct location — see "Managing job feedback" above.

---

## ⚠️ Important — Re-sharing this project

If you pass this project on to someone else, remove all personal data before distributing to avoid inadvertently sharing private information. This list was last reconciled against the actual project folder contents on 2026-12-02 — if you've added your own scratch files since, check for those too.

**Profile / CV**
- Blank `CV_master.txt`
- Re-blank `prompts/CV_master.txt`

**Feedback and caches**
- Empty `inputs/job_feedback.json` (replace contents with `[]`)
- Delete `inputs/job_feedback.json.bak` — same personal feedback data as above, just missed if you only touch the live file
- Delete all files in the `cache/` folder (applications_cache.json, jobs_seen_cache.json, jobs_page_cache.json, applications_archive.json, seen_ids.json, and any one-off scratch/dispatch-ledger files that have accumulated there — all of it is job-search-specific)

**Reports and the live artifact**
- Delete all files in the `reports/` folder
- Delete `report_artifact_url.txt` — it points to a private Claude Artifact tied to your account; don't hand that link to someone else
- Delete any `_artifact_stripped_*.html`, `_tmp_*stripped*.html`, `report_trimmed_for_screenshot.html`, `_tmp_report_before.html`, and similar stripped/trimmed report copies sitting in the project **root** — these are scratch copies made when publishing to the artifact and are easy to miss since they're outside `reports/`
- Delete any `_master_job_list_*.json` files in the project root — full dumps of your scored job list

**Scratch and logs**
- Delete the `.scratch/` folder entirely — it accumulates working files (scored jobs, dedup results, page-visit results, dispatch ledgers) from every run
- Delete any other loose scratch folders that have built up (e.g. `_scratch_tmp/`, `_tmp_agent/`, `_agent_scratch/`, `tmp_agent/`, `tmp_bodies/`, `tmp_build/`, `_tmp_scripts/`) if present — check for anything prefixed `_tmp`, `_run`, or dated, both at the project root and under `cache/`. `_agent_scratch/` in particular holds real scored-job batch files from past runs. Do NOT delete `_sample_data/` — that's the intentional anonymised example report referenced in the File reference table above, not scratch.
- Delete `logs/run_log.json` (or empty it to `[]`) — it's just run-history timestamps, but it's specific to your usage
- Delete `logs/run_log.json.bak` too — same data as above, one version behind, easy to miss if you only touch the live file
- Delete any `logs/dispatch_ledger_*` files — these are run-history ledgers, not just `run_log.json`
- Delete `.build/` and `_build/` entirely — these are full copies of an **older, superseded** build pipeline (pre-dating today's single `build_report.py`). Beyond being dead code, `.build/html_fragments.pkl` and `.build/master_data.pkl` are pickled dumps of real historic job/application data — a privacy risk, not just clutter.
- Delete any stray `_seg*.pkl` files in the project root (e.g. `_seg.pkl`, `_seg_v2.pkl`, `_seg_v3.pkl`, `_seg_v4.pkl`) — orphaned pickle files not referenced anywhere by `TASK_prompt.txt`, `build_report.py`, or `html_spec.md`; leftovers from an abandoned approach, safe to delete
- Delete `__pycache__/` — standard Python bytecode cache, regenerates automatically; never needs to be shared or committed

**Not personal data, but not part of the tool either**
- `linkedin_post_jobhunt_agent.txt` — a draft social-media post about this project. No sensitive data, but it's unrelated to running the automation — leave it out of a clean distribution.

**Safe to keep as-is**
- `skills/`, `css/`, and `prompts/` folders (after re-blanking `prompts/CV_master.txt`) and the `inputs/` folder (after emptying `job_feedback.json` and deleting its `.bak`) — these contain no personal data otherwise and are required for the project to work
- `TASK_prompt.txt`, `html_spec.md`, `build_report.py`, `config.json`, `README.md`, and their `.bak` rolling backups — these are scripts/instructions/config, not personal data
