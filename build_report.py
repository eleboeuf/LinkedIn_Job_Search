# -*- coding: utf-8 -*-
"""Build reports/daily-job-report-YYYY-MM-DD.html. HTML format defined in html_spec.md. See DRIFT CHECK in TASK_prompt.txt."""
HTML_SPEC_VERSION = "v3"  # Must match html_spec.md — see DRIFT CHECK in TASK_prompt.txt
import json, re, html, datetime, shutil, os

BASE = "."
TODAY = "2026-12-02"
TODAY_D = datetime.date(2026, 12, 2)
RUN_START_ISO = "2026-12-02T18:27:11Z"
RUN_END_ISO = "2026-12-02T18:38:46Z"
RUN_DURATION = "11m 35s"

def load(p):
    return json.load(open(f"{BASE}/{p}", encoding="utf-8"))

def save(p, data):
    full = f"{BASE}/{p}"
    if os.path.exists(full):
        shutil.copyfile(full, full + ".bak")
    with open(full, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    # validate
    json.load(open(full, encoding="utf-8"))

cfg = load("config.json")
seen_raw = load("cache/jobs_seen_cache.json")
seen = seen_raw["seen_jobs"]
page_raw = load("cache/jobs_page_cache.json")
page = page_raw["jobs"]
apps_raw = load("cache/applications_cache.json")
apps = apps_raw["applications"]
arc = load("cache/applications_archive.json")
fb = load("inputs/job_feedback.json")

OTHER_MIN = cfg.get("other_roles_min_score", 35)
TITLE_EXCL = [k.lower() for k in cfg.get("title_exclusion_keywords", ["marketing", "account executive", "enablement"])]
SECT_DEFAULTS = cfg.get("report_section_defaults", {
    "next_steps": "open", "open_interviews": "open", "follow_up": "open",
    "failed_interviews": "collapsed", "high_priority": "open", "other_roles": "open",
    "already_applied": "collapsed", "excluded": "open"})
EXCL_DEFAULTS = cfg.get("excluded_filter_defaults", {"nogo": True, "closed": True, "low_score": True, "title_keyword": True})
APPLIED_DEFAULTS = cfg.get("applied_filter_defaults", {"applied": True, "rejected": True})
APPLIED_SORT_DEFAULT = cfg.get("applied_table_sort_default", {"key": "date", "direction": "desc"})
OTHER_SORT_DEFAULT = cfg.get("other_roles_table_sort_default", {"key": "score", "direction": "desc"})
FOLLOWUP_SORT_DEFAULT = cfg.get("followup_table_sort_default", {"key": "applied", "direction": "desc"})
ALERTS_LOOKBACK = cfg.get("alerts_lookback_days", 7)

# ---------- normalisation ----------
def norm(s):
    return re.sub(r'[^a-z0-9]', '', (s or '').lower())

def normco(s):
    s = re.sub(r'\s*\(.*?\)\s*$', '', (s or '').strip())
    # MATCHING KEY BUG, pipe-annotation variant (found 2026-10-11): inputs/job_feedback.json's
    # "SR2 | Socially Responsible Recruitment" vs cache/jobs_seen_cache.json's bare "SR2" for
    # the same posting — the existing trailing-"(...)" strip doesn't cover a " | annotation"
    # suffix. Strip it the same way, from BOTH sides (this function is used symmetrically for
    # every company string compared), so a side that already carries the enriched "X | Y" form
    # consistently on both ends (e.g. SONAR 360, Futureheads Recruitment) still cancels out and
    # keeps matching exactly as before.
    s = re.sub(r'\s*\|.*$', '', s)
    return re.sub(r'[^a-z0-9]', '', s.lower())

LOC_EQUIV = [
    ("greater london", "london"),
    ("london area, united kingdom", "london"),
    ("london, uk", "london"),
    ("london, united kingdom", "london"),
    ("london area, uk", "london"),
    ("uk remote", "uk"),
    ("london / uk", "london"),
    ("england, uk", "uk"),
    ("united kingdom", "uk"),
]

def norml(s):
    s = (s or '').lower()
    s = re.sub(r'\(.*?\)', '', s).strip()
    # MATCHING KEY BUG FIX (2026-10-09, corrected same day after two broken attempts):
    # job_feedback.json locations are often stored as a full "City, Region, United
    # Kingdom" string (e.g. "London, England, United Kingdom") while jobs_seen_cache.json
    # locations are typically just the city (e.g. "London") or "City Area, United
    # Kingdom". These generic suffix-strips MUST run before the LOC_EQUIV table below,
    # because LOC_EQUIV's own ("united kingdom", "uk") entry will otherwise consume the
    # "united kingdom" substring first via plain s.replace() and leave the preceding
    # ", England,"/"Area," fragment stuck to the city name (first attempt ran a narrower
    # version of this AFTER the table and it only fixed the no-"area" case while breaking
    # "London Area, United Kingdom" users must still be able to key3-match; second attempt
    # ran it before the table but without the "area" variant, which still broke "London
    # Area, United Kingdom" -> "london area" instead of "london"). Verified against
    # "London", "London, England, United Kingdom", "London Area, United Kingdom",
    # "Manchester, England, United Kingdom", "United Kingdom" alone, "England, UK",
    # "Greater London", and "UK Remote" before landing this version.
    s = re.sub(r'\s*area\s*,\s*(england|scotland|wales|northern ireland)\s*,\s*united kingdom\s*$', '', s)
    s = re.sub(r'\s*area\s*,\s*united kingdom\s*$', '', s)
    s = re.sub(r',\s*(england|scotland|wales|northern ireland)\s*,\s*united kingdom\s*$', '', s)
    # BARE REGION+COUNTRY BUG FIX (added 2026-11-08, after NEC Software Solutions'
    # 'Strategic Partnership Manager' repost pair failed to dedupe: the OLD posting's
    # location was stored as the bare "England, United Kingdom" (region + full country
    # name, no city at all) while the NEW repost's location was simply "United Kingdom"
    # -- the three regexes above only strip a region+country suffix that is preceded by
    # a CITY/comma (e.g. "London, England, United Kingdom"), so a location that is
    # ONLY "<region>, United Kingdom" with nothing before it fell through all three
    # untouched and survived to the final alnum-strip as "englanduk", never matching
    # plain "united kingdom" -> "uk". Anchor on the whole string (^...$) so this only
    # fires when the region+country IS the entire location, not when it's a suffix of
    # a longer city-qualified string (those are already handled above).
    # NARROWED 2026-11-08 (same-day correction): only "England, United Kingdom" is
    # folded into the generic "uk" bucket here, matching the existing "england, uk"->"uk"
    # LOC_EQUIV precedent for the abbreviated form -- England is the one region LinkedIn
    # commonly uses as a generic stand-in for "UK-wide, no specific city" on this
    # project's postings (see NEC Software Solutions below). Scotland/Wales/Northern
    # Ireland are NOT included here: a bare "Scotland, United Kingdom" vs "England,
    # United Kingdom" posting for the SAME company+title (e.g. M&G "Head of Advisory
    # Relationships") are genuinely different, deliberately-specified regions per the
    # CANONICAL RULE -- do not treat them as equivalent, only England<->bare-UK.
    s = re.sub(r'^england\s*,\s*united kingdom\s*$', 'uk', s)
    for a, b in LOC_EQUIV:
        s = s.replace(a, b)
    s = re.sub(r',\s*united kingdom\s*$', '', s)
    return re.sub(r'[^a-z0-9]', '', s)

def key3(company, title, location):
    return (normco(company), norm(title), norml(location))

def key2(company, title):
    return (normco(company), norm(title))

# ---------- build lookup indices for feedback and applications ----------
fb_by3, fb_by2 = {}, {}
# PRECEDENCE-AWARE TIE-BREAK (added 2026-10-11, after finding 8 roles with BOTH a "closed"
# and a later "skip" feedback entry for the exact same company+title+location -- a plain
# setdefault() keeps whichever entry happens to appear FIRST in array order, which silently
# showed "closed" instead of "skip" for all 8, violating the NOGO-TAKES-PRECEDENCE rule.
# inputs/job_feedback.json has since been cleaned up to merge those duplicates away, but this
# tie-break is kept as a safety net against the same class of data issue recurring (e.g. a
# future repost inheriting a stale "closed" override while a separate "skip" entry for the
# same role also exists): among entries sharing one k3, always prefer status_override "skip"
# over any other value, regardless of array order.
_STATUS_RANK = {"skip": 0}  # anything else ranks equal/lower (order among non-skip entries
                            # is still first-wins, matching the prior setdefault behaviour)
for e in fb:
    k3 = key3(e.get("company"), e.get("title"), e.get("location") or "")
    existing = fb_by3.get(k3)
    if existing is None or (
        e.get("status_override") == "skip" and existing.get("status_override") != "skip"
    ):
        fb_by3[k3] = e
    if not (e.get("location") or "").strip():
        k2 = key2(e.get("company"), e.get("title"))
        existing2 = fb_by2.get(k2)
        if existing2 is None or (
            e.get("status_override") == "skip" and existing2.get("status_override") != "skip"
        ):
            fb_by2[k2] = e

app_by3, app_by2 = {}, {}
for a in apps:
    k3 = key3(a.get("company"), a.get("title"), a.get("location") or "")
    app_by3.setdefault(k3, a)
    if not (a.get("location") or "").strip():
        app_by2.setdefault(key2(a.get("company"), a.get("title")), a)
# BUG FIX (01/12/2026): archived applications_cache entries (moved to
# cache/applications_archive.json by the monthly archiving pass, STEP 7c) were never
# indexed into app_by3/app_by2, so a job whose application record got archived (simply
# because enough months passed since the last event -- NOT because the job disappeared
# from jobs_seen_cache.json, which keeps every scored job forever) silently lost its
# Applied/Rejected status for SECTION-PLACEMENT purposes and popped back into High
# Priority / Other Roles / Excluded based on score alone, as if never applied to. Found
# 01/12/2026 when the first-of-month archiving pass moved 8 old pending/rejected
# applications (Grey Matter Recruitment, EXL, Appian, Braze x2, Cosine, Attentive x2,
# Atlassian) to the archive and all 8 immediately reappeared as fabricated "new" High
# Priority cards. The header-counter math (applications_ct/rejections_ct) already added
# archived_count/archived_rejected correctly -- only this section-placement lookup was
# missing the archive. Fix: index archive entries too (archive entries never override a
# live-cache entry for the same key, since a key should only ever exist in one place at
# a time, but setdefault keeps that invariant safe either way).
for a in arc.get("applications", []):
    k3 = key3(a.get("company"), a.get("title"), a.get("location") or "")
    app_by3.setdefault(k3, a)
    if not (a.get("location") or "").strip():
        app_by2.setdefault(key2(a.get("company"), a.get("title")), a)

# JOB-ID-KEYED FEEDBACK INDEX (added 2026-11-05, after finding Duval Associates Ltd /
# Vendor Partner Manager (job_id 4485408371, status_override "closed" dated
# 2026-11-05) leaking into Other Roles instead of Excluded. Root cause: jobs_page_cache.json
# carries the shorter authoritative company name "Duval Associates Ltd" for this job_id,
# which replaces the master-list `company` variable used to compute k3 -- but
# inputs/job_feedback.json's own entry still carries the longer, un-corrected
# "Duval Associates Ltd - Permanent Recruitment Specialists" (a " - <suffix>" variant
# normco() doesn't strip, unlike the "(...)"/"| ..." forms it already handles), so the
# text-based fb_by3/fb_by2 lookup below silently misses an exact, unambiguous job_id
# match. Newer job_feedback.json entries increasingly carry an explicit "job_id" field
# (35/1510 as of this run) -- when present it is a direct, authoritative link to a
# jobs_seen_cache.json entry and must take precedence over any fuzzy company/title/
# location text match, exactly the way chosen_jid already does for repost-dedup.
fb_by_jobid = {}
for e in fb:
    jid = e.get("job_id")
    if not jid:
        continue
    existing = fb_by_jobid.get(jid)
    if existing is None or (
        e.get("status_override") == "skip" and existing.get("status_override") != "skip"
    ):
        fb_by_jobid[jid] = e

def lookup(d3, d2, k3, k2):
    return d3.get(k3) or d2.get(k2)

def app_status(a):
    if not a or not a.get("events"):
        return (None, None)
    ev = a["events"][-1]
    if ev.get("rejected_date"):
        return ("Rejected", ev["rejected_date"])
    if ev.get("applied_date"):
        return ("Applied", ev["applied_date"])
    return (None, None)

def latest_applied_rejected(a):
    """Return (latest_applied_date, latest_rejected_date) across all events."""
    ap, rj = None, None
    for ev in (a.get("events") or []):
        if ev.get("applied_date"):
            if ap is None or ev["applied_date"] > ap:
                ap = ev["applied_date"]
        if ev.get("rejected_date"):
            if rj is None or ev["rejected_date"] > rj:
                rj = ev["rejected_date"]
    return ap, rj

# ---------- STEP 2: backfill structured dates from feedback comments ----------
DATE_RE = re.compile(r'(applied|rejected)\s+(\d{2})/(\d{2})/(\d{4})', re.I)
backfills = []
apps_changed = False
for e in fb:
    comment = e.get("comment") or ""
    matches = DATE_RE.findall(comment)
    if not matches:
        continue
    k3 = key3(e.get("company"), e.get("title"), e.get("location") or "")
    k2 = key2(e.get("company"), e.get("title"))
    a = lookup(app_by3, app_by2, k3, k2)
    if not a:
        continue
    events_list = a.get("events") or []
    # BUGFIX (2026-11-16): previously always targeted events[-1], which silently
    # corrupted a LATER, unrelated event (e.g. a fresh re-application) whenever an
    # OLDER feedback comment for the same company+title still had an un-backfilled
    # date to contribute. Now: if the comment states an explicit applied date, find
    # the SPECIFIC event whose applied_date already matches it (the event this
    # comment is actually describing) before falling back to the last event.
    applied_in_comment = None
    for kind, dd, mm, yyyy in matches:
        if kind.lower() == "applied":
            applied_in_comment = f"{yyyy}-{mm}-{dd}"
            break
    ev = None
    if applied_in_comment:
        for cand in events_list:
            if cand.get("applied_date") == applied_in_comment:
                ev = cand
                break
    if ev is None:
        ev = events_list[-1] if events_list else None
    for kind, dd, mm, yyyy in matches:
        iso = f"{yyyy}-{mm}-{dd}"
        if kind.lower() == "applied" and ev is not None and not ev.get("applied_date"):
            ev["applied_date"] = iso
            apps_changed = True
            backfills.append(f"{a['company']} / {a['title']}: applied_date backfilled to {iso} from comment")
        if kind.lower() == "rejected" and ev is not None and not ev.get("rejected_date"):
            ev["rejected_date"] = iso
            apps_changed = True
            backfills.append(f"{a['company']} / {a['title']}: rejected_date backfilled to {iso} from comment")

if apps_changed:
    save("cache/applications_cache.json", apps_raw)

# ---------- Build master job list ----------
# Group seen_jobs by normalised key3 for repost dedup
groups = {}
for jid, j in seen.items():
    company = j.get("company")
    # Bravo Networks correction: prefer page-cache company name if present & different
    pc = page.get(jid)
    if pc and pc.get("company") and normco(pc["company"]) != normco(company):
        company = pc["company"]
    title = j.get("title")
    loc = j.get("location") or ""
    k3 = key3(company, title, loc)
    groups.setdefault(k3, []).append(jid)

def pick_repost(job_ids):
    """priority: open > most-recent first_seen among open; else most recent first_seen among closed"""
    def info(jid):
        j = seen[jid]
        pc = page.get(jid, {})
        is_open = pc.get("open", None)
        fs = j.get("first_seen", "")
        return (jid, is_open, fs)
    infos = [info(j) for j in job_ids]
    open_ones = [i for i in infos if i[1] is True]
    if open_ones:
        open_ones.sort(key=lambda x: x[2], reverse=True)
        return open_ones[0][0]
    # none confirmed open -> most recently first_seen overall (closed or unknown)
    infos.sort(key=lambda x: x[2], reverse=True)
    return infos[0][0]

master = []
anomalies = []

for k3, job_ids in groups.items():
    chosen_jid = pick_repost(job_ids)
    j = seen[chosen_jid]
    company = j.get("company")
    pc_chosen = page.get(chosen_jid)
    if pc_chosen and pc_chosen.get("company") and normco(pc_chosen["company"]) != normco(company):
        anomalies.append(f"job {chosen_jid}: seen-cache company '{company}' vs page-cache company '{pc_chosen['company']}' — using page-cache company '{pc_chosen['company']}' as authoritative")
        company = pc_chosen["company"]
    title = j.get("title")
    loc = j.get("location") or ""
    score = j.get("score")
    reasons = j.get("reasons", [])
    red_flags = j.get("red_flags", [])
    green_flags = j.get("green_flags", [])
    title_kw_excluded = j.get("title_keyword_excluded", False)
    pc = page.get(chosen_jid, {})
    is_open = pc.get("open")
    salary = pc.get("salary")
    applicants = pc.get("applicants")
    url = pc.get("url") or f"https://www.linkedin.com/jobs/view/{chosen_jid}/"

    fbe = fb_by_jobid.get(chosen_jid) or lookup(fb_by3, fb_by2, k3, key2(company, title))
    app_entry = lookup(app_by3, app_by2, k3, key2(company, title))
    if app_entry is None:
        # Fallback: some recruitment-agency postings carry an enriched title with a
        # trailing " at <end-client annotation>" suffix (e.g. "Partnership Director,
        # Europe at AI-Native MarTech") that applications_cache.json (which stores the
        # bare title) will never match. This is the same class of bug as the documented
        # MATCHING KEY BUG for enriched company names — an enriched display string must
        # never be the sole lookup key. Retry with the " at ..." suffix stripped.
        stripped_title = re.sub(r'\s+at\s+.+$', '', title, flags=re.IGNORECASE).strip()
        if stripped_title and stripped_title != title:
            k3_stripped = key3(company, stripped_title, loc)
            app_entry = lookup(app_by3, app_by2, k3_stripped, key2(company, stripped_title))
    if fbe is None:
        stripped_title = re.sub(r'\s+at\s+.+$', '', title, flags=re.IGNORECASE).strip()
        if stripped_title and stripped_title != title:
            k3_stripped = key3(company, stripped_title, loc)
            fbe = lookup(fb_by3, fb_by2, k3_stripped, key2(company, stripped_title))
    app_stat, app_date = app_status(app_entry)

    status_override = fbe.get("status_override") if fbe else None
    # REOPENED-JOB GUARD (added 2026-10-28, after Nebuly "Founding AE - UK" reopened
    # under a brand new job_id (4483885045) while the OLDER job_id (4476022382) for the
    # exact same normalised company+title+location still carries status_override
    # "closed" in inputs/job_feedback.json, dated 2026-10-24). pick_repost() above
    # already prefers the newer OPEN job_id as chosen_jid when one exists in the group
    # -- but the feedback lookup a few lines up is keyed on company+title+location only
    # (not job_id), so it still surfaces that now-stale "closed" override and would
    # wrongly stamp a (incorrect) Closed badge on a posting jobs_page_cache.json
    # confirms is open under this new ID. Per the REPORT-LEVEL DEDUP "prefer whichever
    # posting is open" priority rule, detect that mismatch and drop the stale override
    # for THIS master-list entry only (in memory -- inputs/job_feedback.json's old
    # entry is intentionally left untouched, it is a true historical fact about the
    # OLD posting) so the job falls through to its normal score-based section instead
    # of a bogus Excluded/Closed placement.
    if status_override == "closed" and is_open is True and fbe is not None:
        _fbe_jid_m = re.search(r"/view/(\d+)/?", fbe.get("url") or "")
        _fbe_jid = _fbe_jid_m.group(1) if _fbe_jid_m else None
        if _fbe_jid and _fbe_jid != chosen_jid:
            anomalies.append(
                f"job {chosen_jid} ({company} / {title}): stale 'closed' feedback entry "
                f"(job {_fbe_jid}, dated {fbe.get('date_added')}) ignored -- this posting "
                f"reopened under a new job_id and jobs_page_cache.json confirms it is open; "
                f"the old feedback entry is left unedited per the repost-dedup 'prefer open' rule"
            )
            status_override = None
            fbe = None

    other_jids = [x for x in job_ids if x != chosen_jid]

    master.append({
        "job_id": chosen_jid,
        "other_job_ids": other_jids,
        "company": company,
        "title": title,
        "location": loc,
        "score": score,
        "reasons": reasons,
        "red_flags": red_flags,
        "green_flags": green_flags,
        "title_keyword_excluded": title_kw_excluded,
        "open": is_open,
        "salary": salary,
        "applicants": applicants,
        "url": url,
        "status_override": status_override,
        "feedback": fbe,
        "app_status": app_stat,
        "app_date": app_date,
        "app_entry": app_entry,
        "k3": k3,
        "first_seen": j.get("first_seen"),
    })

# ---------- Direct-approach entries with no jobs_seen_cache match ----------
# A role found via direct outreach (InMail/CEO contact, etc.) rather than a LinkedIn
# alert never gets a cache/jobs_seen_cache.json entry, so it never enters the master
# list built above and is invisible to every section EXCEPT the Follow-up section's
# own special-cased direct-render block further down. Once such an entry's
# status_override is cleared (e.g. after being removed from active follow-up tracking
# because the application is already tracked in cache/applications_cache.json), it has
# no path into the report at all -- the row silently vanishes even though it is a real,
# resolved (Applied/Rejected) application. Mirror the master-list shape here for any
# feedback entry with status_override in (None, "closed") and a confirmed
# Applied/Rejected status, so it flows through the normal section_for() precedence
# (Applied/Rejected already outranks "closed" there) and renders in Already Applied.
_master_fb_ids = set(id(m["feedback"]) for m in master if m.get("feedback") is not None)
for e in fb:
    if id(e) in _master_fb_ids:
        continue
    so = e.get("status_override")
    if so not in (None, "closed"):
        continue
    k3e = key3(e.get("company"), e.get("title"), e.get("location") or "")
    k2e = key2(e.get("company"), e.get("title"))
    a_entry = lookup(app_by3, app_by2, k3e, k2e)
    astat, adate = app_status(a_entry)
    if astat not in ("Applied", "Rejected"):
        continue
    url = e.get("url") or ""
    m2 = re.search(r"/view/(\d+)/?", url)
    jid = m2.group(1) if m2 else f"direct-{normco(e.get('company'))}-{norm(e.get('title'))}"
    # SAME-JOB-ID-ALREADY-IN-SEEN-CACHE GUARD (added 2026-10-17, during MANDATORY
    # VERIFICATION check 3e pass): this block exists only for feedback entries whose
    # role has NO cache/jobs_seen_cache.json entry at all. If this entry's own url
    # resolves to a job_id that IS present in jobs_seen_cache.json, that posting was
    # already processed by the primary seen-cache-driven group loop above (as part of
    # some k3 group, possibly keyed on a different, real location than this entry's
    # own location field) and already has exactly one master-list row. Adding another
    # row here from this not-yet-"consumed" feedback entry (which happens whenever an
    # older, location-specific feedback entry for the same company+title was chosen as
    # that group's fbe instead of this one) would recreate the within-section/cross-
    # section duplicate-row bug MANDATORY VERIFICATION checks 3d/3e exist to catch —
    # found 2026-10-17: 21 same-day "closed" feedback entries (location left blank)
    # each duplicating an already-tracked role (e.g. Headout, Raylo, Anthropic,
    # Gradient Labs, TransferMate) under a second, blank-location k3.
    if jid in seen:
        continue
    master.append({
        "job_id": jid, "other_job_ids": [], "company": e.get("company"), "title": e.get("title"),
        "location": e.get("location") or "", "score": None, "reasons": [], "red_flags": [], "green_flags": [],
        "title_keyword_excluded": False, "open": None, "salary": None, "applicants": None, "url": url,
        "status_override": so, "feedback": e, "app_status": astat, "app_date": adate,
        "app_entry": a_entry, "k3": k3e, "first_seen": e.get("date_added"),
    })

# ---------- SKIP/CLOSED-WITH-NO-APPLICATION ENTRIES WITH NO SEEN-CACHE MATCH (found
# 2026-10-11 during MANDATORY VERIFICATION check 3a/check-1 pass) ----------
# The fallback block above only re-admits a feedback-only entry (no cache/jobs_seen_cache.json
# match) into the master list when it is Applied/Rejected -- it explicitly skips any entry
# whose status_override is "skip" outright, and drops a "closed" entry with no
# Applied/Rejected status too. Found 74 "skip" (NOGO) entries and several "closed"-with-no-
# application entries in inputs/job_feedback.json (mostly roles found via direct search/
# outreach, or old postings long since removed from LinkedIn, so they never got a
# cache/jobs_seen_cache.json row) that were consequently invisible in every report --
# a direct violation of MANDATORY VERIFICATION check 1 / 3a ("every status_override 'skip'
# entry appears in Excluded ONLY", "every status_override 'closed' entry with no Applied/
# Rejected status appears in Excluded"). Admit them here, score=None/open=None (unknown --
# never fabricated), routed through the normal section_for() precedence below exactly like
# every other master-list entry.
_master_fb_ids2 = set(id(m["feedback"]) for m in master if m.get("feedback") is not None)
_existing_master_k3s = set(m["k3"] for m in master)
for e in fb:
    if id(e) in _master_fb_ids2:
        continue
    so = e.get("status_override")
    if so not in ("skip", "closed"):
        continue
    k3e = key3(e.get("company"), e.get("title"), e.get("location") or "")
    # Guard against the "duplicate job_feedback.json entries for one already-reposted role"
    # case (e.g. 8x8/Cisco/VEED/Cast AI/EY roles that were reposted under a NEW job_id in
    # cache/jobs_seen_cache.json, each repost getting its own near-duplicate NOGO/closed
    # feedback entry "inherited" from the original): if this role's k3 already has a master
    # entry (from the primary jobs_seen_cache-driven loop above, which already picked ONE
    # representative job_id via pick_repost()), do NOT add a second, duplicate master row
    # for the sibling feedback entry — that would recreate exactly the within-section
    # duplicate-row bug MANDATORY VERIFICATION check 3e exists to catch. This block exists
    # only for feedback entries whose role has NO cache/jobs_seen_cache.json match at all.
    if k3e in _existing_master_k3s:
        continue
    k2e = key2(e.get("company"), e.get("title"))
    a_entry = lookup(app_by3, app_by2, k3e, k2e)
    astat, adate = app_status(a_entry)
    url = e.get("url") or ""
    m2 = re.search(r"/view/(\d+)/?", url)
    jid = m2.group(1) if m2 else f"direct-{normco(e.get('company'))}-{norm(e.get('title'))}"
    # SAME-JOB-ID-ALREADY-IN-SEEN-CACHE GUARD (added 2026-10-17) -- see matching
    # comment in the Applied/Rejected fallback block above for the full rationale.
    # The existing k3e-only guard above only catches an exact-k3 repeat; it misses
    # the case found 2026-10-17 where a same-day "closed" feedback entry was added
    # with location left blank for a role that already has a cache/jobs_seen_cache.json
    # entry (and therefore a master-list row) under its real, non-blank location.
    if jid in seen:
        continue
    master.append({
        "job_id": jid, "other_job_ids": [], "company": e.get("company"), "title": e.get("title"),
        "location": e.get("location") or "", "score": None, "reasons": [], "red_flags": [], "green_flags": [],
        "title_keyword_excluded": False, "open": None, "salary": None, "applicants": None, "url": url,
        "status_override": so, "feedback": e, "app_status": astat, "app_date": adate,
        "app_entry": a_entry, "k3": k3e, "first_seen": e.get("date_added"),
    })
    _existing_master_k3s.add(k3e)

# ---------- Sanity check: dispatch ledger of 95 visited today vs SKIP/RECHECK derivation ----------
# (best-effort re-derivation; report any job that should have been visited but wasn't)
# NOTE: this must run AFTER section placement below, so it's re-run there using the final
# m["section"] values (moved below the section-placement block).
visited_today_ids = {jid for jid, v in page.items() if v.get("checked_date") == TODAY}
not_visited_notes = []

# ---------- Section placement ----------
# BUG FIX (30/10/2026): section_for() had no case for status_override
# "failed_interview" -- it fell through the whole chain (skip/interview/follow-up/
# app_status/closed/title_keyword_excluded) all the way to the score>=75 check, so a
# scored job whose status flips from "interview" to "failed_interview" (rejected after
# interviewing) would wrongly land in High Priority or Other Roles instead of being
# excluded from the master-list sections (Failed Interviews itself renders separately,
# straight from inputs/job_feedback.json, independent of section_groups -- see
# `failed_entries` below -- so this bug produced a cross-section duplicate: the job
# appeared correctly in Failed Interviews AND incorrectly in High Priority/Other Roles).
# Caught live when Insider One / Europe Tech Partnership Director (score 78,
# job_id 4428108033) was marked failed_interview and immediately appeared in High
# Priority. Fixed by giving failed_interview its own dead-end bucket, mirroring how
# "interview" already routes to open_interviews.
def section_for(m):
    so = m["status_override"]
    if so == "skip":
        return "excluded_nogo"
    if so == "interview":
        return "open_interviews"
    if so == "failed_interview":
        return "excluded_failed_interview"
    if so == "follow-up":
        return "follow_up"
    if m["app_status"] in ("Applied", "Rejected"):
        return "already_applied"
    if so == "closed":
        return "excluded_closed"
    if m["title_keyword_excluded"]:
        return "excluded_titlekw"
    score = m["score"]
    if score is None:
        return "excluded_titlekw"  # shouldn't happen unless title_keyword_excluded missing flag
    if score >= 75:
        return "high_priority"
    is_partnership = any(w in (m["title"] or "").lower() for w in
                          ["partner", "alliance", "channel", "ecosystem", "gtm", "go-to-market"])
    if score >= OTHER_MIN and (is_partnership or score >= 50):
        return "other_roles"
    return "excluded_lowscore"

# ---------- Varonis "Channel Manager" (London) NOTE (resolved 2026-10-16) ----------
# The 2026-10-15 report carried a special-case hack here that nulled out a stale "closed"
# override on job_id 4478087980 because job_feedback.json only had an entry for the OLDER,
# now-closed job_id 4414915296 for this same company+title+location. That situation is now
# resolved: a dedicated status_override "skip" (NOGO) entry for job_id 4478087980, dated
# 2026-10-12, already exists in job_feedback.json, and the two duplicate entries for this
# role (the stale 2026-07-22 "closed" entry and the 2026-10-12 "skip" entry) were merged into
# one during this run's MANDATORY VERIFICATION 3e duplicate-feedback-entry pass (see
# inputs/job_feedback.json — the merged entry keeps status_override "skip", with the closed
# history folded into its comment). The fb_by3 precedence-aware tie-break (status "skip"
# always wins ties on a shared k3) already resolves this correctly without any hack, so the
# special-case override is removed.

for m in master:
    m["section"] = section_for(m)

# now that section is known, re-derive SKIP/RECHECK ledger for sanity checking
for m in master:
    jid = m["job_id"]
    if m["title_keyword_excluded"]:
        continue
    if m["status_override"] == "closed":
        continue
    pcentry = page.get(jid)
    if pcentry is None:
        if jid not in visited_today_ids:
            not_visited_notes.append(f"job {jid} ({m['company']} / {m['title']}) has no page-cache entry and was not visited this run")
        continue
    if pcentry.get("open") is False:
        continue
    if m["section"] in ("high_priority", "other_roles"):
        checked = pcentry.get("checked_date")
        if checked:
            try:
                cd = datetime.date.fromisoformat(checked)
                age = (TODAY_D - cd).days
            except Exception:
                age = 999
            if age > cfg.get("job_page_recheck_days", 7) and jid not in visited_today_ids:
                not_visited_notes.append(f"job {jid} ({m['company']} / {m['title']}) due for recheck (age {age}d) but not visited this run")

# ---------- MANDATORY VERIFICATION 1: NOGO/CLOSED HARD GATE ----------
gate_errors = []
for m in master:
    if m["status_override"] == "skip" and m["section"] not in ("excluded_nogo",):
        gate_errors.append(f"NOGO job {m['job_id']} placed in {m['section']} instead of Excluded")
    if m["status_override"] == "closed" and m["app_status"] not in ("Applied", "Rejected") and m["section"] != "excluded_closed":
        gate_errors.append(f"Closed job {m['job_id']} (no application) placed in {m['section']} instead of Excluded")

# ---------- Failed interview follow-up exclusion (rule a1) ----------
followups_active = []
fb_changed = False
for m in master:
    if m["section"] != "follow_up":
        continue
    a = m["app_entry"]
    if a:
        ap, rj = latest_applied_rejected(a)
        if rj and (not ap or ap <= rj):
            # rejected with no later reapplication -> should be removed from follow-up
            fbe = m["feedback"]
            if fbe and fbe.get("status_override") == "follow-up":
                fbe["status_override"] = None
                fb_changed = True
            m["section"] = "excluded_rejected_followup_cleanup"  # will re-route below
            continue
    followups_active.append(m)

# re-route any cleaned-up entries through normal section logic (excluding follow-up)
for m in master:
    if m["section"] == "excluded_rejected_followup_cleanup":
        so = m["status_override"]
        if m["app_status"] in ("Applied", "Rejected"):
            m["section"] = "already_applied"
        elif so == "closed":
            m["section"] = "excluded_closed"
        elif m["title_keyword_excluded"]:
            m["section"] = "excluded_titlekw"
        else:
            score = m["score"]
            if score is not None and score >= 75:
                m["section"] = "high_priority"
            else:
                is_partnership = any(w in (m["title"] or "").lower() for w in
                                      ["partner", "alliance", "channel", "ecosystem", "gtm", "go-to-market"])
                if score is not None and score >= OTHER_MIN and (is_partnership or score >= 50):
                    m["section"] = "other_roles"
                else:
                    m["section"] = "excluded_lowscore"

# NOTE: fb_changed may be further mutated later (see the Follow-up section below, which
# can also clear a status_override when a follow-up entry with no master match turns out
# to be rejected-with-no-reapplication) -- the actual save() call is deferred to just after
# that point, not here, so both mutation sites are captured in a single write.

# ---------- Excluded status subtype ----------
def excluded_status(m):
    sec = m["section"]
    if sec == "excluded_nogo":
        return "nogo", "⛔ NOGO"
    if sec == "excluded_closed":
        return "closed", "🔒 Closed"
    if sec == "excluded_titlekw":
        return "title_keyword", "❌ Excluded"
    if sec == "excluded_lowscore":
        return "low_score", "🔽 Low score"
    return None, None

# ---------- MANDATORY VERIFICATION 3d/3e: cross-section & within-section duplicates ----------
section_groups = {"high_priority": [], "other_roles": [], "already_applied": [],
                   "excluded_nogo": [], "excluded_closed": [], "excluded_titlekw": [],
                   "excluded_lowscore": [], "open_interviews": [], "follow_up": [],
                   "excluded_failed_interview": []}
for m in master:
    section_groups.setdefault(m["section"], []).append(m)

# cross-section: build sets of k3 per top-level bucket
bucket_map = {}
for name in ["high_priority", "other_roles", "already_applied", "open_interviews", "excluded_failed_interview"]:
    bucket_map[name] = set(m["k3"] for m in section_groups.get(name, []))
excluded_all = set()
for name in ["excluded_nogo", "excluded_closed", "excluded_titlekw", "excluded_lowscore"]:
    excluded_all |= set(m["k3"] for m in section_groups.get(name, []))
bucket_map["excluded"] = excluded_all

dup_errors = []
names = list(bucket_map.keys())
for i in range(len(names)):
    for j2 in range(i + 1, len(names)):
        overlap = bucket_map[names[i]] & bucket_map[names[j2]]
        if overlap:
            dup_errors.append(f"Overlap between {names[i]} and {names[j2]}: {overlap}")

within_dup_errors = []
for name, items in section_groups.items():
    seenk = {}
    for m in items:
        seenk.setdefault(m["k3"], []).append(m["job_id"])
    for k, ids in seenk.items():
        if len(ids) > 1:
            within_dup_errors.append(f"{name}: duplicate key {k} -> job_ids {ids}")

# ---------- HEADER COUNTERS ----------
def apps_count(entry_list):
    return sum(1 for a in entry_list if any(ev.get("applied_date") or ev.get("rejected_date") for ev in a.get("events", [])))

def rejections_count(entry_list):
    return sum(1 for a in entry_list if any(ev.get("rejected_date") for ev in a.get("events", [])))

applications_ct = apps_count(apps) + arc.get("archived_count", 0) * 0  # archived_count isn't "has applied" per se
# Correct formula per spec: APPLICATIONS = count(applications_cache entries w/ applied_date or rejected_date) + archived_count
applications_ct = apps_count(apps) + arc.get("archived_count", 0)
rejections_ct = rejections_count(apps) + arc.get("archived_rejected", 0)
pending_ct = applications_ct - rejections_ct

interviews_ct = sum(1 for e in fb if e.get("status_override") == "interview")
failed_interviews_ct = sum(1 for e in fb if e.get("status_override") == "failed_interview")
followups_ct = sum(1 for e in fb if e.get("status_override") == "follow-up")
# after cleanup, followups_ct should reflect fb after backfill/cleanup
followups_ct = sum(1 for e in fb if e.get("status_override") == "follow-up")

high_priority_rows = section_groups.get("high_priority", [])
high_priority_ct = len(high_priority_rows)

closed_ct = len(section_groups.get("excluded_closed", []))

# jobs_found_ct is computed LATER, right before stats_html, from the actual rendered
# section lists/cards (not from section_groups alone) -- open_interviews and follow_up
# render from the FULL inputs/job_feedback.json entry set (including feedback-only
# entries with no cache/jobs_seen_cache.json match), which is a strict superset of
# section_groups["open_interviews"]/["follow_up"] (master-list-only). Computing this
# counter from section_groups alone silently undercounts Jobs Found by exactly the
# number of such unmatched interview/follow-up entries.

# ---------- Interviews Timeline (Lane view SVG) ----------
interview_entries = [e for e in fb if e.get("status_override") == "interview"]

def parse_d(s):
    return datetime.date.fromisoformat(s)

lanes = []
for e in interview_entries:
    ivs = e.get("interviews") or []
    dated = sorted(ivs, key=lambda x: x["date"])
    lanes.append({"entry": e, "dated": dated})

dated_lanes = [l for l in lanes if l["dated"]]
undated_lanes = [l for l in lanes if not l["dated"]]
dated_lanes.sort(key=lambda l: l["dated"][0]["date"])
ordered_lanes = dated_lanes + undated_lanes

all_dates = [TODAY_D]
for l in lanes:
    for p in l["dated"]:
        all_dates.append(parse_d(p["date"]))
min_date = min(all_dates)
max_date = max(all_dates)
span_days = (max_date - min_date).days

laneHeight = 58
topMargin = 30
bottomMargin = 10
n = len(ordered_lanes)
H = topMargin + n * laneHeight + bottomMargin

def x_for(d):
    if span_days == 0:
        return 550.0
    return 140 + (d - min_date).days / span_days * (960 - 140)

def trunc(s, n):
    s = s or ""
    return s if len(s) <= n else s[:n - 1] + "…"

def esc(s):
    return html.escape(str(s) if s is not None else "", quote=True)

guide_lines = []
company_labels = []
connector_lines = []
dots = []
dot_labels = []
label_candidates = []  # (lx, ly_pref, ly_alt, text, anchor) — resolved after loop
undated_texts = []

for i, l in enumerate(ordered_lanes):
    e = l["entry"]
    yc = topMargin + i * laneHeight + laneHeight / 2
    guide_lines.append(f'<line x1="140" y1="{yc}" x2="960" y2="{yc}" stroke="#1e3a5f" stroke-width="1.5"/>')
    company_labels.append(f'<text x="10" y="{yc - 3}" font-size="12" font-weight="700" fill="#e6f1ff">{esc(trunc(e.get("company"), 20))}</text>')
    company_labels.append(f'<text x="10" y="{yc + 10}" font-size="9" fill="#8892b0">{esc(trunc(e.get("title"), 26))}</text>')

    pts = l["dated"]
    if not pts:
        undated_texts.append(f'<text x="550" y="{yc + 4}" text-anchor="middle" font-size="11" fill="#8892b0" font-style="italic">Undated</text>')
        continue

    xs = [x_for(parse_d(p["date"])) for p in pts]
    if len(pts) > 1:
        connector_lines.append(f'<line x1="{xs[0]:.1f}" y1="{yc}" x2="{xs[-1]:.1f}" y2="{yc}" stroke="#8892b0" stroke-width="3" opacity="0.5"/>')

    for idx, (p, x) in enumerate(zip(pts, xs)):
        d = parse_d(p["date"])
        if d < TODAY_D:
            fill, stroke = "#6b3d12", "#d97706"
            label_fill = "#d97706"
        elif d == TODAY_D:
            fill, stroke = "#64ffda", "#0a1628"
            label_fill = "#64ffda"
        else:
            fill, stroke = "#1f4a34", "#22c55e"
            label_fill = "#22c55e"
        dots.append(f'<circle cx="{x:.1f}" cy="{yc}" r="6" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')

        stage = p.get("stage")
        label_text = d.strftime("%d/%m/%y") + (f" · {esc(stage)}" if stage else "")  # dd/mm/yy per user request 06/11/2026
        show_label = False
        anchor, lx, ly_pref, ly_alt = "start", x + 10, yc + 14, yc - 14
        if len(pts) == 1:
            show_label = True
            if x > 900:
                anchor, lx, ly_pref, ly_alt = "end", x - 2, yc + 14, yc - 14
            else:
                anchor, lx, ly_pref, ly_alt = "start", x + 10, yc + 14, yc - 14
        elif idx == 0 or idx == len(pts) - 1:
            show_label = True
            if x > 900:
                anchor, lx, ly_pref, ly_alt = "end", x - 2, yc - 14, yc + 14
            elif idx == 0:
                anchor, lx, ly_pref, ly_alt = "middle", x, yc + 18, yc - 14
            else:
                anchor, lx, ly_pref, ly_alt = "middle", x, yc - 14, yc + 18
        if show_label:
            label_candidates.append((lx, ly_pref, ly_alt, label_text, anchor, yc, label_fill))

# --- Resolve label collisions (y clamped to own lane) ---
_CHAR_W = 5.8   # px per char at font-size 10
_LBL_H  = 11    # label height px
_PAD    = 2

def _lbl_box(lx, ly, text, anchor):
    w = len(text) * _CHAR_W
    if anchor == "end":
        return (lx - w - _PAD, ly - _LBL_H, lx + _PAD, ly + _PAD)
    elif anchor == "middle":
        return (lx - w / 2 - _PAD, ly - _LBL_H, lx + w / 2 + _PAD, ly + _PAD)
    else:
        return (lx - _PAD, ly - _LBL_H, lx + w + _PAD, ly + _PAD)

def _overlaps(a, b):
    return not (a[2] < b[0] or a[0] > b[2] or a[3] < b[1] or a[1] > b[3])

_placed = []
for (_lx, _ly_p, _ly_a, _txt, _anc, _yc, _fill) in label_candidates:
    # Candidate y positions — all clamped to stay within this lane's vertical bounds
    _y_lo = _yc - laneHeight / 2 + 2   # top of lane
    _y_hi = _yc + laneHeight / 2 - 2   # bottom of lane
    _candidates_ly = [ly for ly in [_ly_p, _ly_a, _ly_p - 11, _ly_a + 11]
                      if _y_lo <= ly <= _y_hi]
    if not _candidates_ly:
        _candidates_ly = [_ly_p]  # fallback: accept preferred even if out of bounds
    _placed_ok = False
    for _try_ly in _candidates_ly:
        _box = _lbl_box(_lx, _try_ly, _txt, _anc)
        if not any(_overlaps(_box, _pb) for _pb in _placed):
            _placed.append(_box)
            dot_labels.append(f'<text x="{_lx:.1f}" y="{_try_ly}" text-anchor="{_anc}" font-size="10" fill="{_fill}">{_txt}</text>')
            _placed_ok = True
            break
    if not _placed_ok:
        _fallback_ly = _candidates_ly[0]
        dot_labels.append(f'<text x="{_lx:.1f}" y="{_fallback_ly}" text-anchor="{_anc}" font-size="10" fill="{_fill}">{_txt}</text>')
        _placed.append(_lbl_box(_lx, _fallback_ly, _txt, _anc))

x_today = x_for(TODAY_D)
today_marker = (
    f'<line x1="{x_today:.1f}" y1="{topMargin - 8}" x2="{x_today:.1f}" y2="{topMargin + n * laneHeight + 2}" '
    f'stroke="#64ffda" stroke-width="2" stroke-dasharray="4,3"/>'
    f'<text x="{x_today:.1f}" y="{topMargin - 14}" text-anchor="middle" font-size="11" font-weight="700" fill="#64ffda">Today</text>'
)

svg_parts = []
svg_parts.extend(guide_lines)
svg_parts.extend(connector_lines)
svg_parts.append(today_marker)
svg_parts.extend(dots)
svg_parts.extend(dot_labels)
svg_parts.extend(undated_texts)
svg_parts.extend(company_labels)

timeline_svg = f'<svg viewBox="0 0 1000 {H}" style="width:100%;height:{H}px;" xmlns="http://www.w3.org/2000/svg">' + "".join(svg_parts) + "</svg>"

# ---------- Next Steps card ----------
next_step_entries = []
for e in fb:
    if e.get("status_override") in ("interview", "follow-up", "failed_interview") and (e.get("next_step") or "").strip():
        next_step_entries.append(e)

def nsd_key(e):
    d = e.get("next_step_due_date")
    return (0, d) if d else (1, "")

next_step_entries_dated = [e for e in next_step_entries if e.get("next_step_due_date")]
next_step_entries_undated = [e for e in next_step_entries if not e.get("next_step_due_date")]
next_step_entries_dated.sort(key=lambda e: e["next_step_due_date"])
next_step_sorted = next_step_entries_dated + next_step_entries_undated

# current calendar week (Monday-Sunday) containing the report generation date
_week_start = TODAY_D - datetime.timedelta(days=TODAY_D.weekday())
_week_end = _week_start + datetime.timedelta(days=6)

ns_rows = []
if not next_step_sorted:
    ns_rows.append('<tr><td colspan="4" style="color:#8892b0;font-style:italic;">No next steps recorded yet.</td></tr>')
else:
    for e in next_step_sorted:
        due_raw = e.get("next_step_due_date")
        outside_week = True
        if due_raw:
            try:
                dd = parse_d(due_raw)
                due = dd.strftime("%d-%m-%Y")
                outside_week = not (_week_start <= dd <= _week_end)
            except Exception:
                due = due_raw
        else:
            due = "—"
        tr_cls = ' class="due-outside-week"' if outside_week else ''
        _u = (e.get("url") or "").strip()
        _t = esc(e.get("title"))
        title_cell = f'<a href="{esc(_u)}" target="_blank">{_t}</a>' if _u else _t
        ns_rows.append(f'<tr{tr_cls}><td>{esc(due)}</td><td>{esc(e.get("company"))}</td><td>{title_cell}</td><td>{esc(e.get("next_step"))}</td></tr>')

next_steps_table = (
    '<table class="data-table nextstep-table"><colgroup><col style="width:100px">'
    '<col style="width:15%"><col style="width:30%"><col></colgroup>'
    '<tr><th>Due</th><th>Company</th><th>Title</th><th>Next Step</th></tr>'
    + "".join(ns_rows) + '</table>'
)

top_priority_html = f'''<details class="section-details"{' open' if SECT_DEFAULTS.get('next_steps','open')=='open' else ''}>
<summary>🔝 Top Priority{'' if SECT_DEFAULTS.get('next_steps','open')=='open' else ' (click to expand)'}</summary>
<div class="next-steps-grid">
<div class="timeline-card"><div class="next-steps-card-title" style="display:flex;align-items:center;justify-content:space-between;">Interviews Timeline<button class="timeline-toggle-btn" onclick="toggleTimeline(this)" title="Maximize timeline">&#10529;</button></div><div class="timeline-body">{timeline_svg}</div></div>
<div class="nextstep-card"><div class="next-steps-card-title">Next Steps</div>{next_steps_table}</div>
</div>
</details>'''

# ---------- Open Interviews cards ----------
def round_num(s):
    m = re.match(r'(\d+)', s or "")
    return int(m.group(1)) if m else -1

oi_entries = list(interview_entries)
def oi_score(e):
    k3 = key3(e.get("company"), e.get("title"), e.get("location") or "")
    k2 = key2(e.get("company"), e.get("title"))
    m = None
    for mm in master:
        if mm["k3"] == k3:
            m = mm
            break
    return m["score"] if m and m.get("score") is not None else -1

oi_entries.sort(key=lambda e: (-round_num(e.get("interview_round")) if round_num(e.get("interview_round")) >= 0 else 1, -oi_score(e)))
# fix: entries with no round sort LAST -> use tuple (has_round flag, -round, -score)
def oi_sort_key(e):
    rn = round_num(e.get("interview_round"))
    has_round = 0 if rn >= 0 else 1
    return (has_round, -rn if rn >= 0 else 0, -oi_score(e))
oi_entries.sort(key=oi_sort_key)

oi_cards = []
for e in oi_entries:
    round_span = f'<span class="round">{esc(e.get("interview_round"))}</span>' if (e.get("interview_round") or "").strip() else ""
    link = ""
    if (e.get("url") or "").strip():
        link = f'<a class="btn" href="{esc(e["url"])}" target="_blank">View Job →</a>'
    oi_cards.append(f'''<div class="interview-card">
<div class="card-header-row"><span class="company">{esc(e.get("company"))}</span>{round_span}</div>
<div class="title">{esc(e.get("title"))}</div>
<div class="comment">{esc(e.get("comment"))}</div>
{link}
</div>''')

open_interviews_open = SECT_DEFAULTS.get("open_interviews", "open") == "open"
open_interviews_html = f'''<details class="section-details"{' open' if open_interviews_open else ''}>
<summary>🎯 Open Interviews{'' if open_interviews_open else ' (click to expand)'}</summary>
<div class="interview-cards">{"".join(oi_cards) if oi_cards else '<div style="color:#8892b0;font-style:italic;">No open interviews.</div>'}</div>
</details>'''

# ---------- Failed Interviews ----------
failed_entries = [e for e in fb if e.get("status_override") == "failed_interview"]
failed_entries.sort(key=lambda e: e.get("date_added") or "", reverse=True)
fi_rows = []
for e in failed_entries:
    _da = e.get("date_added") or ""
    date_disp = parse_d(_da).strftime("%d/%m/%y") if _da else ""  # dd/mm/yy per user request 06/11/2026
    title_cell = f'<a href="{esc(e["url"])}" target="_blank">{esc(e.get("title"))}</a>' if (e.get("url") or "").strip() else esc(e.get("title"))
    fi_rows.append(f'<tr><td>{esc(date_disp)}</td><td>{title_cell}</td><td class="company-name">{esc(e.get("company"))}</td><td>{esc(e.get("comment"))}</td></tr>')

fi_open = SECT_DEFAULTS.get("failed_interviews", "collapsed") == "open"
failed_html = f'''<details class="failed-details"{' open' if fi_open else ''}>
<summary>💔 Failed Interviews{'' if fi_open else ' (click to expand)'}</summary>
<div class="failed-wrap"><table class="failed-table">
<tr><th>Date</th><th>Title</th><th>Company</th><th>Comment</th></tr>
{"".join(fi_rows) if fi_rows else '<tr><td colspan="4" style="color:#8892b0;font-style:italic;">No failed interviews recorded.</td></tr>'}
</table></div>
</details>'''

# ---------- Follow-up ----------
def contacts_cell(e):
    contacts = e.get("L1_contacts") or []
    n_c = len(contacts)
    if n_c == 0:
        url = e.get("L1_contacts_url") or ""
        if url and n_c == 0:
            return "—"
        return "—"
    if 1 <= n_c <= 3:
        return ", ".join(f'<a href="{esc(c["url"])}" target="_blank">{esc(c["name"])}</a>' for c in contacts)
    return f'<a href="{esc(e.get("L1_contacts_url") or "")}" target="_blank">{n_c} contacts</a>'

# Render EVERY status_override=="follow-up" feedback entry, not only ones that matched a
# master (seen-cache) job -- a follow-up role found via direct search/outreach rather than
# a LinkedIn alert (e.g. Telnyx / Head of Partner Sales, EMEA) has no cache/jobs_seen_cache.json
# entry and therefore no master row, but the FOLLOWUPS header counter counts ALL such feedback
# entries (per spec step 9 "count of jobs with status_override follow-up") -- relying on
# followups_active alone would silently drop these from the rendered table while the header
# counter still counted them, exactly the kind of header/table mismatch the reconciliation
# pass exists to catch.
fu_render_list = []
_matched_fb_ids = set()
for m in followups_active:
    fu_render_list.append({"feedback": m["feedback"], "app_date": m["app_date"]})
    _matched_fb_ids.add(id(m["feedback"]))
for e in fb:
    if e.get("status_override") != "follow-up":
        continue
    if id(e) in _matched_fb_ids:
        continue
    k3e = key3(e.get("company"), e.get("title"), e.get("location") or "")
    k2e = key2(e.get("company"), e.get("title"))
    a_entry = lookup(app_by3, app_by2, k3e, k2e)
    ap, rj = latest_applied_rejected(a_entry) if a_entry else (None, None)
    if rj and (not ap or ap <= rj):
        if e.get("status_override") == "follow-up":
            e["status_override"] = None
            fb_changed = True
        continue
    _, _app_date = app_status(a_entry) if a_entry else (None, None)
    fu_render_list.append({"feedback": e, "app_date": _app_date})

if fb_changed:
    save("inputs/job_feedback.json", fb)

fu_render_list.sort(key=lambda r: (r["app_date"] or ""), reverse=True)
fu_rows = []
for r in fu_render_list:
    e = r["feedback"]
    applied_date = r["app_date"]
    applied_disp = "—"
    if applied_date:
        try:
            applied_disp = parse_d(applied_date).strftime("%d-%m-%Y")
        except Exception:
            applied_disp = applied_date
    title_cell = f'<a href="{esc(e["url"])}" target="_blank">{esc(e.get("title"))}</a>' if (e.get("url") or "").strip() else esc(e.get("title"))
    hm = ""
    if (e.get("hiring_manager_name") or "").strip():
        if (e.get("hiring_manager_linkedin") or "").strip():
            hm = f'<a href="{esc(e["hiring_manager_linkedin"])}" target="_blank">{esc(e["hiring_manager_name"])}</a>'
        else:
            hm = esc(e["hiring_manager_name"])
    else:
        hm = "—"
    fu_rows.append(f'<tr><td>{applied_disp}</td><td class="company-name">{esc(e.get("company"))}</td>'
                   f'<td>{title_cell}</td><td>{esc(e.get("comment"))}</td><td>{hm}</td><td>{contacts_cell(e)}</td></tr>')

fu_open = SECT_DEFAULTS.get("follow_up", "open") == "open"
fu_sort_key = FOLLOWUP_SORT_DEFAULT.get("key", "applied")
fu_sort_dir = FOLLOWUP_SORT_DEFAULT.get("direction", "desc")
fu_btn_applied_cls = "sort-btn"
fu_btn_company_cls = "sort-btn"
fu_arrow = " ▾" if fu_sort_dir == "desc" else " ▴"
if fu_sort_key == "applied":
    fu_btn_applied_cls = "sort-btn active"
    fu_applied_label = f"Applied{fu_arrow}"
    fu_company_label = "Company"
else:
    fu_btn_company_cls = "sort-btn active"
    fu_company_label = f"Company{fu_arrow}"
    fu_applied_label = "Applied"

followup_html = f'''<details class="section-details"{' open' if fu_open else ''}>
<summary>📌 Follow-up{'' if fu_open else ' (click to expand)'}</summary>
<div class="excl-filters" style="margin-top:-4px;">
<span style="color:#8892b0;font-size:0.85em;margin-right:6px;">Sort by:</span>
<button type="button" class="{fu_btn_applied_cls}" data-sort-key="applied" onclick="sortFollowupTable(\'applied\', this)">{fu_applied_label}</button>
<button type="button" class="{fu_btn_company_cls}" data-sort-key="company" onclick="sortFollowupTable(\'company\', this)">{fu_company_label}</button>
</div>
<div class="followup-wrap"><table class="followup-table" id="followup-table">
<tr><th>Applied</th><th>Company</th><th>Job Title</th><th>Comment</th><th>Hiring Team</th><th>L1 Contacts</th></tr>
{"".join(fu_rows) if fu_rows else '<tr><td colspan="6" style="color:#8892b0;font-style:italic;">No active follow-ups.</td></tr>'}
</table></div>
</details>'''

# ---------- High Priority ----------
def strip_leading_emoji(s):
    return re.sub(r'^[⚠✅⛔️\s]+', '', s or "").strip()

def flags_html(m):
    parts = []
    for r in m.get("red_flags") or []:
        parts.append(f'<span class="flag flag-red">⚠ {esc(strip_leading_emoji(r))}</span>')
    for g in m.get("green_flags") or []:
        parts.append(f'<span class="flag flag-green">✅ {esc(strip_leading_emoji(g))}</span>')
    return "".join(parts)

hp_list = sorted(section_groups.get("high_priority", []), key=lambda m: -(m["score"] or 0))
hp_cards = []
for m in hp_list:
    salary_line = f'<div class="salary-line">{esc(m["salary"])}</div>' if m.get("salary") else ""
    onhold_line = '<div class="status-onhold-line">⏸ On Hold</div>' if m.get("status_override") == "on_hold" else ""
    reasons_html = "".join(f'<li>{esc(r)}</li>' for r in m.get("reasons") or [])
    btn_cls = "btn"
    if m["app_status"] == "Applied":
        btn_cls = "btn btn-applied"
    elif m["app_status"] == "Rejected":
        btn_cls = "btn btn-rejected"
    _co = esc(m['company']); _ti = esc(m['title']); _lo = esc(m['location'])
    action_bar = (
        '<div class="card-action-bar">'
        f'<select class="feedback-select" data-company="{_co}" data-title="{_ti}" data-location="{_lo}" onchange="hpFeedback(this)">'
        '<option value="">\u2014 Feedback \u2014</option>'
        '<option value="NOGO">NOGO</option>'
        '<option value="Applied">Applied</option>'
        '<option value="Closed">Closed</option>'
        '</select>'
        '<div class="feedback-prompt"><span class="feedback-text"></span><span class="copy-status"></span></div>'
        '</div>'
    )
    hp_cards.append(f'''<div class="hp-card">
<div class="score-badge">{m["score"]}</div>
<div class="company">{esc(m["company"])}</div>
<div class="title">{esc(m["title"])}</div>
<div class="location">{esc(m["location"])}</div>
{salary_line}
{onhold_line}
<ul class="reasons">{reasons_html}</ul>
<div class="flags">{flags_html(m)}</div>
<a class="{btn_cls}" href="{esc(m["url"])}" target="_blank">View Job →</a>
{action_bar}
</div>''')

hp_open = SECT_DEFAULTS.get("high_priority", "open") == "open"
high_priority_html = f'''<details class="section-details"{' open' if hp_open else ''}>
<summary>⭐ High Priority{'' if hp_open else ' (click to expand)'}</summary>
<div class="hp-cards">{"".join(hp_cards) if hp_cards else '<div style="color:#8892b0;font-style:italic;">No high priority roles.</div>'}</div>
</details>'''

# ---------- Other Roles ----------
# ON HOLD BADGE (html_spec.md v3) -- status_override "on_hold" is purely an additive
# badge, never a section-placement signal (see section_for() -- it has no "on_hold"
# case and must never get one). Appended wherever a status cell is rendered.
def on_hold_badge(m):
    if m.get("status_override") == "on_hold":
        return '<span class="status-onhold">⏸ On Hold</span>'
    return ""

def status_text(m):
    badge = on_hold_badge(m)
    if m["app_status"] == "Applied":
        _app_d = parse_d(m["app_date"])
        _age = (TODAY_D - _app_d).days
        _age_str = f"<br><span style='font-size:0.8em;color:#8892b0;'>({_age} day{'s' if _age != 1 else ''} ago)</span>"
        base = f'<span class="status-applied">Applied {_app_d.strftime("%d-%m-%Y")}{_age_str}</span>'
        return base + (" " + badge if badge else "")
    if m["app_status"] == "Rejected":
        _rej_date = parse_d(m["app_date"])
        _ap_date, _ = latest_applied_rejected(m.get("app_entry"))
        _days_str = ""
        if _ap_date:
            _days = (_rej_date - parse_d(_ap_date)).days
            if _days >= 0:
                _days_str = f"<br><span style='font-size:0.8em;color:#8892b0;'>(after {_days} day{'s' if _days != 1 else ''})</span>"
        base = f'<span class="status-rejected">Rejected {_rej_date.strftime("%d-%m-%Y")}{_days_str}</span>'
        return base + (" " + badge if badge else "")
    return badge if badge else "—"

def notes_html(m):
    return flags_html(m)

or_list = sorted(section_groups.get("other_roles", []), key=lambda m: -(m["score"] or 0))
or_rows = []
for m in or_list:
    or_title_cell = f'<a href="{esc(m["url"])}" target="_blank">{esc(m["title"])}</a>' if (m.get("url") or "").strip() else esc(m["title"])
    _or_co = esc(m['company']); _or_ti = esc(m['title']); _or_lo = esc(m['location'])
    _or_dropdown = (
        '<div class="card-action-bar or-action-bar">'
        f'<select class="feedback-select" data-company="{_or_co}" data-title="{_or_ti}" data-location="{_or_lo}" onchange="hpFeedback(this)">'
        '<option value="">\u2014 Feedback \u2014</option>'
        '<option value="NOGO">NOGO</option>'
        '<option value="Applied">Applied</option>'
        '<option value="Closed">Closed</option>'
        '</select>'
        '<div class="feedback-prompt"><span class="feedback-text"></span><span class="copy-status"></span></div>'
        '</div>'
    )
    or_rows.append(f'<tr><td>{m["score"]}</td><td class="company-name">{esc(m["company"])}</td><td>{or_title_cell}</td>'
                    f'<td>{esc(m["location"])}</td><td>{esc(m["salary"]) if m["salary"] else ""}</td>'
                    f'<td>{status_text(m)}{_or_dropdown}</td><td>{notes_html(m)}</td></tr>')

or_sort_key = OTHER_SORT_DEFAULT.get("key", "score")
or_sort_dir = OTHER_SORT_DEFAULT.get("direction", "desc")
or_arrow = " ▾" if or_sort_dir == "desc" else " ▴"
if or_sort_key == "score":
    or_score_label, or_score_cls = f"Score{or_arrow}", "sort-btn active"
    or_company_label, or_company_cls = "Company", "sort-btn"
else:
    or_score_label, or_score_cls = "Score", "sort-btn"
    or_company_label, or_company_cls = f"Company{or_arrow}", "sort-btn active"

or_open = SECT_DEFAULTS.get("other_roles", "open") == "open"
other_roles_html = f'''<details class="section-details"{' open' if or_open else ''}>
<summary>📋 Other Roles{'' if or_open else ' (click to expand)'}</summary>
<div class="excl-filters" style="margin-top:-4px;">
<span style="color:#8892b0;font-size:0.85em;margin-right:6px;">Sort by:</span>
<button type="button" class="{or_score_cls}" data-sort-key="score" onclick="sortOtherRolesTable(\'score\', this)">{or_score_label}</button>
<button type="button" class="{or_company_cls}" data-sort-key="company" onclick="sortOtherRolesTable(\'company\', this)">{or_company_label}</button>
</div>
<div class="table-wrap"><table class="data-table roles-table" id="other-roles-table">
<tr><th>Score</th><th>Company</th><th>Title</th><th>Location</th><th>Salary</th><th>Status</th><th>Notes</th></tr>
{"".join(or_rows) if or_rows else '<tr><td colspan="7" style="color:#8892b0;font-style:italic;">No other roles.</td></tr>'}
</table></div>
</details>'''

# ---------- Already Applied ----------
_aa_cutoff = TODAY_D - datetime.timedelta(days=90)
aa_list = [m for m in section_groups.get('already_applied', [])
           if not m.get('app_date')
           or datetime.date.fromisoformat(m['app_date']) >= _aa_cutoff]
aa_list = sorted(aa_list, key=lambda m: -(m['score'] or 0))
aa_rows = []
for m in aa_list:
    notes = flags_html(m)
    if m["status_override"] == "closed":
        note_extra = "No longer accepting applications."
        notes = (notes + " " if notes else "") + f'<em>{esc(note_extra)}</em>'
    app_status_attr = "applied" if m["app_status"] == "Applied" else "rejected"
    aa_title_cell = f'<a href="{esc(m["url"])}" target="_blank">{esc(m["title"])}</a>' if (m.get("url") or "").strip() else esc(m["title"])
    _aa_date = m['app_date'] or ""
    aa_rows.append(f'<tr data-app-status="{app_status_attr}" data-app-date="{_aa_date}"><td>{m["score"] if m["score"] is not None else ""}</td>'
                    f'<td class="company-name">{esc(m["company"])}</td><td>{aa_title_cell}</td>'
                    f'<td>{esc(m["location"])}</td><td>{esc(m["salary"]) if m["salary"] else ""}</td>'
                    f'<td>{status_text(m)}</td><td>{notes}</td></tr>')

aa_sort_key = APPLIED_SORT_DEFAULT.get("key", "date")
aa_sort_dir = APPLIED_SORT_DEFAULT.get("direction", "desc")
aa_arrow = " ▾" if aa_sort_dir == "desc" else " ▴"
aa_score_cls = aa_company_cls = aa_date_cls = "sort-btn"
aa_score_label, aa_company_label, aa_date_label = "Score", "Company", "Status Date"
if aa_sort_key == "score":
    aa_score_cls = "sort-btn active"; aa_score_label = f"Score{aa_arrow}"
elif aa_sort_key == "company":
    aa_company_cls = "sort-btn active"; aa_company_label = f"Company{aa_arrow}"
else:
    aa_date_cls = "sort-btn active"; aa_date_label = f"Status Date{aa_arrow}"

# apply default sort order to rows written into HTML
if aa_sort_key == "score":
    aa_list_sorted = sorted(aa_list, key=lambda m: (m["score"] or 0), reverse=(aa_sort_dir == "desc"))
elif aa_sort_key == "company":
    aa_list_sorted = sorted(aa_list, key=lambda m: (m["company"] or "").lower(), reverse=(aa_sort_dir == "desc"))
else:
    aa_list_sorted = sorted(aa_list, key=lambda m: m["app_date"] or "", reverse=(aa_sort_dir == "desc"))

aa_rows = []
for m in aa_list_sorted:
    notes = flags_html(m)
    if m["status_override"] == "closed":
        note_extra = "No longer accepting applications."
        notes = (notes + " " if notes else "") + f'<em>{esc(note_extra)}</em>'
    app_status_attr = "applied" if m["app_status"] == "Applied" else "rejected"
    chk_applied = " checked" if APPLIED_DEFAULTS.get("applied", True) else ""
    chk_rejected = " checked" if APPLIED_DEFAULTS.get("rejected", True) else ""
    aa_title_cell = f'<a href="{esc(m["url"])}" target="_blank">{esc(m["title"])}</a>' if (m.get("url") or "").strip() else esc(m["title"])
    _aa_date = m['app_date'] or ""
    aa_rows.append(f'<tr data-app-status="{app_status_attr}" data-app-date="{_aa_date}"><td>{m["score"] if m["score"] is not None else ""}</td>'
                    f'<td class="company-name">{esc(m["company"])}</td><td>{aa_title_cell}</td>'
                    f'<td>{esc(m["location"])}</td><td>{esc(m["salary"]) if m["salary"] else ""}</td>'
                    f'<td>{status_text(m)}</td><td>{notes}</td></tr>')

aa_open = SECT_DEFAULTS.get("already_applied", "collapsed") == "open"
already_applied_html = f'''<details class="section-details"{' open' if aa_open else ''}>
<summary>📂 Already Applied{'' if aa_open else ' (click to expand)'}</summary>
<div class="excl-filters">
<label><input type="checkbox" class="app-toggle" data-app-status="applied"{' checked' if APPLIED_DEFAULTS.get("applied", True) else ''}> 🟠 Applied</label>
<label><input type="checkbox" class="app-toggle" data-app-status="rejected"{' checked' if APPLIED_DEFAULTS.get("rejected", True) else ''}> 🔴 Rejected</label>
</div>
<div class="excl-filters" style="margin-top:-4px;">
<span style="color:#8892b0;font-size:0.85em;margin-right:6px;">Sort by:</span>
<button type="button" class="{aa_score_cls}" data-sort-key="score" onclick="sortAppliedTable(\'score\', this)">{aa_score_label}</button>
<button type="button" class="{aa_company_cls}" data-sort-key="company" onclick="sortAppliedTable(\'company\', this)">{aa_company_label}</button>
<button type="button" class="{aa_date_cls}" data-sort-key="date" onclick="sortAppliedTable(\'date\', this)">{aa_date_label}</button>
<span class="aa-date-filter-group">
<span style="color:#8892b0;font-size:0.85em;margin-right:4px;">Show:</span>
<button type="button" class="sort-btn active aa-date-btn" onclick="filterAppliedByDays(7,this)">7d</button>
<button type="button" class="sort-btn aa-date-btn" onclick="filterAppliedByDays(30,this)">30d</button>
<button type="button" class="sort-btn aa-date-btn" onclick="filterAppliedByDays(60,this)">60d</button>
<button type="button" class="sort-btn aa-date-btn" onclick="filterAppliedByDays(90,this)">90d</button>
</span>
</div>
<div class="table-wrap"><table class="data-table roles-table" id="applied-table">
<tr><th>Score</th><th>Company</th><th>Title</th><th>Location</th><th>Salary</th><th>Status</th><th>Notes</th></tr>
{"".join(aa_rows) if aa_rows else '<tr><td colspan="7" style="color:#8892b0;font-style:italic;">No applications yet.</td></tr>'}
</table></div>
</details>'''

# ---------- Excluded ----------
excl_all = (section_groups.get("excluded_nogo", []) + section_groups.get("excluded_closed", []) +
            section_groups.get("excluded_titlekw", []) + section_groups.get("excluded_lowscore", []))
_excl_cutoff = TODAY_D - datetime.timedelta(days=ALERTS_LOOKBACK)
excl_all = [m for m in excl_all if m.get("first_seen") and datetime.date.fromisoformat(m["first_seen"]) >= _excl_cutoff]
excl_all_sorted = sorted(excl_all, key=lambda m: -(m["score"] or 0))
excl_rows = []
for m in excl_all_sorted:
    status_key, status_label = excluded_status(m)
    if m.get("status_override") == "on_hold":
        status_label = status_label + " " + on_hold_badge(m)
    comment = ""
    fbe = m["feedback"]
    if fbe and fbe.get("comment"):
        c = fbe["comment"]
        c = re.sub(r'^\s*(NOGO|Closed)\s*[—\-,.:;]?\s*', '', c, flags=re.I)
        comment = c
    notes = flags_html(m)
    if comment.strip():
        notes = (notes + " " if notes else "") + esc(comment)
    excl_url = (m.get("url") or (fbe.get("url") if fbe else "") or "").strip()
    excl_title_cell = f'<a href="{esc(excl_url)}" target="_blank">{esc(m["title"])}</a>' if excl_url else esc(m["title"])
    excl_rows.append(f'<tr data-excl-status="{status_key}"><td>{m["score"] if m["score"] is not None else ""}</td>'
                      f'<td class="company-name">{esc(m["company"])}</td><td>{excl_title_cell}</td>'
                      f'<td>{esc(m["location"])}</td><td>{status_label}</td><td>{notes}</td></tr>')

EXCL_SORT_DEFAULT = cfg.get("excluded_table_sort_default", {"key": "score", "direction": "desc"})
excl_sort_key = EXCL_SORT_DEFAULT.get("key", "score")
excl_sort_dir = EXCL_SORT_DEFAULT.get("direction", "desc")
excl_arrow = " ▾" if excl_sort_dir == "desc" else " ▴"
if excl_sort_key == "score":
    excl_score_label, excl_score_cls = f"Score{excl_arrow}", "sort-btn active"
    excl_company_label, excl_company_cls = "Company", "sort-btn"
else:
    excl_score_label, excl_score_cls = "Score", "sort-btn"
    excl_company_label, excl_company_cls = f"Company{excl_arrow}", "sort-btn active"

excl_open = SECT_DEFAULTS.get("excluded", "open") == "open"
excluded_html = f'''<details class="section-details"{' open' if excl_open else ''}>
<summary>🚫 Excluded{'' if excl_open else ' (click to expand)'}</summary>
<div class="excl-filters">
<label><input type="checkbox" class="excl-toggle" data-status="nogo"{' checked' if EXCL_DEFAULTS.get("nogo", True) else ''}> ⛔ NOGO</label>
<label><input type="checkbox" class="excl-toggle" data-status="closed"{' checked' if EXCL_DEFAULTS.get("closed", True) else ''}> 🔒 Closed</label>
<label><input type="checkbox" class="excl-toggle" data-status="low_score"{' checked' if EXCL_DEFAULTS.get("low_score", True) else ''}> 🔽 Low score</label>
<label><input type="checkbox" class="excl-toggle" data-status="title_keyword"{' checked' if EXCL_DEFAULTS.get("title_keyword", True) else ''}> ❌ Excluded</label>
</div>
<div class="excl-filters" style="margin-top:-4px;">
<span style="color:#8892b0;font-size:0.85em;margin-right:6px;">Sort by:</span>
<button type="button" class="{excl_score_cls}" data-sort-key="score" onclick="sortExcludedTable(\'score\', this)">{excl_score_label}</button>
<button type="button" class="{excl_company_cls}" data-sort-key="company" onclick="sortExcludedTable(\'company\', this)">{excl_company_label}</button>
</div>
<div class="table-wrap"><table class="data-table excluded-table" id="excluded-table">
<tr><th>Score</th><th>Company</th><th>Title</th><th>Location</th><th>Status</th><th>Notes</th></tr>
{"".join(excl_rows) if excl_rows else '<tr><td colspan="6" style="color:#8892b0;font-style:italic;">Nothing excluded.</td></tr>'}
</table></div>
</details>'''

# BUG FIX (30/10/2026, same incident as the section_for() failed_interview fix above):
# jobs_found_ct previously had no term for the new "excluded_failed_interview" bucket,
# so fixing the High Priority leak (excluding failed_interview jobs from hp_list/or_list)
# silently undercounted Jobs Found by every scored job whose status is failed_interview
# (14 on this run). Counted once each, same treatment as the nogo/titlekw/lowscore
# excluded buckets (closed is the one bucket added-then-subtracted via closed_ct, by
# existing design, to net to zero -- failed_interview is not closed, so it is simply added).
jobs_found_ct = (len(hp_list) + len(or_list) + len(aa_list_sorted) + (len(excl_all_sorted) - closed_ct) + len(oi_entries) + len(fu_render_list) + len(section_groups.get("excluded_failed_interview", [])))
# ---------- Header counters ----------
subtitle_date = TODAY_D.strftime("%A %d %B %Y")
stats_html = f'''<div class="stats">
<div class="stat-box"><div class="num">{applications_ct}</div><div class="lbl">Applications</div></div>
<div class="stat-box"><div class="num-red">{rejections_ct}</div><div class="lbl">Rejections</div></div>
<div class="stat-box"><div class="num-orange">{pending_ct}</div><div class="lbl">Pending</div></div>
<div class="stat-box"><div class="num-green">{interviews_ct}</div><div class="lbl">Interviews</div></div>
<div class="stat-box"><div class="num-red">{failed_interviews_ct}</div><div class="lbl">Failed Interviews</div></div>
<div class="stat-box"><div class="num">{jobs_found_ct}</div><div class="lbl">Jobs Found</div></div>
<div class="stat-box"><div class="num">{high_priority_ct}</div><div class="lbl">High Priority</div></div>
<div class="stat-box"><div class="num">{followups_ct}</div><div class="lbl">Follow-ups</div></div>
<div class="stat-box"><div class="num">{closed_ct}</div><div class="lbl">Closed</div></div>
</div>'''

css = open(f"{BASE}/css/report-style-template.css", encoding="utf-8").read()

scripts = '''
<script>
document.querySelectorAll('.excl-toggle').forEach(function(cb) {
  cb.addEventListener('change', function() {
    var status = cb.getAttribute('data-status');
    var rows = document.querySelectorAll('tr[data-excl-status="' + status + '"]');
    rows.forEach(function(row) { row.style.display = cb.checked ? '' : 'none'; });
  });
});
document.querySelectorAll('.app-toggle').forEach(function(cb) {
  cb.addEventListener('change', function() {
    var status = cb.getAttribute('data-app-status');
    var rows = document.querySelectorAll('tr[data-app-status="' + status + '"]');
    rows.forEach(function(row) { row.style.display = cb.checked ? '' : 'none'; });
  });
});
var appliedSortState = {key: '%(aa_key)s', asc: %(aa_asc)s};
function parseAppliedDate(text) {
  var m = text.match(/(\\d{2})-(\\d{2})-(\\d{4})/);
  if (!m) return 0;
  return new Date(parseInt(m[3]), parseInt(m[2])-1, parseInt(m[1])).getTime();
}
function sortAppliedTable(key, btn) {
  var table = document.getElementById('applied-table');
  var rows = Array.prototype.slice.call(table.querySelectorAll('tr')).slice(1);
  if (appliedSortState.key === key) { appliedSortState.asc = !appliedSortState.asc; }
  else { appliedSortState.key = key; appliedSortState.asc = (key === 'company'); }
  rows.sort(function(a, b) {
    var va, vb;
    if (key === 'score') { va = parseInt(a.children[0].textContent) || 0; vb = parseInt(b.children[0].textContent) || 0; }
    else if (key === 'company') { va = a.children[1].textContent.trim().toLowerCase(); vb = b.children[1].textContent.trim().toLowerCase(); }
    else if (key === 'date') { va = parseAppliedDate(a.children[5].textContent); vb = parseAppliedDate(b.children[5].textContent); }
    if (va < vb) return appliedSortState.asc ? -1 : 1;
    if (va > vb) return appliedSortState.asc ? 1 : -1;
    return 0;
  });
  rows.forEach(function(row) { table.appendChild(row); });
  if (btn && btn.parentElement) { Array.prototype.slice.call(btn.parentElement.querySelectorAll('.sort-btn')).forEach(function(b) { b.classList.remove('active'); }); }
  if (btn) btn.classList.add('active');
}
var otherRolesSortState = {key: '%(or_key)s', asc: %(or_asc)s};
function sortOtherRolesTable(key, btn) {
  var table = document.getElementById('other-roles-table');
  var rows = Array.prototype.slice.call(table.querySelectorAll('tr')).slice(1);
  if (otherRolesSortState.key === key) { otherRolesSortState.asc = !otherRolesSortState.asc; }
  else { otherRolesSortState.key = key; otherRolesSortState.asc = (key === 'company'); }
  rows.sort(function(a, b) {
    var va, vb;
    if (key === 'score') { va = parseInt(a.children[0].textContent) || 0; vb = parseInt(b.children[0].textContent) || 0; }
    else if (key === 'company') { va = a.children[1].textContent.trim().toLowerCase(); vb = b.children[1].textContent.trim().toLowerCase(); }
    if (va < vb) return otherRolesSortState.asc ? -1 : 1;
    if (va > vb) return otherRolesSortState.asc ? 1 : -1;
    return 0;
  });
  rows.forEach(function(row) { table.appendChild(row); });
  if (btn && btn.parentElement) { Array.prototype.slice.call(btn.parentElement.querySelectorAll('.sort-btn')).forEach(function(b) { b.classList.remove('active'); }); }
  if (btn) btn.classList.add('active');
}
var followupSortState = {key: '%(fu_key)s', asc: %(fu_asc)s};
function parseFollowupDate(text) {
  var m = text.match(/(\\d{2})-(\\d{2})-(\\d{4})/);
  if (!m) return 0;
  return new Date(parseInt(m[3]), parseInt(m[2])-1, parseInt(m[1])).getTime();
}
function sortFollowupTable(key, btn) {
  var table = document.getElementById('followup-table');
  var rows = Array.prototype.slice.call(table.querySelectorAll('tr')).slice(1);
  if (followupSortState.key === key) { followupSortState.asc = !followupSortState.asc; }
  else { followupSortState.key = key; followupSortState.asc = (key === 'company'); }
  rows.sort(function(a, b) {
    var va, vb;
    if (key === 'applied') { va = parseFollowupDate(a.children[0].textContent); vb = parseFollowupDate(b.children[0].textContent); }
    else if (key === 'company') { va = a.children[1].textContent.trim().toLowerCase(); vb = b.children[1].textContent.trim().toLowerCase(); }
    if (va < vb) return followupSortState.asc ? -1 : 1;
    if (va > vb) return followupSortState.asc ? 1 : -1;
    return 0;
  });
  rows.forEach(function(row) { table.appendChild(row); });
  if (btn && btn.parentElement) { Array.prototype.slice.call(btn.parentElement.querySelectorAll('.sort-btn')).forEach(function(b) { b.classList.remove('active'); }); }
  if (btn) btn.classList.add('active');
}
var excludedSortState = {key: '%(excl_key)s', asc: %(excl_asc)s};
function sortExcludedTable(key, btn) {
  var table = document.getElementById('excluded-table');
  var rows = Array.prototype.slice.call(table.querySelectorAll('tr')).slice(1);
  if (excludedSortState.key === key) { excludedSortState.asc = !excludedSortState.asc; }
  else { excludedSortState.key = key; excludedSortState.asc = (key === 'company'); }
  rows.sort(function(a, b) {
    var va, vb;
    if (key === 'score') { va = parseInt(a.children[0].textContent) || 0; vb = parseInt(b.children[0].textContent) || 0; }
    else if (key === 'company') { va = a.children[1].textContent.trim().toLowerCase(); vb = b.children[1].textContent.trim().toLowerCase(); }
    if (va < vb) return excludedSortState.asc ? -1 : 1;
    if (va > vb) return excludedSortState.asc ? 1 : -1;
    return 0;
  });
  rows.forEach(function(row) { table.appendChild(row); });
  if (btn && btn.parentElement) { Array.prototype.slice.call(btn.parentElement.querySelectorAll('.sort-btn')).forEach(function(b) { b.classList.remove('active'); }); }
  if (btn) btn.classList.add('active');
}
function filterAppliedByDays(days, btn) {
  var now = new Date();
  var table = document.getElementById('applied-table');
  if (!table) return;
  var rows = Array.prototype.slice.call(table.querySelectorAll('tr[data-app-date]'));
  rows.forEach(function(row) {
    var d = row.getAttribute('data-app-date');
    if (!days || !d) { row.classList.remove('aa-date-hidden'); return; }
    var age = (now - new Date(d)) / 86400000;
    if (age > days) { row.classList.add('aa-date-hidden'); }
    else { row.classList.remove('aa-date-hidden'); }
  });
  if (btn && btn.closest) {
    var grp = btn.closest('.aa-date-filter-group');
    if (grp) { Array.prototype.slice.call(grp.querySelectorAll('.aa-date-btn')).forEach(function(b) { b.classList.remove('active'); }); }
    btn.classList.add('active');
  }
}
document.addEventListener('DOMContentLoaded', function() {
  var firstBtn = document.querySelector('.aa-date-filter-group .aa-date-btn');
  if (firstBtn) filterAppliedByDays(7, firstBtn);
});
function hpFeedback(sel) {
  var bar = sel.closest('.card-action-bar');
  var prompt_div = bar.querySelector('.feedback-prompt');
  var prompt_text = bar.querySelector('.feedback-text');
  var status = bar.querySelector('.copy-status');
  var val = sel.value;
  if (!val) { prompt_div.classList.remove('visible'); return; }
  var text = sel.dataset.company + ' ' + sel.dataset.title + ' ' + sel.dataset.location + ' ' + val + ' Comment: ';
  prompt_text.textContent = text;
  prompt_div.classList.add('visible');
  navigator.clipboard.writeText(text).then(function() {
    if (status) { status.textContent = '\u2713 Copied!'; status.style.opacity = '1'; setTimeout(function() { status.style.opacity = '0'; }, 1500); }
  });
}
function toggleTimeline(btn) {
  var card = btn.closest('.timeline-card');
  var svg = card.querySelector('svg');
  var maximized = card.classList.toggle('timeline-maximized');
  if (maximized) {
    if (!svg.dataset.origHeight) { svg.dataset.origHeight = svg.style.height; }
    svg.style.height = 'auto';
    btn.innerHTML = '&#10530;';
    btn.title = 'Restore timeline';
  } else {
    svg.style.height = svg.dataset.origHeight || '';
    btn.innerHTML = '&#10529;';
    btn.title = 'Maximize timeline';
  }
}
</script>
''' % {
    "aa_key": aa_sort_key, "aa_asc": "true" if aa_sort_dir == "asc" else "false",
    "or_key": or_sort_key, "or_asc": "true" if or_sort_dir == "asc" else "false",
    "fu_key": fu_sort_key, "fu_asc": "true" if fu_sort_dir == "asc" else "false",
    "excl_key": excl_sort_key, "excl_asc": "true" if excl_sort_dir == "asc" else "false",
}

body_sections = "\n".join([
    top_priority_html, open_interviews_html, failed_html, followup_html,
    high_priority_html, other_roles_html, already_applied_html, excluded_html
])

html_out = f'''<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'><title>LinkedIn Job Report</title><style>{css}</style></head>
<body>
<h1>LinkedIn Job Report</h1>
<div class="report-date">{subtitle_date} • Automated scan of Linkedin Alerts (last {ALERTS_LOOKBACK} days)</div>
{stats_html}
{body_sections}
{scripts}
<div class="note">Run started: {RUN_START_ISO} • Run finished: {RUN_END_ISO} • Duration: {RUN_DURATION}</div>
</body></html>'''

out_path = f"{BASE}/reports/daily-job-report-{TODAY}.html"
# NOTE: the report HTML itself is explicitly exempt from the rolling-.bak convention —
# do not create daily-job-report-YYYY-MM-DD.html.bak. Overwrite in place only.
with open(out_path, "w", encoding="utf-8") as f:
    f.write(html_out)

# ---------- print diagnostics for verification ----------
print("APPLICATIONS", applications_ct)
print("REJECTIONS", rejections_ct)
print("PENDING", pending_ct)
print("INTERVIEWS", interviews_ct)
print("FAILED_INTERVIEWS", failed_interviews_ct)
print("JOBS_FOUND", jobs_found_ct)
print("HIGH_PRIORITY", high_priority_ct)
print("FOLLOWUPS", followups_ct)
print("CLOSED", closed_ct)
print("---GATE_ERRORS---")
for e in gate_errors: print(e)
print("---DUP_ERRORS(cross-section)---")
for e in dup_errors: print(e)
print("---DUP_ERRORS(within-section)---")
for e in within_dup_errors: print(e)
print("---BACKFILLS---")
for e in backfills: print(e)
print("---ANOMALIES---")
for e in anomalies: print(e)
print("---NOT_VISITED_NOTES---")
for e in not_visited_notes: print(e)
print("OUT_PATH", out_path)

# ---------- MASTER JOB LIST DUMP (for the step-10 verification pass to reuse, per the
# MASTER JOB LIST — BUILD ONCE, REUSE FOR EVERY CHECK rule: the reconciliation checks must
# read the SAME list this build rendered from, not a freshly rebuilt one) ----------
_dump = []
for m in master:
    _dump.append({k: m[k] for k in ("job_id", "other_job_ids", "company", "title", "location",
                                     "score", "title_keyword_excluded", "open", "salary", "url",
                                     "status_override", "app_status", "app_date", "section",
                                     "first_seen")} | {"k3": list(m["k3"])})
with open(f"{BASE}/_master_job_list_20261120.json", "w", encoding="utf-8") as f:
    json.dump(_dump, f, indent=1, ensure_ascii=False)
print("MASTER_LIST_ENTRIES", len(_dump))
