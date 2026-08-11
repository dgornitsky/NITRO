#!/usr/bin/env python3
"""
Build the NITRO Claude Design bundle.

Reads design/tokens.css and emits self-contained preview pages into
design/dist/, one per component group. Each page starts with the
@dsCard marker the Design System pane indexes on.

    python3 design/build.py

Values are normative and come from docs/NITRO — Executive Briefing.pdf
plus the Power Apps source in screens/. Change them here, not in the
generated files.
"""

import pathlib

ROOT = pathlib.Path(__file__).resolve().parent
DIST = ROOT / "dist"
TOKENS = (ROOT / "tokens.css").read_text()

# --- normative data -------------------------------------------------

# NITRO p.4 — the status model, in lifecycle order.
STATUSES = [
    ("Draft",           "draft",     "Requestor is still filling in the intake wizard."),
    ("Submitted",       "submitted", "Handed to the PMO. Set on submit — not 'Under PMO Review'."),
    ("PMO Review",      "pmo",       "PMO Manager is triaging, classifying, and routing."),
    ("Submitted to IT", "it",        "Routed to IT Estimate Mgr for effort assessment."),
    ("Approved",        "approved",  "Approver accepted. Terminal."),
    ("Rejected",        "rejected",  "Approver declined, with reason. Terminal."),
]

# NITRO p.3 — the three governance paths.
GOVERNANCE = [
    ("Just Do It", "justdoit", "Minimal governance",
     "Low complexity, short duration, well-understood solution.",
     "Direct to approval — no IT estimate required."),
    ("PMO Triage", "triage", "PMO review",
     "Moderate complexity or cross-team involvement.",
     "Triage → estimate → approve."),
    ("Steering Committee", "steering", "Executive governance",
     "High complexity, long duration, or cross-departmental resources.",
     "Full governance review."),
]

# NITRO p.3 — the five-question gate, ~60 seconds.
GATE = [
    ("Q1", "Work needed from anyone outside your team?"),
    ("Q2", "Need a shared resource from another department?"),
    ("Q3", "How well is the solution understood today?"),
    ("Q4", "What is the estimated duration?"),
    ("Q5", "Intended to generate or protect revenue?"),
]

# NITRO p.6 — five roles.
ROLES = [
    ("Administrator",   "admin",    "Full access to all screens and records; manages questions and assigns roles."),
    ("PMO Manager",     "pmo",      "Operates the triage queue — classifies, routes, monitors the pipeline."),
    ("Approver",        "approver", "Reviews routed requests and approves or rejects from the review screen."),
    ("IT Estimate Mgr", "itest",    "Reviews assigned requests and submits effort estimates back to the PMO."),
    ("Contributor",     "contrib",  "Default role — submits requests and tracks their own submissions."),
]

# NITRO p.6 — screen access by role.
ACCESS = [
    ("Home",              [1, 1, 1, 1, 1]),
    ("Intake Wizard",     [1, 1, 1, 1, 1]),
    ("My Requests",       [1, 1, 1, 1, 1]),
    ("Request Review",    [1, 1, 1, 0, 0]),
    ("PMO Queue",         [1, 1, 0, 0, 0]),
    ("IT Estimate",       [1, 1, 0, 1, 0]),
    ("Admin — Questions", [1, 0, 0, 0, 0]),
]

# The seven governance-review checks (Review Intake topic).
CHECKS = [
    ("Problem and outcome stated",     "present",
     "The description states the problem and desired outcome in 184 characters of detail."),
    ("One coherent body of work",      "present",
     "Covers a single reporting change scoped to the EDI order feed."),
    ("Scope boundaries documented",    "missing",
     "No in-scope / out-of-scope boundary was captured at intake."),
    ("Named use cases",                "present",
     "Two scenarios named: buyer views order status; manager approves exception."),
    ("Known systems and dependencies", "unknown",
     "Systems data is not returned by the current lookup flow."),
    ("Constraints and assumptions",    "unknown",
     "A deadline is on file, but constraints are not a distinct field."),
    ("Named business owner",           "present",
     "Sponsor recorded as Theron Neese."),
]

CHECK_LABEL = {"present": "Present", "missing": "Missing", "unknown": "Cannot assess"}

# --- page scaffolding -----------------------------------------------

