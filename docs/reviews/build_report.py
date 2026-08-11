#!/usr/bin/env python3
"""
Render the Copilot Studio configuration review into distributable formats.

    python3 docs/reviews/build_report.py

Source of truth is the Markdown review; this script parses its finding
tables and emits:

    <review>.html           standalone, self-contained, filterable
    <review>.artifact.html  same page, shaped for an Artifact publish
    design-cards/*.html     @dsCard previews for Claude Design

PDF is produced separately (see the --pdf note in the README).

Nothing here invents content. If a finding is not in the Markdown table,
it does not appear in the output.
"""

import html
import json
import pathlib
import re
import sys
from collections import Counter

HERE = pathlib.Path(__file__).resolve().parent
SRC = HERE / "copilot-studio-yaml-review-2026-08-11.md"
SLUG = SRC.stem

SEV_ORDER = {"High": 0, "Med": 1, "Low": 2}
SEV_FULL = {"High": "High", "Med": "Medium", "Low": "Low"}

ROW_RE = re.compile(
    r"^\| ([A-Z]{1,2}-[HML]\d+|CC-\d+) \| (High|Med|Low) \| (BP|NITRO) \| "
    r"(.*?) \| (.*?) \| (.*?) \|\s*$",
    re.M,
)
SEC_RE = re.compile(r"^## (\d+)\. (.+?)$", re.M)


# --- parse -----------------------------------------------------------

def parse():
    md = SRC.read_text()

    # Line counts per file, lifted from the "Files reviewed" table.
    lines = {}
    for m in re.finditer(r"^\| \d+ \| `([^`]+)` \| ([\d,]+) \|", md, re.M):
        lines[m.group(1)] = int(m.group(2).replace(",", ""))

    bounds = [(m.start(), m.group(1), m.group(2)) for m in SEC_RE.finditer(md)]
    bounds.append((len(md), None, None))

    sections = []
    for i in range(len(bounds) - 1):
        start, num, title = bounds[i]
        chunk = md[start:bounds[i + 1][0]]
        name = re.sub(r"`", "", title).strip()
        findings = []
        for fid, sev, cat, issue, loc, fix in ROW_RE.findall(chunk):
            findings.append({
                "id": fid, "sev": sev, "cat": cat,
                "issue": issue.strip(), "loc": loc.strip(), "fix": fix.strip(),
            })
        findings.sort(key=lambda f: (SEV_ORDER[f["sev"]], f["id"]))
        if findings:
            sections.append({
                "num": int(num), "name": name,
                "lines": lines.get(name), "findings": findings,
                "cross": name.lower().startswith("cross"),
            })

    # Narrative blocks quoted verbatim from the review's Summary.
    prio = re.findall(
        r"^\*\*(\d) — (.+?)\*\*\s*(.+?)(?=\n\n)", md, re.M | re.S
    )
    warn = re.search(r"^> \*\*⚠ (.+?)\*\* (.+?)(?=\n\n)", md, re.M | re.S)

    return sections, prio, warn


# --- inline markdown -------------------------------------------------

