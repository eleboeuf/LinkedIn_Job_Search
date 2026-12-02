HTML_SPEC_VERSION = "v3"

# html_spec.md — HTML Report Rendering Specification
# MASTER DOCUMENT for build_report.py's output format.
#
# ═══════════════════════════════════════════════════════════════════
# OWNERSHIP & DRIFT PREVENTION — READ BEFORE EDITING
# ═══════════════════════════════════════════════════════════════════
#
# 1. THIS FILE IS THE SINGLE SOURCE OF TRUTH.
#    build_report.py is generated FROM this spec. Never edit
#    build_report.py's HTML output code directly — edit here, then
#    regenerate the script. Direct edits to build_report.py will be
#    overwritten the next time the spec changes.
#
# 2. VERSION TAG MUST STAY IN SYNC.
#    The first line of this file sets HTML_SPEC_VERSION.
#    build_report.py embeds the same string as a top-level constant:
#      HTML_SPEC_VERSION = "v3"
#    Before running build_report.py on any daily run, Claude MUST
#    verify these two strings match (see DRIFT CHECK in TASK_prompt.txt).
#    If they differ, regenerate build_report.py first — do not run a
#    stale script.
#
# 3. HOW TO MAKE A SPEC CHANGE (required procedure):
#    a. Edit this file.
#    b. Increment the version: v1 → v2 → v3 … (top line of this file).
#    c. In the SAME session, regenerate build_report.py from this spec
#       and update its HTML_SPEC_VERSION constant to match.
#    d. Never leave this file and build_report.py on different versions
#       at the end of a session.
#
# 4. NEVER SKIP THE DRIFT CHECK.
#    Even if you are certain nothing changed, run the check — it takes
#    one second and prevents a corrupted report silently shipping.
#
# 5. css/report-style-template.css IS A DEPENDENCY.
#    Rules here reference CSS classes defined there. If you change a
#    class name in this spec, update report-style-template.css in the
#    same session, then regenerate build_report.py.
#
# ═══════════════════════════════════════════════════════════════════

   Output — a clean HTML dashboard with a DARK BLUE theme (navy background
   #0a1628, dark blue cards #112240, light text — never white/light backgrounds)
   and the following sections, in order (🔝 Top Priority, 🎯 Open Interviews, 💔 Failed Interviews,
   📌 Follow-up, ⭐ High Priority, 📋 Other Roles, 📂 Already Applied, 🚫 Excluded — see
   a-1/a0/a0b/a1/a/b/b2/c below):
   ALL SECTIONS COLLAPSIBLE: every section
   listed above (🔝 Top Priority, 🎯 Open Interviews, 💔 Failed Interviews, 📌 Follow-up, ⭐ High
   Priority, 📋 Other Roles, 📂 Already Applied, 🚫 Excluded) must be wrapped in a
   native HTML <details class="section-details">...<summary>...</summary>...</details>
   element instead of a plain <div class="section-title">...</div> heading, so each
   section can be independently expanded/collapsed by clicking its header.
   OPEN/COLLAPSED DEFAULT PER SECTION IS CONFIG-DRIVEN: read config.json's
   "report_section_defaults" object, which maps each section to "open" or
   "collapsed":
     {
       "report_section_defaults": {
         "next_steps": "open",
         "open_interviews": "open",
         "follow_up": "open",
         "failed_interviews": "collapsed",
         "high_priority": "open",
         "other_roles": "open",
         "already_applied": "collapsed",
         "excluded": "open"
       }
     }
   (already_applied changed back to "open" on 20 November 2026, now that the section
   is limited to the last 90 days — see config.json for the live value.)
   For each section, if its value is "open" → include the `open` attribute on
   that section's <details> tag; if "collapsed" → omit the `open` attribute
   entirely (do not write `open="false"` — HTML boolean attributes are only
   present or absent). If config.json does not yet have a
   "report_section_defaults" key (e.g. an older config.json), fall back to the
   values shown above (all open except failed_interviews and already_applied
   collapsed) as the built-in default, and do NOT fail the run — just proceed
   with those values
   without editing config.json (that's the user's choice to add, not something
   to silently write in). If the user asks in chat to change a section's
   default (e.g. "collapse Other Roles by default from now on"), update the
   corresponding key in config.json — this is the only way these defaults
   persist across runs; there is no per-report memory otherwise.
   The CSS for this (`.section-details` and its summary/marker rules) lives in
   css/report-style-template.css alongside the existing .failed-details rules —
   copy it into every report's embedded <style> block verbatim, same as every
   other rule under MANDATORY STYLE REFERENCE below. Do not re-derive or
   hand-edit these rules per report.
   The <summary> text is simply the section title (e.g. "🎯 Open Interviews",
   "⭐ High Priority") for sections whose config default is "open" — for a
   section configured "collapsed", append " (click to expand)" to its summary
   text (matching Failed Interviews' existing hint, which is no longer
   hardcoded to that one section — ANY section configured "collapsed" gets the
   same hint, since a collapsed section benefits from the affordance regardless
   of which one it is). Do not invent a different CSS class per section beyond
   the one existing exception — 💔 Failed Interviews keeps its own distinct
   class="failed-details" (red theme, see a0b below) for visual reasons
   unrelated to the open/collapsed logic; every other section shares
   .section-details, exactly like .data-table/.roles-table is shared across
   tables.
   HEADER — At the very top of the report, always display:
   - Title: "LinkedIn Job Report"
   - Subtitle: "<Day DD Month YYYY> • Automated scan of Linkedin Alerts (last <alerts_lookback_days> days)"
   - A row of summary counter cards in this exact order:
       1. APPLICATIONS — (count of entries in cache/applications_cache.json where at least one
          event has applied_date OR rejected_date set) + archived_count from
          cache/applications_archive.json. Mint colour (#64ffda). CLARIFIED 16 July 2026, per
          user request: count on the DATE field, not the email_id field — application_email_id
          being null does not disqualify an event, since manually-reported applications/
          rejections (told to Claude in chat, with no Gmail confirmation email — e.g. Optiml,
          MBR Partner, and Nexthink's rejection) are just as real as email-confirmed ones and
          must count toward these totals. The email_id fields remain useful for provenance and
          duplicate-detection during the Gmail delta scan (STEP 7), but were never meant to
          gate the header counters — this replaces the original (pre-16-July-2026) formula
          which incorrectly required application_email_id/rejection_email_id specifically.
       2. REJECTIONS — (count of entries in cache/applications_cache.json where at least one
          event has rejected_date set) + archived_rejected from
          cache/applications_archive.json. Red colour (#f87171). Same 16 July 2026
          clarification as APPLICATIONS above — count on rejected_date, not rejection_email_id.
       3. PENDING — APPLICATIONS minus REJECTIONS (applications with no rejection received).
          Orange colour (#fb923c). This is equivalent to (live pending entries) +
          archived_pending from cache/applications_archive.json.
          Do NOT read every entry in cache/applications_archive.json for this calculation —
          use the archived_count / archived_rejected / archived_pending summary counters
          at the top of the file, not a full scan of its applications array.
       4. INTERVIEWS — count of jobs with status_override "interview". Bright green colour (#22c55e).
       5. FAILED INTERVIEWS — count of jobs with status_override "failed_interview". Red colour (#f87171).
       6. JOBS FOUND — total number of jobs in the report (excluding already-closed)
       7. HIGH PRIORITY — jobs scoring ≥ 75, not NOGO/closed, not already shown as an
          Open Interview (status_override "interview" jobs belong only in the 🎯 Open
          Interviews section at the top, not duplicated into High Priority), and not
          already 🟠 Applied/🔴 Rejected (those count only toward the 📂 Already
          Applied section, per rule b2 — added 8 July 2026, no separate header
          counter for Already Applied was requested, so its jobs simply don't
          inflate the High Priority count)
       8. FOLLOW-UPS — count of jobs with status_override "follow-up"
       9. CLOSED — count of jobs marked 🔒 Closed in the Status column/field
          (i.e. rendered with the Closed badge in 🚫 Excluded). A job with
          status_override "closed" that is ALSO Applied/Rejected shows an
          Applied/Rejected badge instead, in 📂 Already Applied (see APPLIED VS
          CLOSED PRECEDENCE) — it does NOT count toward this Closed total,
          since it isn't displaying a 🔒 Closed badge anywhere in the report.
       CSS classes for coloured numbers: .num (mint), .num-red (red #f87171), .num-orange (orange #fb923c).
       Add these to the .stat-box CSS block at the top of every report.
   Counter cards use dark blue background (#112240), mint/teal accent colour (#64ffda),
   grey label text, and rounded borders matching the rest of the dashboard.

   MANDATORY STYLE REFERENCE — Use the CSS template in `css/report-style-template.css` in the `css/` folder.
   This file is the canonical styling for all daily reports. Key colours:
     Accent: #64ffda (mint green) — stat numbers, company names, score badges, buttons, bullet markers
     Borders: #1e3a5f throughout
     Links: #64b5f6
     Salary: #fbbf24
   Do NOT deviate from this template unless the user explicitly requests a change.
   STATUS COLUMN MUST NEVER WRAP TO TWO LINES: the
   Other Roles table must carry class="data-table roles-table" on its <table> tag, and the
   Excluded table must carry class="data-table excluded-table" on its <table> tag (both keep
   the shared "data-table" class for base styling). This lets the CSS target the Status
   column's exact position in each table (6th column in Other Roles, which has a Salary
   column; 5th column in Excluded, which does not) with white-space: nowrap, regardless of
   the differing column counts between the two tables. The rules already live in
   css/report-style-template.css (`.roles-table th:nth-child(6)/td:nth-child(6)` and
   `.excluded-table th:nth-child(5)/td:nth-child(5)`) — copy that CSS into each report's
   embedded <style> block verbatim, and apply the matching table classes when generating the
   HTML rows. The 📂 Already Applied table has the SAME columns as Other
   Roles (Score/Company/Title/Location/Salary/Status/Notes), so it must also carry
   class="data-table roles-table" and inherits the same 6th-column no-wrap rule — do not
   invent a separate CSS selector for it.
   ALREADY APPLIED — 90-DAY HARD CUTOFF: At the Python level (before rendering),
   filter the already_applied list to only include entries where app_date >= TODAY - 90 days.
   Entries with no app_date are kept. This applies to ALL statuses (Applied and Rejected).
   Older applications remain in applications_cache.json and are queryable via chat.
   ALREADY APPLIED — TIME FILTER BUTTONS: The sort controls row includes a client-side
   time filter group on the right: buttons 7d / 30d / 60d / 90d (no 'All' button).
   The 7d button is active by default (DOMContentLoaded calls filterAppliedByDays(7)).
   Each button adds/removes CSS class aa-date-hidden (display:none !important) on rows
   whose data-app-date attribute is older than the selected window.
   ALREADY APPLIED — STATUS CELL FORMAT:
   - Applied: <span class='status-applied'>Applied DD-MM-YYYY<br>
     <span style='font-size:0.8em;color:#8892b0;'>(X days ago)</span></span>
     where X = (TODAY - app_date).days
   - Rejected: <span class='status-rejected'>Rejected DD-MM-YYYY<br>
     <span style='font-size:0.8em;color:#8892b0;'>(after X days)</span></span>
     where X = (rejected_date - applied_date).days via latest_applied_rejected().
     The '(after X days)' line is omitted if no applied_date is available.
   ON HOLD — ADDITIVE STATUS BADGE (added v3, does NOT affect section placement):
   status_override "on_hold" is a new entry in the job_feedback.json status_override
   vocabulary (alongside skip/closed/interview/follow-up/failed_interview). Unlike every
   other status_override value, "on_hold" is PURELY COSMETIC — it never participates in
   section_for() placement logic and must never be added as a case there. A job with
   status_override "on_hold" is placed in whichever section its OTHER attributes already
   determine (interview/failed_interview/follow-up precedence, then Applied/Rejected per
   cache/applications_cache.json → 📂 Already Applied, then closed → 🚫 Excluded, then
   title-keyword/score-based placement) exactly as if "on_hold" were not set at all. The
   only effect of "on_hold" is an additional badge rendered ALONGSIDE whatever status the
   job already shows, in every section capable of displaying a status/notes cell:
     <span class="status-onhold">⏸ On Hold</span>
   CSS (css/report-style-template.css): `.status-onhold { color: #a78bfa; font-weight: 600;
   margin-left: 6px; }` — soft violet #a78bfa, chosen because it does not collide with any
   existing status colour (mint #64ffda / orange #fb923c / red #ef4444,#f87171 / green
   #22c55e / gold #fbbf24,#facc15 / blue #64b5f6 are all already in use elsewhere).
   Rendering rules, by section:
   - 📋 Other Roles table and 📂 Already Applied table (both driven by the shared
     status_text(m) helper): append the badge to whatever status_text(m) already returns
     (Applied/Rejected span, or "—" when there is no application status — in the "—" case
     the badge replaces the em-dash rather than being appended after it, so the cell never
     reads "— ⏸ On Hold").
   - 🚫 Excluded table: append the badge after the existing status label (⛔ NOGO / 🔒 Closed
     / ❌ Excluded / 🔽 Low score) in the Status column. (status_override "on_hold" can only
     co-occur with "closed"/"skip" for a FUTURE re-labelled entry if the project ever allows
     multiple simultaneous overrides — today status_override is a single field, so in
     practice this shows only alongside title_keyword/low_score exclusions; the markup
     supports NOGO/Closed too for forward-compatibility with no extra cost.)
   - ⭐ High Priority cards: render a `<div class="status-onhold-line">⏸ On Hold</div>` line
     on the card (same place a salary-line would go, after `.location`), using the same
     `.status-onhold` colour (`.status-onhold-line` inherits `.status-onhold`'s colour but
     is block-level so it doesn't need to sit inside running text).
   This is the closest analog to the existing ⛔ NOGO / 🔒 Closed badges, with ONE
   deliberate difference: NOGO and Closed are HARD GATES that force placement into
   🚫 Excluded (see the NOGO/CLOSED HARD GATE in TASK_prompt.txt) — "on_hold" is never a
   gate and must never be added to that hard-gate check or to section_for().
   EXCLUDED SECTION — LOOKBACK FILTER: At the Python level, filter the excluded list
   to only include entries where first_seen >= TODAY - alerts_lookback_days (config.json).
   Entries with no first_seen are dropped. Keeps the section focused on the current
   alerts window rather than the full historical archive.
   FEEDBACK DROPDOWN — HIGH PRIORITY CARDS: Each HP card includes a .card-action-bar
   div after the 'View Job' button with:
   - <select class='feedback-select' data-company='..' data-title='..' data-location='..'
     onchange='hpFeedback(this)'> Options: (blank), NOGO, Applied, Closed
   - hpFeedback() builds prompt '<company> <title> <location> <value> Comment: ',
     displays it in .feedback-prompt > .feedback-text, and auto-copies via
     navigator.clipboard.writeText(). Confirmation shown in .copy-status ('checkmark Copied!').
   FEEDBACK DROPDOWN — OTHER ROLES TABLE: Same .or-action-bar dropdown appended after
   the status cell content, using the same hpFeedback() JS function.
   CSS for all above lives in css/report-style-template.css:
   .card-action-bar, .feedback-select, .feedback-prompt, .feedback-text, .copy-status,
   .or-action-bar, .aa-date-filter-group, tr.aa-date-hidden
   REPORT-LEVEL DEDUP BY COMPANY+TITLE+LOCATION — MANDATORY (companion to the
   COMPANY+TITLE+LOCATION REPOST CHECK in the DEDUPLICATION step above): same company +
   same job title + same location = one entry in the report, never one per job ID (per the
   CANONICAL RULE — UNIQUE ROLE IDENTIFIER section above). If the repost check above found
   that two or more job IDs share the same normalised company+title+location triple, render
   exactly ONE card/row for that triple in whichever section it belongs to — do not show the
   original and the repost as separate cards/rows just because they have different job IDs.
   The same company+title posted in a DIFFERENT location is NOT deduped — render each
   location as its own separate card/row (e.g. "Director of Alliances EMEA" at the same
   company posted for both London and Manchester are two distinct entries, each scored and
   displayed independently). Choose which job ID's data to
   display using this priority: (1) prefer whichever posting is currently open per
   cache/jobs_page_cache.json — if the original closed but the repost is open, show the
   repost, and vice versa; (2) if more than one is still open, prefer the most recently
   first_seen job ID; (3) if all are closed, show the most recently first_seen job ID and
   mark it 🔒 Closed. The Apply link, and salary shown must all come from
   that one chosen job ID's page-cache entry — never mix fields from two different job IDs
   on the same card/row. Do not silently drop the other job ID(s) without a trace; optionally
   note them in the card/row's Notes as "Also reposted as job <id>" if there's room, but this
   is informational only, not mandatory.
   a-1. 🔝 Top Priority section.
       Uses the shared <details class="section-details"><summary>...</summary>...</details>
       pattern like every other section (its config key is report_section_defaults.next_steps,
       default "open" — see the OPEN/COLLAPSED DEFAULT PER SECTION rule above). Inside the
       <details>, render a 2-column side-by-side grid. The Interviews Timeline (left
       cell) is also redesigned this same revision from a single merged-axis SVG into a
       grouped per-company LANE VIEW SVG — see rule a-1.a below for the full new algorithm:
       <details class="section-details" open>
       <summary>🔝 Top Priority</summary>
         <div class="next-steps-grid">
           <div class="timeline-card">
             <div class="next-steps-card-title">Interviews Timeline</div>
             <svg viewBox="0 0 1000 {height}" ...> ... </svg>
           </div>
           <div class="nextstep-card">
             <div class="next-steps-card-title">Next Steps</div>
             <table class="data-table"> ... </table>
           </div>
         </div>
       </details>
       CSS: `.next-steps-grid` is a 2-column CSS grid (`grid-template-columns: 1fr 1fr;
       gap: 16px; margin-bottom: 16px;`), collapsing to a single column under ~700px
       viewport width via a media query, same as the very first version of this section
       had. `.timeline-card` and `.nextstep-card` are both dark cards (background #112240,
       border 1px solid #1e3a5f, border-radius 8px, padding 14px) filling their grid cell.
       `.next-steps-card-title` (small uppercase label, color #8892b0, margin-bottom 8px,
       matching `.lbl` in stat boxes) lives in css/report-style-template.css alongside the
       other section-specific rules. The Next Steps table uses the shared `.data-table`
       class (no new table-level class needed). The old `.interview-timeline-wrap` and
       `.timeline-undated` classes from the previous full-width revision are removed —
       "undated" companies are no longer listed in a separate div below the SVG; they now
       get their own lane inside the SVG itself (see step 6 of rule a-1.a below).
       a. INTERVIEWS TIMELINE — GRAPHICAL SVG, GROUPED LANE VIEW
RUN TIMING FOOTER — MANDATORY (documented 22 Nov 2026 after a bug where the footer
literally hardcoded "PENDING" instead of interpolating the run-timing constants):
At the very end of the HTML body, after all other sections, render exactly:
  <div class="note">Run started: {RUN_START_ISO} • Run finished: {RUN_END_ISO} • Duration: {RUN_DURATION}</div>
using the module-level RUN_START_ISO / RUN_END_ISO / RUN_DURATION constants that the
orchestrating run sets at the top of build_report.py before each run (per the RUN TIMING
section of TASK_prompt.txt). This is informational only — it must never affect scoring,
segmentation, or any header counter. Do not hardcode "PENDING" — if a run is saving a
mid-run draft before the end time is known, that is a caller error, not something this
template should silently paper over.