BASE_CSS = """
*,*::before,*::after{box-sizing:border-box}
body{
  margin:0;padding:28px;
  background:var(--nitro-bg);color:var(--nitro-text);
  font-family:var(--nitro-font);font-size:14px;line-height:1.5;
  -webkit-font-smoothing:antialiased;
}
.wrap{max-width:940px;margin:0 auto}
h1{font-size:19px;font-weight:650;letter-spacing:-.01em;margin:0 0 4px}
.sub{color:var(--nitro-text-muted);font-size:13px;margin:0 0 22px}
h2{font-size:12px;font-weight:650;text-transform:uppercase;letter-spacing:.07em;
   color:var(--nitro-text-faint);margin:28px 0 12px}
.src{font-size:11px;color:var(--nitro-text-faint);margin-top:26px;
     padding-top:12px;border-top:1px solid var(--nitro-border)}
code,.mono{font-family:var(--nitro-mono);font-size:12px}
.scroll{overflow-x:auto}

/* badge — the base primitive */
.badge{
  display:inline-flex;align-items:center;gap:6px;
  padding:3px 10px;border-radius:var(--nitro-radius-pill);
  font-size:12px;font-weight:600;line-height:1.45;
  border:1px solid transparent;white-space:nowrap;
}
.badge .dot{width:6px;height:6px;border-radius:50%;background:currentColor;flex:none}
.badge.sq{border-radius:var(--nitro-radius)}
.badge.lg{font-size:14px;padding:6px 16px;gap:8px}
.badge.lg .dot{width:7px;height:7px}
.badge.sm{font-size:11px;padding:1px 7px;gap:5px}
.badge.sm .dot{width:5px;height:5px}

table{border-collapse:collapse;width:100%;font-size:13px}
th,td{text-align:left;padding:9px 12px;border-bottom:1px solid var(--nitro-border)}
th{font-size:11px;text-transform:uppercase;letter-spacing:.06em;
   color:var(--nitro-text-faint);font-weight:650}
tbody tr:last-child td{border-bottom:none}
.center{text-align:center}
.yes{color:var(--check-present-fg);font-weight:700}
.no{color:var(--nitro-text-faint)}

.row{display:flex;flex-wrap:wrap;gap:9px;align-items:center}
.stack{display:flex;flex-direction:column;gap:10px}
.card{background:var(--nitro-surface);border:1px solid var(--nitro-border);
      border-radius:var(--nitro-radius);padding:15px 17px}
.muted{color:var(--nitro-text-muted);font-size:13px}
.faint{color:var(--nitro-text-faint);font-size:12px}
"""

STATUS_CSS = "\n".join(
    f".s-{k}{{background:var(--status-{k}-bg);color:var(--status-{k}-fg);"
    f"border-color:var(--status-{k}-bd)}}"
    for _, k, _ in STATUSES
)
GOV_CSS = "\n".join(
    f".g-{k}{{background:var(--gov-{k}-bg);color:var(--gov-{k}-fg);"
    f"border-color:var(--gov-{k}-bd)}}"
    for _, k, _, _, _ in GOVERNANCE
)
ROLE_CSS = "\n".join(
    f".r-{k}{{background:var(--role-{k}-bg);color:var(--role-{k}-fg)}}"
    for _, k, _ in ROLES
)


def page(title, subtitle, body, source, group, name, subtitle_card, extra_css=""):
    return f"""<!-- @dsCard group="{group}" name="{name}" subtitle="{subtitle_card}" -->
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>NITRO — {title}</title>
<style>
{TOKENS}
{BASE_CSS}
{extra_css}
</style>
</head>
<body>
<div class="wrap">
<h1>{title}</h1>
<p class="sub">{subtitle}</p>
{body}
<p class="src">{source}</p>
</div>
</body>
</html>
"""


# --- pages ----------------------------------------------------------

def p_status_badge():
    rows = "".join(
        f'<tr><td><span class="badge s-{k}"><span class="dot"></span>{n}</span></td>'
        f'<td class="mono">{n}</td><td class="muted">{d}</td></tr>'
        for n, k, d in STATUSES
    )
    sizes = "".join(
        f'<span class="badge {c} s-pmo"><span class="dot"></span>PMO Review</span>'
        for c in ("sm", "", "lg")
    )
    sq = "".join(
        f'<span class="badge sq s-{k}">{n}</span>' for n, k, _ in STATUSES
    )
    body = f"""
<h2>Lifecycle states</h2>
<div class="scroll"><table>
<thead><tr><th style="width:170px">Badge</th><th style="width:150px">Stored value</th><th>Meaning</th></tr></thead>
<tbody>{rows}</tbody></table></div>

<h2>Sizes</h2>
<div class="row">{sizes}</div>

<h2>Square variant — for table cells and dense queues</h2>
<div class="row">{sq}</div>

<div class="card" style="margin-top:22px">
<strong>The stored value column is normative.</strong>
<p class="muted" style="margin:6px 0 0">The Copilot Studio agent currently writes
<code>"Under PMO Review"</code> at <code>Submit Intake Request:19</code>, which is not
one of these six. The Power Apps side uses the Dataverse choice
<code>nod_pr_status_choice.'PMO Review'</code>. See review finding S-H2.</p>
</div>
"""
    return page("Status badge", "Six lifecycle states, visible to the requestor at every moment.",
                body, "NITRO Solution Design Document p.4 · nod_pr_status_choice",
                "Status", "Status badge", "6 states, 3 sizes, pill + square",
                STATUS_CSS)