def md_inline(s):
    s = html.escape(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", s)
    s = s.replace("&lt;br&gt;", "<br>")
    return s


# --- the call graph, drawn rather than described ---------------------

CALL_GRAPH = """
<svg class="graph" viewBox="0 0 880 244" role="img"
     aria-label="Topic call graph: Initiate calls Discover, which calls Classify, which
     calls Validate. Validate's No-branch calls Submit; its Yes-branch is a dead end.
     Submit calls the audit package topic, and also calls back into Discover as a repair
     path, forming a cycle that creates a duplicate Dataverse record.">
  <defs>
    <marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7"
            orient="auto-start-reverse">
      <path d="M0,0 L10,5 L0,10 z" class="ahead"/>
    </marker>
    <marker id="ahw" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7"
            orient="auto-start-reverse">
      <path d="M0,0 L10,5 L0,10 z" class="ahead-warn"/>
    </marker>
  </defs>

  <g class="edges">
    <path d="M112,52 H136"   marker-end="url(#ah)"/>
    <path d="M252,52 H276"   marker-end="url(#ah)"/>
    <path d="M384,52 H408"   marker-end="url(#ah)"/>
    <path d="M516,52 H556"   marker-end="url(#ah)" class="dead"/>
    <path d="M464,74 V166"   marker-end="url(#ah)"/>
    <path d="M516,192 H544"  marker-end="url(#ah)"/>
    <path d="M412,192 H120 V100 H196 V78" marker-end="url(#ahw)" class="warn"/>
  </g>

  <g class="nodes">
    <rect x="8"   y="30"  width="104" height="44" rx="6"/>
    <rect x="140" y="30"  width="112" height="44" rx="6" class="hot"/>
    <rect x="280" y="30"  width="104" height="44" rx="6"/>
    <rect x="412" y="30"  width="104" height="44" rx="6"/>
    <rect x="412" y="170" width="104" height="44" rx="6" class="hot"/>
    <rect x="548" y="170" width="120" height="44" rx="6"/>
  </g>

  <g class="lbl">
    <text x="60"  y="49">Initiate</text><text x="60"  y="63" class="sm">entry point</text>
    <text x="196" y="49">Discover</text><text x="196" y="63" class="sm">CaptureNeed</text>
    <text x="332" y="49">Classify</text><text x="332" y="63" class="sm">Untitled</text>
    <text x="464" y="49">Validate</text><text x="464" y="63" class="sm">Untitled_uOl</text>
    <text x="464" y="189">Submit</text><text x="464" y="203" class="sm">Untitled_Jsa</text>
    <text x="608" y="189">Audit package</text><text x="608" y="203" class="sm">writes nothing</text>
  </g>

  <text x="566" y="49"  class="dead-lbl">✕ &#8220;Yes&#8221; ends here</text>
  <text x="566" y="63"  class="sm dead-lbl">V-H1</text>
  <text x="266" y="176" class="warn-lbl">repair path → duplicate Dataverse record</text>
  <text x="266" y="161" class="sm warn-lbl">S-H5 · S-H6</text>
</svg>
"""


# --- page ------------------------------------------------------------

CSS = """
:root{
  --ground:#ffffff; --frame:#ffffff; --sunk:#f4f4f5; --sunk2:#ebebed;
  --line:#e3e3e6; --line-soft:#efeff1;
  --ink:#09090b; --muted:#52525b; --faint:#9b9ba3;
  --hi:#b3200f; --hi-bg:#fdeceb; --hi-line:#f2c9c5;
  --md:#9a5b00; --md-bg:#fdf3e2; --md-line:#f0dcb6;
  --lo:#55555f; --lo-bg:#f1f1f3; --lo-line:#dededf;
  --sans:ui-sans-serif,-apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;
  --mono:ui-monospace,"SF Mono","Cascadia Code",Menlo,Consolas,monospace;
}
@media (prefers-color-scheme:dark){
  :root:not([data-theme="light"]){
    --ground:#0a0a0b; --frame:#131316; --sunk:#17171a; --sunk2:#202024;
    --line:#28282e; --line-soft:#1e1e22;
    --ink:#fafafa; --muted:#a1a1aa; --faint:#6b6b74;
    --hi:#f98b7d; --hi-bg:#2a1310; --hi-line:#4a221c;
    --md:#e8b45f; --md-bg:#291d09; --md-line:#463314;
    --lo:#a1a1aa; --lo-bg:#1d1d21; --lo-line:#2e2e34;
  }
}
:root[data-theme="dark"]{
  --ground:#0a0a0b; --frame:#131316; --sunk:#17171a; --sunk2:#202024;
  --line:#28282e; --line-soft:#1e1e22;
  --ink:#fafafa; --muted:#a1a1aa; --faint:#6b6b74;
  --hi:#f98b7d; --hi-bg:#2a1310; --hi-line:#4a221c;
  --md:#e8b45f; --md-bg:#291d09; --md-line:#463314;
  --lo:#a1a1aa; --lo-bg:#1d1d21; --lo-line:#2e2e34;
}
*,*::before,*::after{box-sizing:border-box}
body{margin:0;background:var(--ground);color:var(--ink);font-family:var(--sans);
  font-size:15px;line-height:1.55;-webkit-font-smoothing:antialiased}
.page{max-width:1140px;margin:0 auto;padding:48px 28px 90px}
code{font-family:var(--mono);font-size:.86em;background:var(--sunk);
  padding:1px 5px;border-radius:4px;white-space:nowrap}
em{font-style:italic}

/* header */
.eyebrow{font-family:var(--mono);font-size:11px;letter-spacing:.14em;text-transform:uppercase;
  color:var(--muted);margin:0 0 14px}
h1{font-size:clamp(32px,5vw,48px);font-weight:660;letter-spacing:-.032em;line-height:1.04;
  margin:0 0 14px;text-wrap:balance;max-width:17ch}
.lede{font-size:16.5px;color:var(--muted);margin:0;max-width:66ch}
.facts{display:flex;flex-wrap:wrap;gap:0;margin:28px 0 0;border:1px solid var(--line);
  border-radius:9px;overflow:hidden}
.facts div{flex:1 1 150px;padding:12px 16px;border-right:1px solid var(--line)}
.facts div:last-child{border-right:none}
.facts dt{font-size:10.5px;letter-spacing:.1em;text-transform:uppercase;color:var(--faint);
  font-weight:650;margin:0 0 2px}
.facts dd{margin:0;font-size:14.5px;font-weight:600;font-family:var(--mono)}

/* severity summary */
.sum{display:grid;grid-template-columns:repeat(auto-fit,minmax(168px,1fr));gap:14px;margin-top:38px}
.sv{border:1px solid var(--line);border-radius:9px;padding:16px 18px;background:var(--frame)}
.sv .n{font-size:38px;font-weight:680;letter-spacing:-.035em;line-height:1;
  font-variant-numeric:tabular-nums}
.sv .k{font-size:11.5px;letter-spacing:.09em;text-transform:uppercase;font-weight:650;
  margin-top:7px;color:var(--muted)}
.sv.h .n{color:var(--hi)} .sv.m .n{color:var(--md)} .sv.l .n{color:var(--lo)}
.bar{display:flex;height:7px;border-radius:4px;overflow:hidden;margin-top:16px;background:var(--sunk)}
.bar i{display:block}
.bar .bh{background:var(--hi)} .bar .bm{background:var(--md)} .bar .bl{background:var(--lo)}

/* priorities */
h2{font-size:12px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;
  color:var(--ink);margin:52px 0 16px;display:flex;align-items:center;gap:12px}
h2::after{content:"";flex:1;height:1px;background:var(--line)}
.prio{display:flex;flex-direction:column;gap:12px}
.pr{display:flex;gap:16px;border:1px solid var(--line);border-radius:9px;padding:17px 19px;
  background:var(--frame)}
.pr .rank{font-family:var(--mono);font-size:12px;font-weight:700;color:var(--faint);
  flex:none;width:22px;padding-top:2px}
.pr h3{margin:0 0 5px;font-size:15.5px;font-weight:650;letter-spacing:-.012em}
.pr p{margin:0;font-size:14px;color:var(--muted)}
.warnbox{border:1px solid var(--md-line);background:var(--md-bg);border-radius:9px;
  padding:15px 18px;margin-top:14px;font-size:14px}
.warnbox strong{color:var(--md)}

/* graph */
.graphwrap{border:1px solid var(--line);border-radius:9px;background:var(--frame);
  padding:14px 10px;overflow-x:auto}
.graph{display:block;width:100%;min-width:720px;height:auto}
.graph .nodes rect{fill:var(--sunk);stroke:var(--line);stroke-width:1}
.graph .nodes rect.hot{fill:var(--md-bg);stroke:var(--md-line)}
.graph .lbl text{fill:var(--ink);font-family:var(--sans);font-size:12.5px;font-weight:620;
  text-anchor:middle}
.graph .lbl text.sm{fill:var(--faint);font-family:var(--mono);font-size:9.5px;font-weight:400}
.graph .edges path{fill:none;stroke:var(--faint);stroke-width:1.4}
.graph .edges path.warn{stroke:var(--md);stroke-width:1.8}
.graph .edges path.dead{stroke:var(--hi);stroke-dasharray:4 3}
.graph .ahead{fill:var(--faint)} .graph .ahead-warn{fill:var(--md)}
.graph .warn-lbl{fill:var(--md);font-family:var(--sans);font-size:11.5px;font-weight:640;
  text-anchor:middle}
.graph .dead-lbl{fill:var(--hi);font-family:var(--sans);font-size:11.5px;font-weight:640;
  text-anchor:start}
.graph text.sm.warn-lbl,.graph text.sm.dead-lbl{font-family:var(--mono);font-size:9.5px;
  font-weight:400}

/* toolbar */
.bar-tools{position:sticky;top:0;z-index:20;background:var(--ground);
  border-bottom:1px solid var(--line);padding:12px 0;margin:44px 0 0;
  display:flex;flex-wrap:wrap;gap:10px;align-items:center}
.chip{font:inherit;font-size:12.5px;font-weight:620;padding:5px 13px;border-radius:999px;
  border:1px solid var(--line);background:var(--frame);color:var(--muted);cursor:pointer}
.chip[aria-pressed="true"]{background:var(--sunk2);color:var(--ink);border-color:var(--faint)}
.chip.h[aria-pressed="true"]{background:var(--hi-bg);color:var(--hi);border-color:var(--hi-line)}
.chip.m[aria-pressed="true"]{background:var(--md-bg);color:var(--md);border-color:var(--md-line)}
.chip.l[aria-pressed="true"]{background:var(--lo-bg);color:var(--lo);border-color:var(--lo-line)}
.chip:focus-visible,#q:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
#q{font:inherit;font-size:13px;padding:6px 12px;border-radius:7px;border:1px solid var(--line);
  background:var(--frame);color:var(--ink);min-width:210px;flex:1 1 210px;max-width:340px}
#q::placeholder{color:var(--faint)}
.count{font-family:var(--mono);font-size:12px;color:var(--faint);margin-left:auto}

/* files */
.file{margin-top:34px;border:1px solid var(--line);border-radius:10px;overflow:hidden;
  background:var(--frame);scroll-margin-top:66px}
h2{scroll-margin-top:66px}
.fhead{padding:14px 18px;border-bottom:1px solid var(--line-soft);display:flex;
  flex-wrap:wrap;gap:10px;align-items:baseline}
.fname{font-family:var(--mono);font-size:14px;font-weight:620;letter-spacing:-.01em}
.fmeta{font-size:12px;color:var(--faint);font-family:var(--mono)}
.pips{margin-left:auto;display:flex;gap:5px;align-items:center}
.pip{font-family:var(--mono);font-size:11px;font-weight:650;padding:2px 8px;border-radius:5px}
.pip.h{background:var(--hi-bg);color:var(--hi)}
.pip.m{background:var(--md-bg);color:var(--md)}
.pip.l{background:var(--lo-bg);color:var(--lo)}
.rows{display:flex;flex-direction:column}
.f{display:grid;grid-template-columns:74px 1fr 132px;gap:0 16px;padding:14px 18px 14px 16px;
  border-top:1px solid var(--line-soft);border-left:3px solid transparent}
.f:first-child{border-top:none}
.f.h{border-left-color:var(--hi)} .f.m{border-left-color:var(--md)}
.f.l{border-left-color:var(--lo-line)}
.f .id{font-family:var(--mono);font-size:11.5px;font-weight:650;letter-spacing:.02em}
.f.h .id{color:var(--hi)} .f.m .id{color:var(--md)} .f.l .id{color:var(--lo)}
.f .tag{display:block;font-family:var(--mono);font-size:9.5px;color:var(--faint);
  margin-top:3px;letter-spacing:.05em}
.f .issue{font-size:14px}
.f .fix{font-size:13px;color:var(--muted);margin-top:7px;padding-top:7px;
  border-top:1px dashed var(--line)}
.f .fix b{font-family:var(--mono);font-size:9.5px;letter-spacing:.08em;color:var(--faint);
  text-transform:uppercase;font-weight:650;display:block;margin-bottom:2px}
.f .loc{font-family:var(--mono);font-size:11.5px;color:var(--faint);text-align:right}
@media (max-width:720px){
  .f{grid-template-columns:1fr;gap:6px}
  .f .loc{text-align:left}
}
.empty{padding:30px 18px;text-align:center;color:var(--faint);font-size:14px}

footer{margin-top:60px;padding-top:22px;border-top:1px solid var(--line);
  font-size:13px;color:var(--faint)}
footer a{color:var(--muted)}

@media print{
  .bar-tools{display:none}
  .page{max-width:none;padding:0}
  .file,.pr,.sv,.graphwrap{break-inside:avoid}
  .f{break-inside:avoid}
  h2{break-after:avoid}
}
"""

SCRIPT = """
(function(){
  var on = {High:true, Med:true, Low:true};
  var chips = [].slice.call(document.querySelectorAll(".chip"));
  var q = document.getElementById("q");
  var out = document.getElementById("count");
  var rows = [].slice.call(document.querySelectorAll(".f"));

  function apply(){
    var t = (q.value || "").trim().toLowerCase();
    var shown = 0;
    rows.forEach(function(r){
      var ok = on[r.dataset.sev] && (!t || r.dataset.hay.indexOf(t) > -1);
      r.hidden = !ok;
      if (ok) shown++;
    });
    document.querySelectorAll(".file").forEach(function(f){
      var any = f.querySelector(".f:not([hidden])");
      f.hidden = !any;
      var e = f.querySelector(".empty");
      if (e) e.hidden = !!any;
    });
    out.textContent = shown + " of " + rows.length + " findings";
  }

  chips.forEach(function(c){
    c.addEventListener("click", function(){
      var s = c.dataset.sev;
      on[s] = !on[s];
      c.setAttribute("aria-pressed", on[s] ? "true" : "false");
      apply();
    });
  });
  q.addEventListener("input", apply);
  apply();
})();
"""


def build_body(sections, prio, warn):
    counts = Counter(f["sev"] for s in sections for f in s["findings"])
    total = sum(counts.values())
    pct = {k: (counts[k] / total * 100) for k in counts}

    files = [s for s in sections if not s["cross"]]
    cross = [s for s in sections if s["cross"]]

    # priorities
    pr_html = ""
    for rank, head, para in prio[:3]:
        para = re.sub(r"\s+", " ", para).strip()
        pr_html += (f'<div class="pr"><div class="rank">{rank}</div><div>'
                    f'<h3>{md_inline(head)}</h3><p>{md_inline(para)}</p></div></div>')

    warn_html = ""
    if warn:
        wt = re.sub(r"\s+", " ", warn.group(2)).strip()
        warn_html = (f'<div class="warnbox"><strong>⚠ {md_inline(warn.group(1))}</strong> '
                     f'{md_inline(wt)}</div>')

    def section(s):
        c = Counter(f["sev"] for f in s["findings"])
        pips = "".join(
            f'<span class="pip {k.lower()[0]}">{c[k]} {k}</span>'
            for k in ("High", "Med", "Low") if c[k]
        )
        meta = f'{s["lines"]} lines' if s["lines"] else f'{len(s["findings"])} findings'
        rows = ""
        for f in s["findings"]:
            k = f["sev"].lower()[0]
            hay = html.escape(
                " ".join([f["id"], f["sev"], f["cat"], f["issue"], f["loc"], f["fix"]]).lower(),
                quote=True,
            )
            rows += f"""<div class="f {k}" data-sev="{f['sev']}" data-hay="{hay}">
<div><span class="id">{f['id']}</span><span class="tag">{f['cat']}</span></div>
<div><div class="issue">{md_inline(f['issue'])}</div>
<div class="fix"><b>Fix</b>{md_inline(f['fix'])}</div></div>
<div class="loc">{md_inline(f['loc'])}</div></div>"""
        title = s["name"] if s["cross"] else s["name"]
        return f"""<section class="file">
<div class="fhead"><span class="fname">{html.escape(title)}</span>
<span class="fmeta">{meta}</span><span class="pips">{pips}</span></div>
<div class="rows">{rows}<div class="empty" hidden>No findings match the current filter.</div></div>
</section>"""

    return f"""<div class="page">
<header>
<p class="eyebrow">NITRO · Copilot Studio Agent · branch <code>Topics</code></p>
<h1>Configuration review</h1>
<p class="lede">Nine topic definitions audited against Copilot Studio best practice and the
NITRO Solution Design Document. All nine are valid YAML and every dialog reference resolves —
the defects are in flow logic, variable plumbing, and alignment with the document. None of the
High findings would be caught by a linter.</p>
<dl class="facts">
  <div><dt>Reviewed</dt><dd>2026-08-11</dd></div>
  <div><dt>Files</dt><dd>9</dd></div>
  <div><dt>Lines</dt><dd>1,593</dd></div>
  <div><dt>Findings</dt><dd>{total}</dd></div>
  <div><dt>Commit</dt><dd>4b9403e</dd></div>
</dl>
</header>

<div class="sum">
  <div class="sv h"><div class="n">{counts['High']}</div><div class="k">High</div></div>
  <div class="sv m"><div class="n">{counts['Med']}</div><div class="k">Medium</div></div>
  <div class="sv l"><div class="n">{counts['Low']}</div><div class="k">Low</div></div>
</div>
<div class="bar">
  <i class="bh" style="width:{pct['High']:.1f}%"></i>
  <i class="bm" style="width:{pct['Med']:.1f}%"></i>
  <i class="bl" style="width:{pct['Low']:.1f}%"></i>
</div>

<h2>Fix in order</h2>
<div class="prio">{pr_html}</div>
{warn_html}

<h2>Topic call graph</h2>
<div class="graphwrap">{CALL_GRAPH}</div>

<div class="bar-tools">
  <button class="chip h" data-sev="High" aria-pressed="true">High {counts['High']}</button>
  <button class="chip m" data-sev="Med" aria-pressed="true">Medium {counts['Med']}</button>
  <button class="chip l" data-sev="Low" aria-pressed="true">Low {counts['Low']}</button>
  <input id="q" type="search" placeholder="Filter findings…" aria-label="Filter findings">
  <span class="count" id="count"></span>
</div>

{''.join(section(s) for s in files)}

<h2>Cross-cutting</h2>
{''.join(section(s) for s in cross)}

<footer>
Generated from <code>docs/reviews/{SLUG}.md</code> by <code>build_report.py</code>.
The Markdown is the source of truth — regenerate rather than editing this page.
</footer>
</div>"""


# --- Claude Design cards ---------------------------------------------
# Kept in their own directory so they can be uploaded to a review project
# without mixing into the NITRO design system in design/dist/.

def design_cards(sections, prio, warn):
    counts = Counter(f["sev"] for s in sections for f in s["findings"])
    total = sum(counts.values())
    pct = {k: counts[k] / total * 100 for k in counts}

    def card(group, name, subtitle, inner):
        return (f'<!-- @dsCard group="{group}" name="{name}" subtitle="{subtitle}" -->\n'
                f'<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
                f'<meta name="viewport" content="width=device-width,initial-scale=1">\n'
                f'<title>NITRO review — {name}</title>\n<style>{CSS}</style>\n</head>\n'
                f'<body>\n<div class="page" style="padding:28px 24px">{inner}</div>\n'
                f'</body>\n</html>\n')

    out = {}

    out["severity.html"] = card(
        "Review", "Severity overview", f"{total} findings · 9 files · 1,593 lines",
        f"""<p class="eyebrow">Copilot Studio configuration review · 2026-08-11</p>
<h1 style="font-size:30px;max-width:20ch">Configuration review</h1>
<p class="lede" style="font-size:15px">All nine topics are valid YAML and every dialog
reference resolves. None of the High findings would be caught by a linter.</p>
<div class="sum" style="margin-top:26px">
<div class="sv h"><div class="n">{counts['High']}</div><div class="k">High</div></div>
<div class="sv m"><div class="n">{counts['Med']}</div><div class="k">Medium</div></div>
<div class="sv l"><div class="n">{counts['Low']}</div><div class="k">Low</div></div>
</div>
<div class="bar"><i class="bh" style="width:{pct['High']:.1f}%"></i>
<i class="bm" style="width:{pct['Med']:.1f}%"></i>
<i class="bl" style="width:{pct['Low']:.1f}%"></i></div>""")

    pr = ""
    for rank, head, para in prio[:3]:
        para = re.sub(r"\s+", " ", para).strip()
        pr += (f'<div class="pr"><div class="rank">{rank}</div><div>'
               f'<h3>{md_inline(head)}</h3><p>{md_inline(para)}</p></div></div>')
    wb = ""
    if warn:
        wt = re.sub(r"\s+", " ", warn.group(2)).strip()
        wb = (f'<div class="warnbox"><strong>⚠ {md_inline(warn.group(1))}</strong> '
              f'{md_inline(wt)}</div>')
    out["fix-order.html"] = card(
        "Review", "Fix in order", "Top 3 priorities and the sequencing constraint",
        f'<h2 style="margin-top:0">Fix in order</h2><div class="prio">{pr}</div>{wb}')

    out["call-graph.html"] = card(
        "Review", "Topic call graph", "Dead end and duplicate-record cycle",
        f'<h2 style="margin-top:0">Topic call graph</h2>'
        f'<div class="graphwrap">{CALL_GRAPH}</div>'
        f'<p class="lede" style="font-size:14px;margin-top:14px">Submit\'s repair branch calls '
        f'the full discovery topic, which re-runs the create-request flow. The Validate dead end '
        f'is currently the only thing stopping that cycle.</p>')

    highs = [(s, f) for s in sections for f in s["findings"] if f["sev"] == "High"]
    rows = ""
    for s, f in highs:
        rows += (f'<div class="f h"><div><span class="id">{f["id"]}</span>'
                 f'<span class="tag">{f["cat"]}</span></div>'
                 f'<div><div class="issue">{md_inline(f["issue"])}</div></div>'
                 f'<div class="loc">{md_inline(f["loc"])}</div></div>')
    out["high-findings.html"] = card(
        "Review", "High findings", f"All {len(highs)}, every file",
        f'<h2 style="margin-top:0">High severity · {len(highs)}</h2>'
        f'<section class="file"><div class="rows">{rows}</div></section>')

    return out


def main():
    sections, prio, warn = parse()
    total = sum(len(s["findings"]) for s in sections)
    body = build_body(sections, prio, warn)

    inner = (f'<title>NITRO — Copilot Studio configuration review</title>\n'
             f"<style>{CSS}</style>\n{body}\n<script>{SCRIPT}</script>\n")
    standalone = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
                  '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
                  f'<title>NITRO — Copilot Studio configuration review</title>\n'
                  f"<style>{CSS}</style>\n</head>\n<body>\n{body}\n"
                  f"<script>{SCRIPT}</script>\n</body>\n</html>\n")

    (HERE / f"{SLUG}.html").write_text(standalone)
    (HERE / f"{SLUG}.artifact.html").write_text(inner)

    # machine-readable, for anyone who wants to load findings into a tracker
    (HERE / f"{SLUG}.json").write_text(json.dumps(
        {"source": SRC.name, "reviewed": "2026-08-11", "branch": "Topics",
         "commit": "4b9403e", "total": total, "sections": sections},
        indent=2))

    cards = design_cards(sections, prio, warn)
    cdir = HERE / "design-cards"
    cdir.mkdir(exist_ok=True)
    for fn, content in cards.items():
        (cdir / fn).write_text(content)

    print(f"  {SLUG}.html")
    print(f"  {SLUG}.artifact.html")
    print(f"  {SLUG}.json")
    for fn in cards:
        print(f"  design-cards/{fn}")
    print(f"\n{total} findings across {len(sections)} sections")


if __name__ == "__main__":
    sys.exit(main())