def p_status_flow():
    chain = ""
    for i, (n, k, _) in enumerate(STATUSES[:4]):
        chain += f'<span class="badge lg s-{k}"><span class="dot"></span>{n}</span>'
        if i < 3:
            chain += '<span class="arrow">→</span>'
    css = STATUS_CSS + """
.arrow{color:var(--nitro-text-faint);font-size:15px;margin:0 2px}
.flow{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.term{display:flex;gap:9px;margin-top:14px;padding-left:2px}
.actors{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin-top:8px}
.actor{background:var(--nitro-surface);border:1px solid var(--nitro-border);
       border-radius:var(--nitro-radius);padding:13px 15px}
.actor .n{font-size:11px;font-weight:700;color:var(--nitro-text-faint);letter-spacing:.06em}
.actor .who{font-weight:650;margin:3px 0 5px}
"""
    body = f"""
<h2>Progression</h2>
<div class="flow">{chain}</div>
<div class="term">
  <span class="badge lg s-approved"><span class="dot"></span>Approved</span>
  <span class="badge lg s-rejected"><span class="dot"></span>Rejected</span>
  <span class="faint" style="align-self:center">terminal</span>
</div>

<h2>Actors</h2>
<div class="actors">
  <div class="actor"><div class="n">1</div><div class="who">Requestor</div>
    <div class="faint">Answers the gate, completes intake, submits.</div></div>
  <div class="actor"><div class="n">2</div><div class="who">PMO Manager</div>
    <div class="faint">Confirms or overrides classification; routes, returns, or escalates.</div></div>
  <div class="actor"><div class="n">3 · if needed</div><div class="who">IT Estimate Mgr</div>
    <div class="faint">Records hours, systems, effort; submits estimate back.</div></div>
  <div class="actor"><div class="n">4</div><div class="who">Approver</div>
    <div class="faint">Reviews request and estimate; approves or rejects with reason.</div></div>
</div>

<div class="card" style="margin-top:22px">
<strong>Submission enters at <em>Submitted</em>, not <em>PMO Review</em>.</strong>
<p class="muted" style="margin:6px 0 0">PMO Review is reached only after the PMO Manager
picks the request up in triage. The agent currently skips this stage.</p>
</div>
"""
    return page("Status flow", "The lifecycle of a request, start to decision.",
                body, "NITRO Solution Design Document p.4",
                "Status", "Status flow", "Progression, terminal states, actors", css)


def p_governance_chip():
    cards = ""
    for n, k, tier, desc, path in GOVERNANCE:
        cards += f"""<div class="gcard">
<div class="tier">{tier}</div>
<span class="badge lg g-{k}"><span class="dot"></span>{n}</span>
<p class="muted" style="margin:11px 0 9px">{desc}</p>
<div class="path"><span class="faint">PATH</span> {path}</div>
</div>"""
    css = GOV_CSS + """
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(238px,1fr));gap:14px}
.gcard{background:var(--nitro-surface);border:1px solid var(--nitro-border);
       border-radius:var(--nitro-radius);padding:16px 17px}
.tier{font-size:10px;font-weight:700;letter-spacing:.09em;text-transform:uppercase;
      color:var(--nitro-text-faint);margin-bottom:9px}
.path{font-size:12px;color:var(--nitro-text-muted);padding-top:9px;
      border-top:1px solid var(--nitro-border)}
.path .faint{font-weight:700;letter-spacing:.06em;margin-right:6px}
"""
    body = f"""
<h2>The three paths</h2>
<div class="grid">{cards}</div>

<h2>Inline chip</h2>
<div class="row">
{''.join(f'<span class="badge g-{k}"><span class="dot"></span>{n}</span>' for n, k, _, _, _ in GOVERNANCE)}
</div>

<div class="card" style="margin-top:22px">
<strong>These three strings are the whole vocabulary.</strong>
<p class="muted" style="margin:6px 0 0">The Power Apps source uses them 24 times.
The Copilot Studio agent never produces one — it has no classification step at all
(review finding C-H1), so nothing the agent submits can be routed by governance path.</p>
</div>
"""
    return page("Governance path", "Every request is routed to the right level of governance.",
                body, "NITRO Solution Design Document p.3 · screens/",
                "Governance", "Governance path chip", "3 paths, card + inline chip", css)


def p_gate():
    items = "".join(
        f'<div class="q"><div class="qn">{n}</div><div>{t}</div></div>' for n, t in GATE
    )
    css = GOV_CSS + """
.qs{display:grid;grid-template-columns:repeat(auto-fit,minmax(168px,1fr));gap:11px}
.q{background:var(--nitro-surface);border:1px solid var(--nitro-border);
   border-radius:var(--nitro-radius);padding:14px 15px;font-size:13px}
.qn{font-size:11px;font-weight:700;color:var(--nitro-brand);letter-spacing:.06em;margin-bottom:6px}
.meter{display:flex;align-items:center;gap:9px;margin:16px 0 0}
.bar{flex:1;height:5px;border-radius:3px;background:var(--nitro-surface-sunk);overflow:hidden}
.bar i{display:block;height:100%;width:100%;background:var(--nitro-brand);border-radius:3px}
"""
    body = f"""
<h2>Five questions · about 60 seconds</h2>
<div class="qs">{items}</div>
<div class="meter"><span class="faint">Gate</span><div class="bar"><i></i></div>
<span class="faint">~60s</span></div>

<h2>Produces exactly one outcome</h2>
<div class="row">
{''.join(f'<span class="badge lg g-{k}"><span class="dot"></span>{n}</span>' for n, k, _, _, _ in GOVERNANCE)}
</div>
<p class="muted" style="margin-top:11px">The classification is derived automatically from the
request details and shown to the requestor before they proceed. The PMO can adjust it during
triage — and every change is recorded in the audit log with a documented reason.</p>

<div class="card" style="margin-top:22px">
<strong>Not implemented in the agent.</strong>
<p class="muted" style="margin:6px 0 0">The Classify topic asks eight free-text questions that
are not these five, and derives no outcome. The threshold table mapping answers → path is
not published in the design document and needs PMO sign-off before it can be built.</p>
</div>
"""
    return page("Classification gate", "A brief five-question gate assesses scope, complexity, and revenue impact.",
                body, "NITRO Solution Design Document p.3",
                "Governance", "Classification gate", "5 questions → 1 of 3 paths", css)


def p_role_badge():
    rows = "".join(
        f'<tr><td><span class="badge r-{k}">{n}</span></td><td class="muted">{d}</td></tr>'
        for n, k, d in ROLES
    )
    body = f"""
<h2>Five roles, one source of truth</h2>
<div class="scroll"><table>
<thead><tr><th style="width:190px">Badge</th><th>Responsibility</th></tr></thead>
<tbody>{rows}</tbody></table></div>

<h2>Inline</h2>
<div class="row">{''.join(f'<span class="badge sm r-{k}">{n}</span>' for n, k, _ in ROLES)}</div>

<div class="card" style="margin-top:22px">
<strong>Contributor is the default.</strong>
<p class="muted" style="margin:6px 0 0">Standard users self-enroll as Contributors
automatically; elevated roles are granted intentionally by an administrator. Access is
governed by a single user registry in Dataverse and enforced at login.</p>
</div>
"""
    return page("Role badge", "Access is governed by a single user registry and enforced at login.",
                body, "NITRO Solution Design Document p.6 · nod_applicationuserses",
                "Roles", "Role badge", "5 roles, table + inline", ROLE_CSS)


def p_access_matrix():
    head = "".join(f'<th class="center">{n}</th>' for n, _, _ in ROLES)
    rows = ""
    for screen, perms in ACCESS:
        cells = "".join(
            f'<td class="center">{"<span class=yes>✓</span>" if p else "<span class=no>—</span>"}</td>'
            for p in perms
        )
        rows += f"<tr><td><strong>{screen}</strong></td>{cells}</tr>"
    body = f"""
<h2>Screen access by role</h2>
<div class="scroll"><table>
<thead><tr><th style="width:172px">Screen</th>{head}</tr></thead>
<tbody>{rows}</tbody></table></div>
<p class="faint" style="margin-top:12px">Enforced at the application layer · screens a user
cannot access are hidden from view.</p>

<div class="card" style="margin-top:20px">
<strong>The agent duplicates this check rather than reusing it.</strong>
<p class="muted" style="margin:6px 0 0">Two Copilot Studio topics each carry their own
320-line copy of the PMO verification query — 640 of those two files' 932 lines
(review finding CC-4). Any change to this matrix has to be made in three places.</p>
</div>
"""
    return page("Access matrix", "Which role sees which screen.",
                body, "NITRO Solution Design Document p.6",
                "Roles", "Access matrix", "7 screens × 5 roles")


def p_readiness():
    rows = ""
    for i, (label, state, evidence) in enumerate(CHECKS, 1):
        rows += (f'<tr><td class="faint">{i}</td><td><strong>{label}</strong></td>'
                 f'<td><span class="chk c-{state}">{CHECK_LABEL[state]}</span></td>'
                 f'<td class="muted">{evidence}</td></tr>')
    css = """
.chk{font-size:12px;font-weight:650;white-space:nowrap}
.c-present{color:var(--check-present-fg)}
.c-missing{color:var(--check-missing-fg)}
.c-unknown{color:var(--check-unknown-fg)}
.advisory{background:var(--nitro-surface-sunk);border-left:3px solid var(--nitro-brand);
          border-radius:0 var(--nitro-radius) var(--nitro-radius) 0;padding:11px 15px;
          font-size:13px;margin-bottom:18px}
"""
    body = f"""
<div class="advisory"><strong>Advisory only.</strong> This review identifies what is present
and what is missing. It does not approve, reject, or reroute the request.</div>

<h2>Seven checks</h2>
<div class="scroll"><table>
<thead><tr><th style="width:26px">#</th><th style="width:212px">Check</th>
<th style="width:106px">Result</th><th>Evidence</th></tr></thead>
<tbody>{rows}</tbody></table></div>

<h2>Result vocabulary</h2>
<div class="row">
<span class="chk c-present">Present</span><span class="faint">·</span>
<span class="chk c-missing">Missing</span><span class="faint">·</span>
<span class="chk c-unknown">Cannot assess</span>
</div>
<p class="muted" style="margin-top:9px"><em>Cannot assess</em> means the data was not returned
by the lookup — not that the request failed the check. Keeping it distinct from
<em>Missing</em> is the point: one is a gap in the request, the other a gap in the tooling.</p>

<div class="card" style="margin-top:20px">
<strong>The sample above shows intended behaviour.</strong>
<p class="muted" style="margin:6px 0 0">In the current implementation five of the seven checks
are hardcoded to <em>Cannot assess</em> — the lookup flow omits scope, use cases, systems and
sponsor, all of which intake already captured (review finding R-M2). Only check 1 is a real
threshold test; check 2 is model-parsed and unguarded.</p>
</div>
"""
    return page("Readiness checklist", "The PMO governance review, rendered.",
                body, "Topics/Review Intake for PMO Governance Compliance",
                "Patterns", "Readiness checklist", "7 checks, 3 result states", css)


def p_audit_row():
    events = [
        ("IntakeStarted",         "Draft",      "draft",     "09:14:02"),
        ("ClassificationDerived", "Draft",      "draft",     "09:15:40"),
        ("RequestSubmitted",      "Submitted",  "submitted", "09:18:11"),
        ("ClassificationChanged", "PMO Review", "pmo",       "11:02:57"),
        ("RoutedToIT",            "Submitted to IT", "it",   "11:04:20"),
    ]
    rows = ""
    for ev, status, key, t in events:
        reason = ('<span class="muted">PMO override: cross-dept resource confirmed</span>'
                  if ev == "ClassificationChanged" else '<span class="faint">—</span>')
        rows += (f'<tr><td class="mono">{t}</td><td><strong>{ev}</strong></td>'
                 f'<td><span class="badge sq sm s-{key}">{status}</span></td>'
                 f'<td class="mono faint">a4f1…c93</td><td>{reason}</td></tr>')
    css = STATUS_CSS + """
.append{display:inline-flex;align-items:center;gap:6px;font-size:11px;font-weight:650;
        color:var(--check-present-fg);letter-spacing:.04em}
.append::before{content:"";width:6px;height:6px;border-radius:50%;background:currentColor}
"""
    body = f"""
<div class="row" style="margin-bottom:14px">
<span class="append">APPEND-ONLY</span>
<span class="faint">Rows are never updated or deleted.</span>
</div>

<h2>Audit trail</h2>
<div class="scroll"><table>
<thead><tr><th style="width:76px">Time</th><th style="width:186px">Event</th>
<th style="width:140px">Status</th><th style="width:94px">Correlation</th><th>Reason</th></tr></thead>
<tbody>{rows}</tbody></table></div>

<div class="card" style="margin-top:20px">
<strong>Correlation IDs must be GUIDs.</strong>
<p class="muted" style="margin:6px 0 0">The agent currently stamps <code>Text(Now())</code>
in two differently-named variables, so rows from one conversation cannot be joined and two
users starting in the same second collide (review findings I-H2, CC-7). Every significant
action is supposed to land here; today the submit path writes nothing at all.</p>
</div>
"""
    return page("Audit row", "Every significant action, written append-only to Dataverse.",
                body, "NITRO Solution Design Document p.4",
                "Patterns", "Audit row", "Append-only trail with correlation", css)


def p_colors():
    def swatches(title, items, prefix, has_bd=True):
        out = f"<h2>{title}</h2><div class='sw'>"
        for label, key in items:
            bd = f"border-color:var(--{prefix}-{key}-bd)" if has_bd else ""
            out += f"""<div class="s">
<div class="chip" style="background:var(--{prefix}-{key}-bg);color:var(--{prefix}-{key}-fg);{bd}">Aa</div>
<div class="nm">{label}</div>
<div class="mono faint">--{prefix}-{key}-*</div></div>"""
        return out + "</div>"

    css = """
.sw{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px}
.s .chip{height:56px;border-radius:var(--nitro-radius);border:1px solid var(--nitro-border-strong);
         display:flex;align-items:center;justify-content:center;font-weight:700;font-size:16px}
.s .nm{font-size:12px;font-weight:650;margin-top:7px}
.s .mono{font-size:10px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.neutral{display:grid;grid-template-columns:repeat(auto-fit,minmax(112px,1fr));gap:10px}
.n .box{height:44px;border-radius:var(--nitro-radius);border:1px solid var(--nitro-border-strong)}
.n .nm{font-size:11px;margin-top:6px;color:var(--nitro-text-muted)}
"""
    neutrals = [("bg", "--nitro-bg"), ("surface", "--nitro-surface"),
                ("surface-sunk", "--nitro-surface-sunk"), ("border", "--nitro-border"),
                ("border-strong", "--nitro-border-strong"), ("brand", "--nitro-brand")]
    nb = "".join(
        f'<div class="n"><div class="box" style="background:var({v})"></div>'
        f'<div class="nm mono">{k}</div></div>' for k, v in neutrals
    )
    body = (
        f"<h2>Neutrals &amp; brand</h2><div class='neutral'>{nb}</div>"
        + swatches("Status", [(n, k) for n, k, _ in STATUSES], "status")
        + swatches("Governance", [(n, k) for n, k, _, _, _ in GOVERNANCE], "gov")
        + swatches("Roles", [(n, k) for n, k, _ in ROLES], "role", has_bd=False)
        + """<p class="muted" style="margin-top:20px">Every pair is defined for light and dark.
Dark values are redefined under both <code>prefers-color-scheme</code> and
<code>[data-theme="dark"]</code>, so an explicit toggle wins in either direction.</p>"""
    )
    return page("Color", "Semantic pairs — background, foreground, border — never raw hex at the call site.",
                body, "design/tokens.css",
                "Foundations", "Color", "Neutrals, status, governance, roles", css)


def p_type():
    css = """
.spec{display:flex;align-items:baseline;gap:16px;padding:13px 0;
      border-bottom:1px solid var(--nitro-border)}
.spec:last-child{border-bottom:none}
.spec .lbl{width:112px;flex:none;font-size:11px;color:var(--nitro-text-faint);
           font-family:var(--nitro-mono)}
.t-h1{font-size:24px;font-weight:650;letter-spacing:-.015em}
.t-h2{font-size:18px;font-weight:650;letter-spacing:-.01em}
.t-h3{font-size:15px;font-weight:650}
.t-body{font-size:14px}
.t-small{font-size:13px;color:var(--nitro-text-muted)}
.t-cap{font-size:11px;text-transform:uppercase;letter-spacing:.07em;
       color:var(--nitro-text-faint);font-weight:650}
.t-mono{font-family:var(--nitro-mono);font-size:12px}
"""
    specs = [
        ("h1 / 24", "t-h1", "Submit a new NITRO request"),
        ("h2 / 18", "t-h2", "Business need and requirements"),
        ("h3 / 15", "t-h3", "Estimate readiness"),
        ("body / 14", "t-body", "Tell me about what you need — which systems might be involved, who's sponsoring it, and any deadlines."),
        ("small / 13", "t-small", "This review is advisory only."),
        ("caption / 11", "t-cap", "Current status"),
        ("mono / 12", "t-mono", "nod_pr_status_choice.'PMO Review'"),
    ]
    body = "<h2>Scale</h2>" + "".join(
        f'<div class="spec"><div class="lbl">{l}</div><div class="{c}">{t}</div></div>'
        for l, c, t in specs
    ) + """
<h2>Family</h2>
<div class="card"><div class="mono">--nitro-font: "Segoe UI", -apple-system, system-ui, sans-serif</div>
<div class="mono" style="margin-top:5px">--nitro-mono: "Cascadia Code", ui-monospace, Menlo, monospace</div>
<p class="muted" style="margin:10px 0 0">Segoe UI first — NITRO runs inside Microsoft 365 and
should not look like a visitor. Mono is reserved for stored values, correlation IDs, and
Dataverse column names, where the exact string matters.</p></div>
"""
    return page("Type", "One scale, seven steps.", body, "design/tokens.css",
                "Foundations", "Type", "7 steps + families", css)


PAGES = [
    ("foundations/color.html",          p_colors),
    ("foundations/type.html",           p_type),
    ("status/status-badge.html",        p_status_badge),
    ("status/status-flow.html",         p_status_flow),
    ("governance/path-chip.html",       p_governance_chip),
    ("governance/gate.html",            p_gate),
    ("roles/role-badge.html",           p_role_badge),
    ("roles/access-matrix.html",        p_access_matrix),
    ("patterns/readiness-checklist.html", p_readiness),
    ("patterns/audit-row.html",         p_audit_row),
]


# --- contact sheet ----------------------------------------------------
# A single page showing every card as it will appear in Claude Design.
# Each preview is mounted in a shadow root so its CSS stays encapsulated
# and renders faithfully without iframes.

import html as _html
import re as _re


def _shadowify(css):
    """Rewrite document-level selectors so they resolve inside a shadow root."""
    css = css.replace(':root:not([data-theme="light"])',
                      ':host-context(html:not([data-theme="light"]))')
    css = css.replace(':root[data-theme="dark"]', ':host-context(html[data-theme="dark"])')
    css = _re.sub(r'(?<![-\w]):root\s*\{', ':host{', css)
    css = _re.sub(r'(?<![-\w.])body\s*\{', ':host{', css)
    return css


CARD_META = {rel: None for rel, _ in PAGES}


def contact_sheet():
    cards = []
    for rel, fn in PAGES:
        doc = fn()
        marker = _re.match(r'<!--\s*@dsCard\s+(.*?)-->', doc)
        attrs = dict(_re.findall(r'(\w+)="([^"]*)"', marker.group(1))) if marker else {}
        css = _shadowify(_re.search(r'<style>(.*?)</style>', doc, _re.S).group(1))
        body = _re.search(r'<body>(.*?)</body>', doc, _re.S).group(1)
        cards.append({
            "group": attrs.get("group", "Components"),
            "name": attrs.get("name", rel),
            "subtitle": attrs.get("subtitle", ""),
            "path": rel,
            "html": f"<style>{css}</style>{body}",
        })

    groups = []
    for c in cards:
        if not groups or groups[-1][0] != c["group"]:
            groups.append((c["group"], []))
        groups[-1][1].append(c)

    sections = ""
    idx = 0
    for gname, items in groups:
        tiles = ""
        for c in items:
            tiles += f"""<figure class="tile">
<figcaption class="chrome">
  <div class="cn">{_html.escape(c['name'])}</div>
  <div class="cs">{_html.escape(c['subtitle'])}</div>
  <div class="cp">{_html.escape(c['path'])}</div>
</figcaption>
<div class="stage"><div class="mount" data-i="{idx}"></div></div>
</figure>"""
            idx += 1
        sections += f"""<section class="grp">
<h2 class="ghead"><span>{_html.escape(gname)}</span><i>{len(items)}</i></h2>
<div class="tiles">{tiles}</div>
</section>"""

    payload = "\n".join(
        f'<script type="text/html" id="src{i}">{c["html"]}</script>'
        for i, c in enumerate(cards)
    )

    inner = f"""<title>NITRO Design System — contact sheet</title>
<style>
:root{{
  --ground:#fbfcfd; --frame:#ffffff; --sunk:#f2f4f8;
  --line:#dfe3e9; --line-soft:#eceff4;
  --ink:#111419; --muted:#5c6472; --faint:#8b94a3;
  --accent:#1f4fd8;
  --sans:"Segoe UI",-apple-system,BlinkMacSystemFont,system-ui,sans-serif;
  --mono:"Cascadia Code","SF Mono",ui-monospace,Menlo,monospace;
}}
@media (prefers-color-scheme:dark){{
  :root:not([data-theme="light"]){{
    --ground:#0e1116; --frame:#171b21; --sunk:#1e232b;
    --line:#272d36; --line-soft:#1f242c;
    --ink:#e9edf3; --muted:#98a1b2; --faint:#6d7686;
    --accent:#7ba0f7;
  }}
}}
:root[data-theme="dark"]{{
  --ground:#0e1116; --frame:#171b21; --sunk:#1e232b;
  --line:#272d36; --line-soft:#1f242c;
  --ink:#e9edf3; --muted:#98a1b2; --faint:#6d7686;
  --accent:#7ba0f7;
}}
*,*::before,*::after{{box-sizing:border-box}}
body{{
  margin:0;background:var(--ground);color:var(--ink);
  font-family:var(--sans);font-size:15px;line-height:1.55;
  -webkit-font-smoothing:antialiased;
}}
.page{{max-width:1180px;margin:0 auto;padding:52px 32px 80px}}

header{{border-bottom:1px solid var(--line);padding-bottom:26px;margin-bottom:8px}}
.eyebrow{{font-family:var(--mono);font-size:11px;letter-spacing:.13em;
  text-transform:uppercase;color:var(--accent);margin:0 0 12px}}
h1{{font-size:clamp(30px,4.4vw,42px);font-weight:640;letter-spacing:-.028em;
  line-height:1.08;margin:0 0 12px;text-wrap:balance;max-width:20ch}}
.lede{{font-size:16px;color:var(--muted);margin:0;max-width:64ch}}
.meta{{display:flex;flex-wrap:wrap;gap:0;margin-top:26px;
  border:1px solid var(--line);border-radius:8px;overflow:hidden;background:var(--frame)}}
.meta div{{flex:1 1 132px;padding:13px 17px;border-right:1px solid var(--line)}}
.meta div:last-child{{border-right:none}}
.meta dt{{font-size:10.5px;letter-spacing:.1em;text-transform:uppercase;
  color:var(--faint);font-weight:650;margin:0 0 3px}}
.meta dd{{margin:0;font-size:15px;font-weight:600;font-variant-numeric:tabular-nums}}
.meta dd small{{font-weight:400;color:var(--muted);font-size:13px}}

.grp{{margin-top:46px}}
.ghead{{display:flex;align-items:center;gap:11px;margin:0 0 18px;
  font-size:12px;font-weight:700;letter-spacing:.11em;text-transform:uppercase;
  color:var(--ink)}}
.ghead::after{{content:"";flex:1;height:1px;background:var(--line)}}
.ghead i{{order:3;font-style:normal;font-family:var(--mono);font-size:11px;
  color:var(--faint);letter-spacing:.04em}}

.tiles{{display:grid;grid-template-columns:repeat(auto-fill,minmax(452px,1fr));gap:20px}}
@media (max-width:560px){{.tiles{{grid-template-columns:1fr}}}}
.tile{{margin:0;background:var(--frame);border:1px solid var(--line);
  border-radius:9px;overflow:hidden;display:flex;flex-direction:column}}
.chrome{{padding:13px 16px;border-bottom:1px solid var(--line-soft);background:var(--frame)}}
.cn{{font-size:14.5px;font-weight:650;letter-spacing:-.008em}}
.cs{{font-size:12.5px;color:var(--muted);margin-top:1px}}
.cp{{font-family:var(--mono);font-size:10.5px;color:var(--faint);margin-top:7px}}
.stage{{background:var(--sunk);overflow:hidden;position:relative;
  border-top:1px solid var(--line-soft)}}
.mount{{transform-origin:0 0;width:940px}}

footer{{margin-top:56px;padding-top:24px;border-top:1px solid var(--line);
  font-size:13.5px;color:var(--muted)}}
footer h3{{font-size:13px;font-weight:700;letter-spacing:.07em;text-transform:uppercase;
  color:var(--ink);margin:0 0 10px}}
footer ol{{margin:0;padding-left:19px}}
footer li{{margin-bottom:6px}}
footer code{{font-family:var(--mono);font-size:12px;background:var(--sunk);
  padding:1.5px 5px;border-radius:4px}}
</style>
<div class="page">
<header>
  <p class="eyebrow">NOD IT Request Operations</p>
  <h1>NITRO Design System</h1>
  <p class="lede">Every card in the Claude Design bundle, rendered at true size.
  The status strings, governance paths, and role names below are normative — they come from
  the Solution Design Document and the Power Apps source, not from this page.</p>
  <dl class="meta">
    <div><dt>Components</dt><dd>{len(cards)}</dd></div>
    <div><dt>Groups</dt><dd>{len(groups)}</dd></div>
    <div><dt>Statuses</dt><dd>6 <small>lifecycle</small></dd></div>
    <div><dt>Paths</dt><dd>3 <small>governance</small></dd></div>
    <div><dt>Roles</dt><dd>5</dd></div>
  </dl>
</header>
{sections}
<footer>
  <h3>Getting this into Claude Design</h3>
  <ol>
    <li>Run <code>python3 design/build.py</code> to regenerate <code>design/dist/</code>.</li>
    <li>Upload the contents of <code>design/dist/</code> to a design-system project.
        Each file's first line carries its <code>@dsCard</code> marker, so the pane
        builds its own card index — no manual registration.</li>
    <li>Edit values in <code>design/build.py</code>, never in the generated files.</li>
  </ol>
</footer>
</div>
{payload}
<script>
document.querySelectorAll(".mount").forEach(function(m){{
  var src = document.getElementById("src" + m.dataset.i).textContent;
  m.attachShadow({{mode:"open"}}).innerHTML = src;
}});
function fit(){{
  document.querySelectorAll(".mount").forEach(function(m){{
    var stage = m.parentElement;
    var s = stage.clientWidth / 940;
    m.style.transform = "scale(" + s + ")";
    var inner = m.shadowRoot.querySelector(".wrap");
    var h = inner ? inner.getBoundingClientRect().height / s : 0;
    stage.style.height = Math.round((h + 56) * s) + "px";
  }});
}}
window.addEventListener("load", fit);
window.addEventListener("resize", fit);
setTimeout(fit, 60);
</script>
"""
    standalone = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
                  '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
                  + inner.replace("</style>\n<div class=\"page\">", "</style>\n</head>\n<body>\n<div class=\"page\">", 1)
                  + "</body>\n</html>\n")
    return standalone, inner


def main():
    for rel, fn in PAGES:
        out = DIST / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(fn())
        print(f"  {rel}")
    standalone, inner = contact_sheet()
    (ROOT / "preview.html").write_text(standalone)
    (ROOT / "preview.artifact.html").write_text(inner)
    print("  ../preview.html           (contact sheet, standalone)")
    print("  ../preview.artifact.html  (same, for Artifact publish)")
    print(f"\n{len(PAGES)} previews → {DIST}")


if __name__ == "__main__":
    main()
