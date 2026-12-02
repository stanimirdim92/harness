#!/usr/bin/env python3
"""Generate docs/harness-map.html from the harness's own sources.

The map used to be drawn by hand and stamped with a commit. It went stale
within weeks (six personas when there were seven, Sonnet 5 after the 5.5
upgrade, nineteen skills after one was dropped) while still reading as
authoritative. Every fact on the page now comes from a file that owns it:

    personas      claude/agents/*.md frontmatter
    pipeline      claude/commands/*.md frontmatter + persona mentions
    boot          claude/AGENTS.md rules, settings.json pins
    enforcement   settings.json hooks + agent-scoped hooks, hook headers
    references    claude/references/**.md first heading
    skills        claude/skills/*/SKILL.md + Codex openai.yaml policy
    self-tests    .github/workflows/ci.yml steps and their comments
    run tools     tools/run/* header comments
    records       docs/adr/*.md

The output is deterministic: no timestamps, no commit ids, sorted inputs.
`--check` exits 1 when the committed page differs from a fresh render, which
is how CI keeps it current (docs/adr/0069).

    python3 tools/checks/harness-map.py           # rewrite docs/harness-map.html
    python3 tools/checks/harness-map.py --check   # fail if it is stale
"""
import argparse
import html
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLAUDE = ROOT / 'claude'
CODEX = ROOT / 'codex'
OUT = ROOT / 'docs/harness-map.html'

# The gate order is design, not data: no file states it as a list. Everything
# else on a stage card is read from the command file. Intake is a skill, not
# a command, so its card is read from the skill file instead.
PIPELINE = ['intake', 'spec', 'plan', 'build', 'test', 'review', 'release']
HUMAN_GATE_AFTER = {'spec': 'approve spec', 'plan': 'approve plan', 'release': 'push / merge'}
# Every stage runs on every ticket. /test runs on every production change and
# skips only the exempt kinds in verification-triggers.md (ADR 0104).
STAGE_NOTE = {'test': 'skipped only for docs, test-only, formatting and generated changes'}
# Where a stage sends the ticket back: (from, to, label, file, text). The text
# must still appear in that file (whitespace-normalized), or the page fails to
# build, so a route that is removed cannot stay on the map.
LOOPS = [
    ('plan', 'spec', 'SPEC CONFLICT', 'commands/plan.md', 'SPEC CONFLICT'),
    ('build', 'spec', 'SPEC CONFLICT', 'commands/build.md', 'route it to the human toward `/spec`'),
    ('build', 'plan', 'plan defect', 'commands/build.md', 'routes toward `/plan`'),
    ('test', 'build', 'VERIFY FAIL: fix the code', 'commands/test.md', 'a production fix returns to `/build`'),
    ('test', 'spec', 'the spec does not settle it', 'commands/test.md', 'spec does not settle routes to `/spec`'),
    ('review', 'build', 'BLOCKER / REQUIRED: choose repair after 3 rounds', 'commands/review.md',
     'A ticket-wide count of four or more triggers a decision'),
    ('release', 'build', 'NO-GO: route the repair by risk', 'commands/release.md', 'A production fix returns to `/build`'),
    ('release', 'spec', 'withdraw a requirement', 'commands/release.md',
     'withdrawn from the spec through `/spec` with re-approval'),
]
ROUND_CAP_NOTE = 'After three review rounds /review stops, and you rethink the approach (ADR 0089).'
# What each stage leaves behind. Artifact paths are the ones
# validate-artifact-paths.py guards; the gate words are the commands' own.
STAGE_OUTPUT = {
    'intake': 'docs/tickets/[TICKET]/[TICKET]-intake.md',
    'spec': 'docs/tickets/[TICKET]/[TICKET]-SPEC.md, Status: Draft',
    'plan': 'docs/tickets/[TICKET]/[TICKET]-plan.md + -todo.md',
    'build': 'local commits, task Status: Done',
    'review': 'findings: BLOCKER / REQUIRED / ADVISORY',
    'test': 'VERIFY PASS / NOT REQUIRED / FAIL / BLOCKED',
    'release': 'GO / NO-GO with a rollback plan',
}
INTAKE_SKILL = 'intake'
RUN = ROOT / 'tools/run'


def stage_name(name):
    return 'Intake' if name == 'intake' else f'/{name}'



def no_dash(text):
    """Prose from the sources without its dashes; the page sets no dash in copy. A pair
    of dashes around an aside becomes parentheses, a single dash a colon. Text inside
    backticks is a literal and stays as written."""
    def plain(part):
        part = re.sub(r' (?:—|--) ([^.;:!?()]+?) (?:—|--) ', r' (\1) ', part)
        return re.sub(r' (?:—|--) ', ': ', part)
    return ''.join(part if i % 2 else plain(part) for i, part in enumerate(text.split('`')))


def e(text):
    """Escape for HTML, then render `code` spans the way the sources mean them."""
    return re.sub(r'`([^`]+)`', r'<code>\1</code>', html.escape(no_dash(str(text))))


def literal(text):
    """A string an agent types or greps for, shown whole as code."""
    return '<code>' + html.escape(str(text).replace('`', '')) + '</code>'

NIGHT = ('--color-paper:oklch(15% 0.012 262);--color-paper-2:oklch(20% 0.014 262);--color-paper-3:oklch(11% 0.012 262);'
         '--color-ink:oklch(96% 0.005 250);--color-ink-2:oklch(87% 0.008 250);--color-muted:oklch(72% 0.012 255);'
         '--color-rule:oklch(31% 0.014 262);--color-ink-rule:oklch(60% 0.014 262);'
         '--color-accent:oklch(62% 0.2 264);--color-accent-ink:oklch(15% 0.012 262);--color-focus:oklch(74% 0.14 264);'
         '--color-write:oklch(76% 0.13 264);color-scheme:dark')

CSS = r"""
/* Hallmark · shape: app screen · genre: modern-minimal · theme: Wayfind (deal 2/3, seed generated-reference-map-engineering-9596·7f763b7b·2026-12-02·r0) · redesign: full
 * nav: kept, the section index, with the look picker back · signature: the pipeline as a route board · states: hover, active, focus, selected, pressed, disabled, no match · wayfind: platform, night in dark · looks: Console (first visit), Line, Ledger and five palettes
 * axes: light/mono/cool · posture: committed · contrast: pass · v2.0.0 */
/* Hallmark · pre-emit critique: P3 H4 E4 S4 R4 V4 · weakest: P, a reference page argues nothing; the pipeline leads and the long lists fold */
/* Hallmark · waive 37 · six families in the sheet · each look sets at most three, and a browser loads only the look it shows */
/* Hallmark · dismissed 41 · the Console look sets its text colour on body, in the same look */
/* Hallmark · dismissed F4 · the two ink fills are the chosen tab and the chosen look, selection states, and the page has no primary action */
/* Hallmark · dismissed F1 · the quoted words come from the harness files as written, and several are literal strings an agent types */
/* Layout: a reference manual. A fixed index on the left, one column of
   sections on the right, each opening with a one-line summary, then its tables.
   Every colour, face and size below comes from a token in this first block,
   or from a look's own token block at the end of the sheet. */
:root{
  color-scheme:light dark;
  --space-2xs:4px; --space-xs:8px; --space-sm:12px; --space-md:16px; --space-lg:24px; --space-xl:40px; --space-2xl:64px;
  /* One fixed scale, ratio 1.2 from a 16px body. */
  --text-xs:0.75rem; --text-sm:0.875rem; --text-md:1rem; --text-lg:1.2rem; --text-xl:1.44rem; --text-2xl:1.728rem;
  --container:90rem;
  --color-paper:oklch(95.5% 0.006 250); --color-paper-2:oklch(91% 0.009 250); --color-paper-3:oklch(99.5% 0.005 250);
  --color-ink:oklch(16% 0.014 262); --color-ink-2:oklch(29% 0.014 262); --color-muted:oklch(47% 0.016 260);
  --color-rule:oklch(80% 0.011 250); --color-ink-rule:oklch(34% 0.014 262);
  --color-accent:oklch(51% 0.22 264); --color-accent-2:oklch(81% 0.16 82); --color-accent-ink:oklch(99.5% 0.003 250); --color-focus:oklch(51% 0.22 264);
  /* What the colours mean on this page: who can change files, who only reads, and where you decide. */
  --color-write:var(--color-accent); --color-read:var(--color-ink);
  --color-gate:var(--color-accent-2); --color-gate-ink:oklch(16% 0.014 262); --color-gate-mark:var(--color-accent-2);
  /* Structure a look can turn: the ground under the page, the heavy rule, the plates, the chosen control. */
  --color-ground:var(--color-paper); --color-bar:var(--color-ink);
  --color-plate:var(--color-ink); --color-plate-ink:var(--color-paper);
  --color-pick:var(--color-ink); --color-pick-ink:var(--color-paper);
  --page-image:none; --page-size:auto;
  --font-body:"Chivo Mono",ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace;
  --font-head:var(--font-body); --font-data:var(--font-body);
  --radius:0; --radius-panel:0; --rule-hair:1px; --rule-bar:2px;
  --weight-label:500; --weight-head:800;
}
/* A host page can force light or dark with data-theme on the root element. */
@media (prefers-color-scheme: dark){
  :root:not([data-theme="light"]){__NIGHT__}
}
:root[data-theme="dark"]{__NIGHT__}
:root[data-theme="light"]{color-scheme:light}
*,*::before,*::after{box-sizing:border-box}
[hidden]{display:none!important}
html,body{overflow-x:clip}
html{scrollbar-color:var(--color-muted) var(--color-paper)}
@media (prefers-reduced-motion: no-preference){html{scroll-behavior:smooth}}
body{margin:0;background-color:var(--color-ground);background-image:var(--page-image);background-size:var(--page-size);color:var(--color-ink);font-family:var(--font-body);font-size:var(--text-md);font-variant-numeric:tabular-nums;line-height:1.55;padding:var(--space-lg) var(--space-md) var(--space-2xl)}
::selection{background:var(--color-ink);color:var(--color-paper)}
a{color:inherit;text-decoration-thickness:1px;text-underline-offset:0.16em}
h1,h2,h3,h4{margin:0;font-family:var(--font-head);font-weight:var(--weight-head);font-synthesis:none;line-height:1.1;text-wrap:balance;overflow-wrap:break-word;min-width:0}
h1{font-size:var(--text-2xl);letter-spacing:-0.03em}
h2{font-size:var(--text-xl);letter-spacing:-0.03em}
h3{font-size:var(--text-lg);letter-spacing:-0.02em}
h4{font-size:var(--text-md)}
b{font-weight:var(--weight-head)}
p{margin:0;max-width:75ch;text-wrap:pretty}
ul,ol{margin:0;padding:0;list-style:none}
code,.id{font-family:var(--font-data);font-size:var(--text-sm);overflow-wrap:anywhere}
code{background:var(--color-paper-2);padding:0 var(--space-2xs)}
button,input{font:inherit}
:focus-visible{outline:2px solid var(--color-focus);outline-offset:2px}
button:disabled,input:disabled{color:var(--color-muted);border-color:var(--color-rule);cursor:not-allowed}
.layout{max-width:var(--container);margin-inline:auto;display:grid;grid-template-columns:14rem minmax(0,1fr);gap:var(--space-xl)}

/* index */
nav.index{position:sticky;top:var(--space-lg);align-self:start;display:flex;flex-direction:column;font-size:var(--text-sm)}
nav.index strong{font-weight:var(--weight-head);padding:var(--space-2xs) 0;margin-bottom:var(--space-xs);border-bottom:var(--rule-bar) solid var(--color-bar)}
nav.index a{text-decoration:none;color:var(--color-ink-2);padding:var(--space-2xs) var(--space-xs);display:flex;justify-content:space-between;gap:var(--space-sm);white-space:nowrap}
nav.index a span{font-family:var(--font-data);font-weight:var(--weight-label);color:var(--color-muted)}
nav.index a:hover{color:var(--color-ink);background:var(--color-paper-2)}
nav.index a:active{background:var(--color-rule)}
nav.index .skins-label{display:none;margin-top:var(--space-lg)}
.js nav.index .skins-label{display:block}
/* The look picker: square cells that share their borders; the chosen one fills with ink. */
.skins{display:none;grid-template-columns:repeat(2,minmax(0,1fr));padding:0 var(--rule-bar) var(--rule-bar) 0}
.js .skins{display:grid}
.skins button{color:var(--color-ink);background:var(--color-paper-3);border:var(--rule-bar) solid var(--color-bar);margin:0 calc(-1 * var(--rule-bar)) calc(-1 * var(--rule-bar)) 0;min-height:2.25rem;padding:0 var(--space-2xs);font-weight:var(--weight-label);cursor:pointer}
.skins button:hover{background:var(--color-paper-2)}
.skins button:active{background:var(--color-rule)}
.skins button:focus-visible{position:relative}
.skins button[aria-pressed="true"]{background:var(--color-pick);color:var(--color-pick-ink)}
main{min-width:0}
main > * + *{margin-top:var(--space-xl)}
main > section{border-radius:var(--radius-panel)}

/* sections: an ink bar, the heading, one summary line, then the content */
header.top p{color:var(--color-ink-2);margin-top:var(--space-xs)}
section{border-top:var(--rule-bar) solid var(--color-bar);padding-top:var(--space-md);scroll-margin-top:var(--space-md);min-width:0}
section > * + *,.group > * + *,.view > * + *,.two > div > * + *{margin-top:var(--space-sm)}
section > h3,section > .group,.two > div > h3{margin-top:var(--space-lg)}
section > h2 + *,.two > div > h3:first-child{margin-top:var(--space-xs)}
.summary,.note,.muted,figcaption{color:var(--color-ink-2)}
h3 code{font-weight:400}

/* names and tags */
.badge{display:inline-block;font-size:var(--text-xs);font-weight:var(--weight-label);padding:0 var(--space-xs);border:var(--rule-hair) solid var(--color-ink-rule);white-space:nowrap}
.badge.write{color:var(--color-accent-ink);background:var(--color-write);border-color:var(--color-write)}
.persona{font-family:var(--font-data);font-size:var(--text-sm);white-space:nowrap;color:var(--color-read)}
.persona.write{color:var(--color-write);font-weight:var(--weight-head)}
.who{display:flex;flex-wrap:wrap;gap:0 var(--space-sm)}
.legend{display:flex;flex-wrap:wrap;gap:var(--space-2xs) var(--space-lg);color:var(--color-ink-2);max-width:none;font-size:var(--text-sm)}
.legend > span{display:inline-flex;align-items:center;gap:var(--space-xs)}
.diamond{width:12px;height:12px;transform:rotate(45deg);background:var(--color-gate-mark);border:var(--rule-bar) solid var(--color-bar);display:inline-block;flex:none}

/* pipeline views: tabs with scripting on, three headed blocks with it off */
.tabs{display:none;border-bottom:var(--rule-bar) solid var(--color-bar);overflow-x:auto;padding-right:var(--rule-bar)}
.js .tabs{display:flex}
.tabs button{color:var(--color-ink);background:var(--color-paper-3);border:var(--rule-bar) solid var(--color-bar);border-bottom:0;margin-right:calc(-1 * var(--rule-bar));padding:0 var(--space-md);min-height:2.5rem;font-weight:var(--weight-label);white-space:nowrap;cursor:pointer}
.tabs button:hover{background:var(--color-paper-2)}
.tabs button:active{background:var(--color-rule)}
.tabs button:focus-visible{outline-offset:-4px}
.tabs button[aria-selected="true"]{background:var(--color-pick);color:var(--color-pick-ink)}
.tabs button[aria-selected="true"]:focus-visible{outline-color:var(--color-pick-ink)}
.view + .view{margin-top:var(--space-xl)}
.js .view{display:none}
.js .view.on{display:block;margin-top:var(--space-md)}
.js .view > h3{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.js .view > h3 + *{margin-top:0}

/* stage list: the command on an ink plate, what it does, who does it */
ol.stages > li{display:grid;grid-template-columns:7rem minmax(0,1fr) minmax(0,18rem);gap:var(--space-2xs) var(--space-lg);padding:var(--space-sm) 0;border-bottom:var(--rule-hair) solid var(--color-rule);align-items:start}
ol.stages .cmd,.strip .box{font-family:var(--font-head);font-weight:var(--weight-head);background:var(--color-plate);color:var(--color-plate-ink);padding:var(--space-2xs) var(--space-xs)}
ol.stages .cmd{justify-self:start}
ol.stages .leaves{display:block;font-size:var(--text-sm);color:var(--color-ink-2)}
ol.stages > li.gate{display:flex;gap:var(--space-sm);align-items:center;padding:var(--space-xs) var(--space-sm);background:var(--color-gate);color:var(--color-gate-ink);font-weight:var(--weight-head);border-bottom:var(--rule-bar) solid var(--color-bar)}
ol.stages > li.gate .diamond{background:var(--color-gate-ink);border-color:var(--color-gate-ink)}

/* strip: the stages as plates on one ink line */
.strip{display:flex;flex-wrap:wrap;align-items:center;row-gap:var(--space-xs)}
.strip .box{font-size:var(--text-sm)}
.strip .sep{width:var(--space-lg);height:0;overflow:hidden;border-top:var(--rule-bar) solid var(--color-bar)}
.strip .diamond{margin-left:var(--space-xs)}
.loops{font-size:var(--text-sm)}
.loops li{padding:var(--space-2xs) 0}
.loops .id{margin-right:var(--space-xs)}
.view > h4{margin-top:var(--space-lg)}

/* flowchart (inline SVG, styled from here) */
figure.flow{margin-inline:0;margin-bottom:0}
.flow-scroll{overflow-x:auto}
.flow-scroll svg{display:block;width:100%;min-width:64rem;max-width:74rem;height:auto}
figure.flow figcaption{margin-top:var(--space-sm);max-width:75ch;font-size:var(--text-sm)}
.f-box{fill:var(--color-paper-3);stroke:var(--color-bar);stroke-width:2}
.f-diamond{fill:var(--color-gate-mark);stroke:var(--color-ink);stroke-width:2}
.f-arw{fill:var(--color-ink)}
.f-cmd{font-family:var(--font-head);font-size:var(--text-lg);font-weight:var(--weight-head);fill:var(--color-ink)}
.f-desc{font-family:var(--font-body);font-size:var(--text-sm);fill:var(--color-ink)}
.f-who,.f-out{font-family:var(--font-data);font-size:var(--text-sm);fill:var(--color-ink-2)}
.f-label{font-family:var(--font-body);font-weight:var(--weight-label);fill:var(--color-muted)}
.f-write{fill:var(--color-write);font-weight:var(--weight-head)}
.f-read{fill:var(--color-read)}
.f-edge{stroke:var(--color-ink);stroke-width:2}
.f-edge-label{font-family:var(--font-body);font-size:var(--text-sm);fill:var(--color-ink-2)}
.f-back{stroke:var(--color-muted);stroke-width:1.5;fill:none}
.f-gate{font-family:var(--font-body);font-size:var(--text-sm);font-weight:var(--weight-head);fill:var(--color-ink)}

/* tables: an ink bar under the head, hairlines between rows, no box; the widths class holds columns in line across a section's tables */
.tablewrap{overflow-x:auto;min-width:0}
table{border-collapse:collapse;width:100%;font-size:var(--text-sm)}
th,td{text-align:left;vertical-align:baseline;padding:var(--space-xs) var(--space-sm);border-bottom:var(--rule-hair) solid var(--color-rule)}
th:first-child,td:first-child{padding-left:0}
th:last-child,td:last-child{padding-right:0}
th{font-weight:var(--weight-label);color:var(--color-muted);white-space:nowrap;border-bottom:var(--rule-bar) solid var(--color-bar)}
td.num{text-align:right;font-family:var(--font-data)}
td.nowrap{white-space:nowrap}
td .sub{display:block;color:var(--color-ink-2);max-width:72ch}
td.id,td.tested{color:var(--color-ink-2)}
td.id:first-child{color:var(--color-ink);font-weight:var(--weight-label)}
td.id code{background:none;padding:0}
table.cols-conv,table.cols-guard{table-layout:fixed}
.cols-conv th:nth-child(1){width:26%}
.cols-conv th:nth-child(3){width:14%}
.cols-conv th:nth-child(4){width:27%}
.cols-guard th:nth-child(1){width:24%}
.cols-guard th:nth-child(2){width:17%}
.cols-guard th:nth-child(4){width:21%}

/* filter: shown only when scripting can run it */
.filter{display:none;flex-wrap:wrap;align-items:center;gap:var(--space-xs) var(--space-sm);max-width:none;font-size:var(--text-sm)}
.js .filter{display:flex}
.filter label{font-weight:var(--weight-label)}
.filter input{font-family:var(--font-body);color:var(--color-ink);caret-color:var(--color-accent);background:var(--color-paper-3);border:var(--rule-bar) solid var(--color-bar);border-radius:var(--radius);padding:0 var(--space-xs);height:2.5rem;width:22rem;max-width:100%}
.filter input:hover{background:var(--color-paper)}
.filter input:focus-visible{outline-offset:2px}

/* inventories: two columns that read top to bottom; --rows fixes the split */
.inv,.steps{display:grid;grid-template-columns:minmax(0,1fr);column-gap:var(--space-xl);align-items:start;font-size:var(--text-sm)}
.inv li{display:flex;flex-wrap:wrap;align-items:baseline;gap:0 var(--space-sm);padding:var(--space-2xs) 0;border-bottom:var(--rule-hair) solid var(--color-rule);min-width:0}
.inv .id{color:var(--color-ink-2);font-weight:var(--weight-label)}
.steps details{border-bottom:var(--rule-hair) solid var(--color-rule);min-width:0}
.steps summary{cursor:pointer;padding:var(--space-xs) 0}
.steps summary:hover{background:var(--color-paper-2)}
.steps summary:active{background:var(--color-rule)}
.steps details > p{padding-bottom:var(--space-xs);padding-left:var(--space-md)}
.steps details > p:not(.id){color:var(--color-ink-2)}

/* session setup */
.two{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:var(--space-xl)}
ol.rules{list-style:decimal;padding-left:var(--space-xl)}
ol.rules li{padding:var(--space-xs) 0;border-bottom:var(--rule-hair) solid var(--color-rule)}
ol.rules li::marker{color:var(--color-muted);font-weight:var(--weight-label)}
ol.rules .sub{display:block;font-size:var(--text-sm);color:var(--color-ink-2)}
dl.kv{margin-bottom:0;display:grid;grid-template-columns:auto minmax(0,1fr);font-size:var(--text-sm)}
dl.kv dt,dl.kv dd{padding:var(--space-2xs) 0;border-bottom:var(--rule-hair) solid var(--color-rule);margin:0;min-width:0}
dl.kv dt{color:var(--color-ink-2);padding-right:var(--space-md)}
dl.kv dt code{background:none;padding:0}
footer{color:var(--color-ink-2);font-size:var(--text-sm);border-top:var(--rule-bar) solid var(--color-bar);padding-top:var(--space-md)}

@media (min-width:60rem){
  .inv,.steps{grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:repeat(var(--rows),auto);grid-auto-flow:column}
}
@media (max-width:60rem){
  .layout{grid-template-columns:minmax(0,1fr);gap:var(--space-lg)}
  nav.index{position:static;flex-direction:row;flex-wrap:wrap;gap:var(--space-2xs)}
  nav.index strong{width:100%;margin-bottom:0}
  nav.index .skins-label{margin-top:var(--space-xs)}
  .skins{width:100%;grid-template-columns:repeat(auto-fit,minmax(7rem,1fr))}
  .two{grid-template-columns:minmax(0,1fr)}
  ol.stages > li{grid-template-columns:minmax(0,1fr)}
}
@media (max-width:40rem){
  /* a table row stacks into a block; each cell after the first names its column */
  thead{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
  table,tbody,tr,td{display:block}
  table.cols-conv,table.cols-guard{table-layout:auto}
  tr{padding:var(--space-xs) 0;border-bottom:var(--rule-hair) solid var(--color-rule)}
  td,td:first-child,td:last-child{padding:0;border:0}
  td.num{text-align:left}
  td.nowrap{white-space:normal}
  td[data-label]::before{content:attr(data-label) ": ";font-weight:var(--weight-label);color:var(--color-muted)}
}
""".replace('__NIGHT__', NIGHT)

# Optional looks. Each one redefines the colour tokens for light and dark; the
# default look is the token block above. The viewer picks one in the index; the
# choice stays in that browser only (localStorage). The keys are what a browser
# saved, so they stay as they are: "studio" is the default, "facility" the
# Half-Life look.
GRID = ('--page-image:linear-gradient(var(--grid) 1px,transparent 1px),'
        'linear-gradient(90deg,var(--grid) 1px,transparent 1px);--page-size:32px 32px')
# Looks that change the layout too, not only the palette. Each has one
# colourway; "&" in its rules stands for the look's root selector.
CONSOLE = ('--color-paper:oklch(17% 0.008 250);--color-paper-2:oklch(21% 0.009 250);--color-paper-3:oklch(13.5% 0.007 250);'
           '--color-ink:oklch(95% 0.005 250);--color-ink-2:oklch(83% 0.008 250);--color-muted:oklch(71% 0.01 250);'
           '--color-rule:oklch(31% 0.01 250);--color-ink-rule:oklch(42% 0.012 250);--color-bar:oklch(42% 0.012 250);'
           '--color-accent:oklch(82% 0.15 80);--color-accent-ink:oklch(18% 0.04 75);--color-focus:oklch(82% 0.15 80);'
           '--color-write:oklch(77% 0.12 245);--color-read:oklch(83% 0.008 250);'
           '--color-gate:oklch(29% 0.05 80);--color-gate-ink:oklch(82% 0.15 80);--color-gate-mark:oklch(82% 0.15 80);'
           '--color-plate:oklch(29% 0.05 245);--color-plate-ink:oklch(77% 0.12 245);'
           '--color-pick:oklch(29% 0.05 80);--color-pick-ink:oklch(82% 0.15 80);'
           '--font-body:"Host Grotesk",ui-sans-serif,system-ui,sans-serif;'
           '--font-data:"Atkinson Hyperlegible Mono",ui-monospace,monospace;'
           '--radius:6px;--radius-panel:10px;--rule-bar:1px;--weight-head:500;--weight-label:500;color-scheme:dark')
CONSOLE_RULES = (
    # An instrument: the index is a rail of readouts, each section a hairline panel.
    '& body{color:var(--color-ink-2)}& h1,& h2,& h3,& h4,& b{color:var(--color-ink)}'
    '& .layout{grid-template-columns:17rem minmax(0,1fr)}'
    '& nav.index{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:var(--rule-hair);background:var(--color-rule);'
    'border:var(--rule-hair) solid var(--color-rule);border-radius:var(--radius-panel);overflow:hidden}'
    '& nav.index strong{grid-column:1/-1;margin:0;border:0;background:var(--color-paper-3);color:var(--color-muted);'
    'padding:var(--space-xs) var(--space-sm);font-weight:var(--weight-label)}'
    '& nav.index a{flex-direction:column-reverse;gap:0;background:var(--color-paper-2);color:var(--color-muted);'
    'padding:var(--space-xs) var(--space-sm);white-space:normal}'
    '& nav.index a span{font-size:var(--text-xl);font-weight:400;line-height:1.15;letter-spacing:-0.04em;color:var(--color-ink)}'
    '& nav.index a:hover{background:var(--color-paper-3);color:var(--color-ink)}'
    '& .skins{grid-column:1/-1;grid-template-columns:repeat(3,minmax(0,1fr));gap:var(--space-2xs);padding:var(--space-xs);'
    'background:var(--color-paper-2)}'
    '& .skins button{margin:0;border:var(--rule-hair) solid var(--color-rule);border-radius:var(--radius);'
    'background:var(--color-paper-2);font-size:var(--text-xs)}'
    '& .skins button:hover{background:var(--color-paper-3)}'
    '& .skins button[aria-pressed="true"]{background:var(--color-pick);border-color:var(--color-pick-ink)}'
    '& main > * + *{margin-top:var(--space-lg)}'
    '& section{border:var(--rule-hair) solid var(--color-rule);background:var(--color-paper-2);padding:var(--space-lg)}'
    '& code{background:var(--color-paper-3);border-radius:4px}& td.id code,& dl.kv dt code{background:none}'
    '& .badge{border-radius:4px}'
    '& .tabs{border-bottom-color:var(--color-rule)}'
    '& .tabs button{background:transparent;border-color:transparent;color:var(--color-muted);border-radius:var(--radius) var(--radius) 0 0}'
    '& .tabs button:hover{background:var(--color-paper-3);color:var(--color-ink)}'
    '& .tabs button[aria-selected="true"]{background:var(--color-pick);color:var(--color-pick-ink);border-color:var(--color-rule)}'
    '& ol.stages .cmd,& .strip .box{border-radius:var(--radius)}'
    '& ol.stages > li.gate{border:var(--rule-hair) solid var(--color-gate-ink);border-radius:var(--radius)}'
    '& .f-box{fill:var(--color-paper-3);stroke:var(--color-ink-rule);stroke-width:1;rx:8px}'
    '& .f-edge{stroke:var(--color-muted);stroke-width:1.5}& .f-arw{fill:var(--color-muted)}'
    '& .f-gate{fill:var(--color-gate-ink)}& .f-diamond{stroke:var(--color-gate-ink)}& .diamond{border-color:var(--color-gate-ink)}'
    '& footer{border-top-color:var(--color-rule)}'
    '@media (max-width:60rem){& .layout{grid-template-columns:minmax(0,1fr)}& nav.index{grid-template-columns:repeat(5,minmax(0,1fr))}'
    '& section{padding:var(--space-md)}}'
    '@media (max-width:40rem){& nav.index{grid-template-columns:repeat(2,minmax(0,1fr))}}')

# "The line": the Console instrument with the index as one strip of readouts and
# the stage list as a track, the stages side by side and each decision under its stage.
LINE_RULES = CONSOLE_RULES + (
    '& .layout{grid-template-columns:minmax(0,1fr)}'
    '& nav.index{position:static;grid-template-columns:repeat(10,minmax(0,1fr))}'
    '& .skins{grid-template-columns:repeat(auto-fit,minmax(6.5rem,1fr))}'
    '@media (min-width:60rem){'
    '& ol.stages{display:grid;grid-template-columns:repeat(var(--stages),minmax(0,1fr));padding-top:var(--space-sm)}'
    '& ol.stages > li{grid-column:var(--col);grid-row:1;display:flex;flex-direction:column;gap:var(--space-xs);'
    'padding:0 var(--space-md) 0 0;border-bottom:0;border-top:2px solid var(--color-ink-rule);font-size:var(--text-sm)}'
    '& ol.stages > li:not(.gate)::before{content:"";width:14px;height:14px;border-radius:50%;background:var(--color-ink);'
    'margin-top:calc(-1 * var(--space-xs));flex:none}'
    '& ol.stages .cmd{align-self:flex-start;font-size:var(--text-lg)}'
    '& ol.stages > li{min-width:0}& ol.stages .does{min-width:0;overflow-wrap:anywhere}& ol.stages .badge,& ol.stages .persona{white-space:normal;overflow-wrap:anywhere}'
    '& ol.stages .who{flex-direction:column}'
    '& ol.stages > li.gate{grid-row:2;align-self:start;border-top:var(--rule-hair) solid var(--color-gate-ink);'
    'margin:var(--space-sm) var(--space-md) 0 0;padding:var(--space-xs) var(--space-sm);flex-direction:row}}'
    '@media (max-width:60rem){& nav.index{grid-template-columns:repeat(5,minmax(0,1fr))}}'
    '@media (max-width:40rem){& nav.index{grid-template-columns:repeat(2,minmax(0,1fr))}}')

# "The ledger": pale paper, black ink and very large heads. The index is a ruled grid
# of counts under the title; each section's heading and summary sit beside its tables.
LEDGER = ('--color-paper:#f3f2ed;--color-paper-2:#e6e4dc;--color-paper-3:#ffffff;'
          '--color-ink:#111111;--color-ink-2:#2a2a28;--color-muted:#5c5b55;'
          '--color-rule:#b9b7ad;--color-ink-rule:#111111;--color-bar:#111111;'
          '--color-accent:#1a44c2;--color-accent-ink:#ffffff;--color-focus:#1a44c2;'
          '--color-write:#1a44c2;--color-read:#111111;'
          '--color-gate:#ffe14a;--color-gate-ink:#111111;--color-gate-mark:#ffe14a;'
          '--color-plate:transparent;--color-plate-ink:#111111;--color-pick:#111111;--color-pick-ink:#f3f2ed;'
          '--font-head:"Space Grotesk",ui-sans-serif,system-ui,sans-serif;--font-body:Inter,ui-sans-serif,system-ui,sans-serif;'
          '--font-data:"JetBrains Mono",ui-monospace,monospace;'
          '--weight-head:700;--weight-label:600;color-scheme:light')
LEDGER_RULES = (
    '& body{color:var(--color-ink-2)}& h1,& h2,& h3,& h4,& b{color:var(--color-ink)}'
    '& .layout{display:flex;flex-direction:column;gap:0;max-width:84rem}'
    '& main{display:contents}'
    '& header.top{order:-2;display:flex;flex-wrap:wrap;align-items:flex-end;gap:var(--space-md) var(--space-xl);'
    'padding:var(--space-lg) 0;border-bottom:4px solid var(--color-ink)}'
    '& header.top h1{flex:1 1 30rem;font-size:6rem;letter-spacing:-0.05em;line-height:0.9}'
    '& header.top p{flex:1 1 22rem;max-width:46ch;margin:0;font-size:var(--text-lg)}'
    '& h2{font-size:2rem}'
    # the index as a ruled grid of counts
    '& nav.index{order:-1;position:static;display:grid;grid-template-columns:repeat(10,minmax(0,1fr));'
    'border-left:var(--rule-hair) solid var(--color-ink);align-self:stretch}'
    '& nav.index > strong:first-child{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}'
    '& nav.index a{flex-direction:column-reverse;gap:0;white-space:normal;color:var(--color-ink);font-weight:var(--weight-label);'
    'padding:var(--space-sm);border-right:var(--rule-hair) solid var(--color-ink);border-bottom:var(--rule-hair) solid var(--color-ink)}'
    '& nav.index a span{font-family:var(--font-head);font-size:2.5rem;font-weight:700;letter-spacing:-0.05em;line-height:1;'
    'color:var(--color-ink)}'
    '& nav.index a:hover{background:var(--color-gate)}'
    '& nav.index .skins-label{grid-column:1/-1;border:0;margin:0;padding:var(--space-sm) 0 var(--space-2xs)}'
    '& .skins{grid-column:1/-1;grid-template-columns:repeat(auto-fit,minmax(7rem,1fr))}'
    '& .skins button{font-family:var(--font-head)}'
    '& main > * + *{margin-top:var(--space-2xl)}'
    '& section{display:grid;grid-template-columns:17rem minmax(0,1fr);column-gap:var(--space-xl);border-top-width:2px}'
    '& section > *{grid-column:2}'
    '& section > h2{grid-column:1;grid-row:1}'
    '& section > .summary{grid-column:1;grid-row:2 / span 40;align-self:start;position:sticky;top:var(--space-lg);margin-top:0}'
    '& section > .summary + *{margin-top:0;grid-row:1 / span 2}'
    '& table{font-size:var(--text-md)}& td.id,& td.tested,& td .persona,& td .sub{font-size:var(--text-sm)}'
    '& .tabs button{font-family:var(--font-head)}'
    # the stage list as a ledger: a number, a very large name, what it does, who
    '& ol.stages{counter-reset:stage;border-top:var(--rule-bar) solid var(--color-ink)}'
    '& ol.stages > li{grid-template-columns:3rem 13rem minmax(0,1fr) minmax(0,16rem);align-items:baseline;padding:var(--space-md) 0}'
    '& ol.stages > li:not(.gate){counter-increment:stage}'
    '& ol.stages > li:not(.gate)::before{content:counter(stage,decimal-leading-zero);font-family:var(--font-data);'
    'font-size:var(--text-sm);color:var(--color-muted)}'
    '& ol.stages .cmd{padding:0;font-size:2.75rem;letter-spacing:-0.04em;line-height:1}'
    '& ol.stages .does{font-size:var(--text-lg);color:var(--color-ink)}'
    '& ol.stages .who{flex-direction:column}'
    '& ol.stages > li.gate{font-family:var(--font-head);font-size:var(--text-lg);padding:var(--space-sm) var(--space-md)}'
    '& .strip .box{border:var(--rule-bar) solid var(--color-ink);font-size:var(--text-lg)}'
    '& .diamond{border-color:var(--color-ink)}'
    '& footer{border-top-width:4px}'
    '@media (max-width:60rem){& header.top h1{font-size:3.5rem}& nav.index{grid-template-columns:repeat(5,minmax(0,1fr))}'
    '& section{display:block}& section > .summary{position:static}& section > .summary + *{margin-top:var(--space-sm)}'
    '& ol.stages > li{grid-template-columns:minmax(0,1fr)}& ol.stages .cmd{font-size:2rem}}'
    '@media (max-width:40rem){& nav.index{grid-template-columns:repeat(2,minmax(0,1fr))}& header.top h1{font-size:2.75rem}}')

SKINS = [
    ('console', 'Console', CONSOLE, None, '', CONSOLE_RULES),
    ('line', 'Line', CONSOLE, None, '', LINE_RULES),
    ('ledger', 'Ledger', LEDGER, None, '', LEDGER_RULES),
    ('studio', 'Wayfind', None, None, '', ''),
    ('scifi', 'Sci-fi',
     '--color-paper:#EAF0F8;--color-paper-2:#DDE6F2;--color-paper-3:#F8FBFF;--color-ink:#0A1628;'
     '--color-ink-2:#34496A;--color-muted:#5A6F90;--color-rule:#C7D3E6;--color-ink-rule:#A8B9D4;'
     '--color-accent:#006C9E;--color-accent-ink:#F8FBFF;--color-focus:#006C9E;--color-write:#A11F86;'
     '--color-read:#00745E;--color-gate:#FCE7CF;--color-gate-ink:#A24A00;--color-gate-mark:#A24A00;'
     '--grid:rgba(0,108,158,.06)',
     '--color-paper:#060A13;--color-paper-2:#101A2E;--color-paper-3:#0B1222;--color-ink:#DCE8FF;'
     '--color-ink-2:#97ABCF;--color-muted:#6A7EA3;--color-rule:#1A2742;--color-ink-rule:#2A3B60;'
     '--color-accent:#46D9FF;--color-accent-ink:#060A13;--color-focus:#46D9FF;--color-write:#FF6AD5;'
     '--color-read:#3DF0BE;--color-gate:#3A2408;--color-gate-ink:#FFB347;--color-gate-mark:#FFB347;'
     '--grid:rgba(70,217,255,.05)',
     GRID, ''),
    ('industrial', 'Industrial',
     '--color-paper:#E9EAEB;--color-paper-2:#DEDFE0;--color-paper-3:#F7F7F6;--color-ink:#17191C;'
     '--color-ink-2:#454A52;--color-muted:#6A7079;--color-rule:#CDCFD2;--color-ink-rule:#ADB1B7;'
     '--color-accent:#C24E00;--color-accent-ink:#F7F7F6;--color-focus:#C24E00;--color-write:#A9420A;'
     '--color-read:#3F5266;--color-gate:#FFEFB0;--color-gate-ink:#7A5A00;--color-gate-mark:#7A5A00;'
     '--grid:rgba(23,25,28,.05)',
     '--color-paper:#111214;--color-paper-2:#202226;--color-paper-3:#18191C;--color-ink:#ECEDEF;'
     '--color-ink-2:#A9AEB6;--color-muted:#7B818B;--color-rule:#2A2D32;--color-ink-rule:#3A3E45;'
     '--color-accent:#FF7A1A;--color-accent-ink:#111214;--color-focus:#FF7A1A;--color-write:#FFA35C;'
     '--color-read:#A9BCD0;--color-gate:#3A3008;--color-gate-ink:#FFD23F;--color-gate-mark:#FFD23F;'
     '--grid:rgba(255,255,255,.035)',
     GRID, ''),
    ('galaxy', 'Galaxy',
     '--color-paper:#F1E6CF;--color-paper-2:#E7D9BC;--color-paper-3:#FBF5E8;--color-ink:#2A1E10;'
     '--color-ink-2:#5B4A33;--color-muted:#7C6A50;--color-rule:#DCCBA8;--color-ink-rule:#C4AE85;'
     '--color-accent:#8A6A00;--color-accent-ink:#FBF5E8;--color-focus:#8A6A00;--color-write:#B0151E;'
     '--color-read:#1F5FA8;--color-gate:#F8D9BF;--color-gate-ink:#A3410A;--color-gate-mark:#A3410A;'
     '--stars:none',
     '--color-paper:#000003;--color-paper-2:#12121B;--color-paper-3:#0A0A10;--color-ink:#E9E9F2;'
     '--color-ink-2:#A6A6B8;--color-muted:#77778C;--color-rule:#1C1C29;--color-ink-rule:#2C2C3D;'
     '--color-accent:#FFE81F;--color-accent-ink:#000003;--color-focus:#FFE81F;--color-write:#FF4A4A;'
     '--color-read:#5AB4FF;--color-gate:#36190A;--color-gate-ink:#FF8A2B;--color-gate-mark:#FF8A2B;'
     '--stars:radial-gradient(1px 1px at 12% 18%,#fff8 50%,transparent 51%),radial-gradient(1px 1px at 68% 9%,#fff6 50%,transparent 51%),radial-gradient(1.5px 1.5px at 41% 63%,#fff9 50%,transparent 51%),radial-gradient(1px 1px at 87% 44%,#fff5 50%,transparent 51%),radial-gradient(1px 1px at 23% 81%,#fff6 50%,transparent 51%),radial-gradient(1.5px 1.5px at 76% 77%,#fff7 50%,transparent 51%)',
     '--page-image:var(--stars);--page-size:420px 420px', 'h1{color:var(--color-accent)}'),
    ('facility', 'Half-Life',
     '--color-paper:#EAEBE6;--color-paper-2:#DEDFD8;--color-paper-3:#F6F6F2;--color-ink:#1B1D1C;'
     '--color-ink-2:#474A46;--color-muted:#6C6F69;--color-rule:#CFD1C9;--color-ink-rule:#B1B4AA;'
     '--color-accent:#8A6400;--color-accent-ink:#F6F6F2;--color-focus:#8A6400;--color-write:#1D6688;'
     '--color-read:#3E7A25;--color-gate:#FBE0C6;--color-gate-ink:#B04F00;--color-gate-mark:#B04F00',
     '--color-paper:#0E1112;--color-paper-2:#1C2225;--color-paper-3:#151A1C;--color-ink:#E6E3D8;'
     '--color-ink-2:#A9A796;--color-muted:#7D7B6C;--color-rule:#262D30;--color-ink-rule:#353E42;'
     '--color-accent:#FFDC00;--color-accent-ink:#0E1112;--color-focus:#FFDC00;--color-write:#4FC8F0;'
     '--color-read:#9BD86F;--color-gate:#3A1F06;--color-gate-ink:#FF8C1A;--color-gate-mark:#FF8C1A',
     '', '& h1{color:var(--color-accent)}'),
    ('blacklight', 'Blacklight',
     '--color-paper:#0A0414;--color-paper-2:#1A0F30;--color-paper-3:#120A22;--color-ink:#F3EBFF;'
     '--color-ink-2:#BCA9DE;--color-muted:#8D79B3;--color-rule:#2C1A4C;--color-ink-rule:#43296F;'
     '--color-accent:#FF4FD8;--color-accent-ink:#0A0414;--color-focus:#FF4FD8;--color-write:#FF8A3D;'
     '--color-read:#3DF5FF;--color-gate:#2E2F07;--color-gate-ink:#F4FF3A;--color-gate-mark:#F4FF3A;'
     'color-scheme:dark',
     '--color-paper:#0A0414;--color-paper-2:#1A0F30;--color-paper-3:#120A22;--color-ink:#F3EBFF;'
     '--color-ink-2:#BCA9DE;--color-muted:#8D79B3;--color-rule:#2C1A4C;--color-ink-rule:#43296F;'
     '--color-accent:#FF4FD8;--color-accent-ink:#0A0414;--color-focus:#FF4FD8;--color-write:#FF8A3D;'
     '--color-read:#3DF5FF;--color-gate:#2E2F07;--color-gate-ink:#F4FF3A;--color-gate-mark:#F4FF3A',
     '', '& h1{color:var(--color-accent)}'),
]

# The pipeline view a look opens in, until the viewer picks a tab.
LOOK_VIEW = {'line': 'list', 'ledger': 'list'}
# The look a first visit opens in. Without scripting the page shows the token block above.
DEFAULT_LOOK = 'console'


def skin_css():
    """One token block per look for light, two for dark (the system setting and a forced theme),
    then the look's own rules."""
    out = []
    for key, _, light, dark, page, rules in SKINS:
        if not light:
            continue
        r = f':root[data-scheme="{key}"]'
        out.append(f'{r}{{{light}{";" + page if page else ""}}}')
        if dark:                               # a look with one colourway has no dark block
            out.append(f'@media (prefers-color-scheme: dark){{{r}:not([data-theme="light"]){{{dark};color-scheme:dark}}}}')
            out.append(f'{r}[data-theme="dark"]{{{dark};color-scheme:dark}}')
        if rules:
            out.append(rules.replace('&', r))
    return '\n'.join(out) + '\n'


def read(path):
    return path.read_text(encoding='utf-8')


def rel(path):
    return path.relative_to(ROOT).as_posix()


def frontmatter(text):
    """Top-level `key: value` pairs, folded scalars joined, plus the raw block."""
    if not text.startswith('---'):
        return {}, ''
    block = text.split('---', 2)[1]
    lines = block.splitlines()
    data = {}
    for i, line in enumerate(lines):
        m = re.match(r'^([A-Za-z_][\w-]*):\s*(.*)$', line)
        if not m:
            continue
        key, value = m.group(1), m.group(2).strip()
        if value in {'>', '>-', '|', '|-', ''}:
            cont = []
            for nxt in lines[i + 1:]:
                if nxt.startswith((' ', '\t')):
                    cont.append(nxt.strip())
                else:
                    break
            value = ' '.join(cont)
        elif value.startswith('"'):
            value = json.loads(value)
        elif value.startswith("'"):
            value = value[1:-1].replace("''", "'")
        data[key] = ' '.join(value.split())
    return data, block


def agent_hooks(block):
    """[(event, script)] declared in an agent's frontmatter `hooks:` key."""
    found, event, inside = [], None, False
    for line in block.splitlines():
        if re.match(r'^hooks:\s*$', line):
            inside = True
            continue
        if inside and re.match(r'^\S', line):
            inside = False
        if not inside:
            continue
        m = re.match(r'^  ([A-Za-z]+):\s*$', line)
        if m:
            event = m.group(1)
        m = re.search(r'hooks/([\w.-]+\.sh)', line)
        if m and event:
            found.append((event, m.group(1)))
    return found


def personas():
    rows = []
    for path in sorted((CLAUDE / 'agents').glob('*.md')):
        data, block = frontmatter(read(path))
        tools = re.findall(r'[^,\s()]+(?:\([^()]*\))?', data.get('tools', ''))
        skills = re.findall(r'^\s+-\s+([\w-]+)\s*$', re.split(r'\n\S', block.split('skills:', 1)[1], maxsplit=1)[0],
                            re.M) if re.search(r'^skills:', block, re.M) else []
        rows.append({
            'name': data.get('name', path.stem),
            'description': data.get('description', ''),
            'tools': tools,
            'writer': bool({'Edit', 'Write', 'Bash'} & set(tools)),
            'model': data.get('model', 'not set'),
            'effort': data.get('effort', ''),
            'maxTurns': data.get('maxTurns', 'not set'),
            'isolation': data.get('isolation', ''),
            'hooks': agent_hooks(block),
            'skills': skills,
        })
    return rows


def commands(persona_names):
    out = {}
    for path in sorted((CLAUDE / 'commands').glob('*.md')):
        text = read(path)
        data, _ = frontmatter(text)
        named = sorted({n for n in persona_names if f'`{n}`' in text})
        out[path.stem] = {'description': no_dash(data.get('description', '')), 'model': data.get('model', ''),
                          'personas': named, 'path': rel(path)}
    path = CLAUDE / 'skills' / INTAKE_SKILL / 'SKILL.md'
    data, _ = frontmatter(read(path))
    # The card shows the first sentence that names `/spec`.
    sentences = re.split(r'(?<=[.!?])\s', data.get('description', '').strip())
    desc = next((x for x in sentences if '/spec' in x), sentences[0]).rstrip('.')
    out['intake'] = {'description': desc, 'model': data.get('model', ''),
                     'personas': [], 'path': rel(path)}
    return out


def agents_rules():
    rules = []
    text = read(CLAUDE / 'AGENTS.md')
    for m in re.finditer(r'^## (\d+)\. (.+)$', text, re.M):
        body = text[m.end():].split('\n## ', 1)[0]
        lead = re.search(r'^\*\*(.+?)\*\*\s*$', body, re.M)
        catches = re.search(r'\*Catches: (.+?)\*', body)
        rules.append((m.group(2), lead.group(1) if lead else '', catches.group(1) if catches else ''))
    sections = re.findall(r'^## ([^\d].+)$', text, re.M)
    return rules, [s for s in sections if s != 'Rules']


def hook_summary(script):
    """The first sentence of a hook's header comment that is not its 'X hook (...)' label."""
    lines = []
    for line in read(CLAUDE / 'hooks' / script).splitlines()[1:]:
        if not line.startswith('#'):
            break
        line = line[1:].strip()
        if not line:
            if lines:
                break
            continue
        lines.append(line)
    sentences = re.split(r'(?<=[.!?])\s+', ' '.join(lines))
    if sentences and re.search(r'\bhook \(|^\w+ hook\b', sentences[0]):
        sentences = sentences[1:]
    summary = sentences[0] if sentences else ''
    return summary if len(summary) <= 200 else summary[:197].rstrip() + '…'


def hook_tests(script):
    return sorted(rel(p) for p in (ROOT / 'tools/tests').glob('test-*') if p.is_file() and script in read(p))


def hooks(settings, persona_rows):
    rows = []
    for event, groups in sorted(settings.get('hooks', {}).items()):
        for group in groups:
            for hook in group.get('hooks', []):
                m = re.search(r'hooks/([\w.-]+\.sh)', hook.get('command', ''))
                if m:
                    rows.append((m.group(1), event, group.get('matcher', '—'), 'every session'))
    scoped = {}
    for p in persona_rows:
        for event, script in p['hooks']:
            scoped.setdefault((script, event), []).append(p['name'])
    for (script, event), names in sorted(scoped.items()):
        rows.append((script, 'SubagentStop' if event == 'Stop' else event, 'Bash' if event == 'PreToolUse' else '—',
                     ', '.join(names) + ' (frontmatter)'))
    return [(s, ev, mt, scope, hook_summary(s), hook_tests(s)) for s, ev, mt, scope in rows]


def references():
    rows = []
    for path in sorted((CLAUDE / 'references').rglob('*.md')):
        title = re.search(r'^# (.+)$', read(path), re.M)
        rows.append((path.relative_to(CLAUDE / 'references').as_posix(), title.group(1) if title else ''))
    return rows


def skills():
    rows = []
    # Tracked skills only: a skill fetched into a gitignored folder (Figma's)
    # exists on one machine and not in CI, and would make the page stale.
    tracked = set(subprocess.run(['git', '-C', str(ROOT), 'ls-files', 'claude/skills'],
                                 capture_output=True, text=True).stdout.split())
    for path in sorted((CLAUDE / 'skills').glob('*/SKILL.md')):
        if rel(path) not in tracked:
            continue
        name = path.parent.name
        data, _ = frontmatter(read(path))
        policy = CODEX / 'skills' / name / 'agents/openai.yaml'
        explicit = policy.is_file() and re.search(r'allow_implicit_invocation:\s*false', read(policy))
        rows.append((name, data.get('description', ''), bool(explicit)))
    return rows


def ci_steps():
    """[(name, commands, comment)] from the workflow, without a YAML dependency."""
    steps, comment, current, in_run = [], [], None, False
    for line in read(ROOT / '.github/workflows/ci.yml').splitlines():
        stripped = line.strip()
        m = re.match(r'^\s+- name:\s*(.+)$', line)
        if m:
            current = {'name': m.group(1), 'run': [], 'dir': '', 'comment': ' '.join(comment)}
            steps.append(current)
            comment, in_run = [], False
            continue
        if re.match(r'^\s+- uses:', line):
            current, comment, in_run = None, [], False
            continue
        if stripped.startswith('#'):
            if line.startswith('      #'):
                comment.append(stripped.lstrip('#').strip())
            continue
        if current is None:
            continue
        m = re.match(r'^\s+working-directory:\s*(.+)$', line)
        if m:
            current['dir'] = m.group(1)
            continue
        m = re.match(r'^\s+run:\s*(.*)$', line)
        if m:
            in_run = m.group(1) in {'|', '>'}
            if not in_run:
                current['run'].append(m.group(1))
            continue
        if in_run and line.startswith('          '):
            current['run'].append(stripped)
    return [(s['name'], [f"cd {s['dir']} && {r}" if s['dir'] else r for r in s['run']], s['comment'])
            for s in steps]


def runners():
    """[(script, what it does, exit codes, tests)] from the docstrings under tools/run and ci.yml."""
    tests = {Path(r.split()[-1]).name for _, runs, _ in ci_steps() for r in runs if '/tests/test-' in r}
    rows = []
    for path in sorted(RUN.glob('*.py')) + sorted(RUN.glob('*.sh')):
        text = read(path)
        first = re.search(r'"{3}(.+)', text) or re.search(r'^# (.+(?:\n# \S.*)*)', text, re.M)
        exits = re.search(r'^Exit:\s*(.+?\.)\s*(?:\n[A-Z]|\n\n|\n"{3}|\Z)', text, re.M | re.S)
        tested = sorted(t for t in tests if t.split('.')[0] == f'test-{path.stem}')
        rows.append((path.name, first_sentence(' '.join(first.group(1).replace('\n# ', ' ').split()).split(': ')[0]) if first else '',
                     ' '.join(exits.group(1).split()) if exits else 'none', tested))
    return rows


def adrs():
    rows = []
    for path in sorted((ROOT / 'docs/adr').glob('[0-9][0-9][0-9][0-9]-*.md')):
        title = re.search(r'^# (.+)$', read(path), re.M)
        rows.append((path.name[:4], title.group(1) if title else path.stem, rel(path)))
    return rows


def first_sentence(text, limit=180):
    """The first sentence of a description, for rows that cannot hold a paragraph."""
    sentence = re.split(r'(?<=[.!?])\s', text.strip(), maxsplit=1)[0]
    return sentence if len(sentence) <= limit else sentence[:limit - 1].rstrip() + '…'


def persona_label(name, writers):
    return f'<span class="persona{" write" if name in writers else ""}">{e(name)}</span>'


# The pipeline is shown three ways, as tabs; the flowchart opens first.
PIPELINE_VIEWS = ('list', 'strip', 'flow')
DEFAULT_VIEW = 'flow'


def sends_back(name):
    routes = [f'{stage_name(to)} ({label})' for frm, to, label, _, _ in LOOPS if frm == name]
    if not routes:
        return ''
    return f'<span class="leaves">Sends back: {e("; ".join(routes))}</span>'


def pipeline_list(cmds, writers):
    rows, col = [], 0
    for name in PIPELINE:
        if name not in cmds:
            continue
        col += 1
        c = cmds[name]
        badge = f' <span class="badge">{e(STAGE_NOTE[name])}</span>' if name in STAGE_NOTE else ''
        who = ''.join(persona_label(p, writers) for p in c['personas']) or '<span class="note">the session itself</span>'
        rows.append(f'<li style="--col:{col}"><span class="cmd">{e(stage_name(name))}</span>'
                    f'<span class="does">{e(c["description"])}{badge}'
                    f'<span class="leaves">Leaves {literal(STAGE_OUTPUT.get(name, ""))}</span>'
                    f'{sends_back(name)}</span>'
                    f'<span class="who">{who}</span></li>')
        if name in HUMAN_GATE_AFTER:
            rows.append(f'<li class="gate" style="--col:{col}"><i class="diamond" aria-hidden="true"></i>You decide: '
                        f'{e(HUMAN_GATE_AFTER[name])}</li>')
    return f'<ol class="stages" style="--stages:{col}">' + ''.join(rows) + '</ol>'


def pipeline_strip(cmds, writers):
    parts = []
    for name in PIPELINE:
        if name not in cmds:
            continue
        if parts:
            parts.append('<span class="sep">→</span>')
        parts.append(f'<span class="box">{e(stage_name(name))}</span>')
        if name in HUMAN_GATE_AFTER:
            parts.append(f'<i class="diamond" role="img" aria-label="You decide: {e(HUMAN_GATE_AFTER[name])}" '
                         f'title="{e(HUMAN_GATE_AFTER[name])}"></i>')
    rows = [[(e(stage_name(n)), 'id'), '<div class="who">'
             + (''.join(persona_label(p, writers) for p in cmds[n]['personas']) or '<span class="note">none</span>')
             + '</div>'] for n in PIPELINE if n in cmds]
    loops = ''.join(f'<li><span class="id">{e(stage_name(frm))} → {e(stage_name(to))}</span> {e(label)}</li>'
                    for frm, to, label, _, _ in LOOPS)
    return (f'<div class="strip">{"".join(parts)}</div>'
            f'<h4>Goes back</h4><ul class="loops">{loops}</ul><p class="note">{e(ROUND_CAP_NOTE)}</p>'
            + table(['Stage', 'Personas'], rows))


def wrap(text, width):
    """Greedy word wrap by character count, for SVG text (no layout engine)."""
    lines, line = [], ''
    for word in text.split():
        if line and len(line) + 1 + len(word) > width:
            lines.append(line)
            line = word
        else:
            line = f'{line} {word}'.strip()
    return lines + ([line] if line else [])


def pipeline_flow(cmds, writers):
    """The pipeline as an inline SVG flowchart: one box per stage, top to bottom,
    with what it does, who does it and what it leaves behind. Every arrow names
    what passes along it; orange diamonds are the human decisions. The grey
    arrows on the right are LOOPS, the routes back to an earlier stage. Themed
    through the page's CSS variables."""
    X, W = 24, 560
    PAD, LINE = 20, 21
    LABEL_W, LANE = 440, 18                   # room for a loop label, gap between loop lanes
    SVGW = X + W + LABEL_W + LANE * len(LOOPS) + 24
    out, y = [], 16

    def box(name, x, w, y):
        c = cmds[name]
        chars = (w - 2 * PAD) // 8.6
        desc = wrap(c['description'], int(chars))
        who = c['personas'] or []
        who_lines, cur = [], []
        for p in who:                          # persona names wrap as units
            if cur and len(', '.join(cur + [p])) + 5 > (w - 2 * PAD) // 8.6:
                who_lines.append(cur)
                cur = []
            cur.append(p)
        if cur:
            who_lines.append(cur)
        h = PAD + 24 + len(desc) * LINE + 8 + max(1, len(who_lines)) * LINE + LINE + PAD - 6
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="0" class="f-box"/>')
        ty = y + PAD + 16
        out.append(f'<text x="{x + PAD}" y="{ty}" class="f-cmd">{e(stage_name(name))}</text>')
        ty += 8
        for line in desc:
            ty += LINE
            out.append(f'<text x="{x + PAD}" y="{ty}" class="f-desc">{e(line)}</text>')
        ty += 8
        if who_lines:
            for i, group in enumerate(who_lines):
                ty += LINE
                spans = []
                for j, p in enumerate(group):
                    cls = 'f-write' if p in writers else 'f-read'
                    sep = ', ' if j < len(group) - 1 or i < len(who_lines) - 1 else ''
                    spans.append(f'<tspan class="{cls}">{e(p)}</tspan>{e(sep)}')
                lead = '<tspan class="f-label">Who </tspan>' if i == 0 else '<tspan class="f-label">    </tspan>'
                out.append(f'<text x="{x + PAD}" y="{ty}" class="f-who">{lead}{"".join(spans)}</text>')
        else:
            ty += LINE
            out.append(f'<text x="{x + PAD}" y="{ty}" class="f-who"><tspan class="f-label">Who </tspan>'
                       f'<tspan class="f-read">the session itself</tspan></text>')
        ty += LINE
        out.append(f'<text x="{x + PAD}" y="{ty}" class="f-out"><tspan class="f-label">Leaves </tspan>'
                   f'{e(STAGE_OUTPUT.get(name, ""))}</text>')
        return h

    def arrow(x, y1, y2, label=None):
        out.append(f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2 - 2}" class="f-edge" marker-end="url(#f-arw)"/>')
        if label:
            out.append(f'<text x="{x + 12}" y="{(y1 + y2) / 2 + 5}" class="f-edge-label">{e(label)}</text>')

    cx = X + W / 2
    edge_label = {'intake': 'intake summary', 'spec': 'draft spec', 'plan': 'draft plan', 'build': 'candidate commits',
                  'test': 'VERIFY PASS', 'review': 'clean review and evidence', 'release': 'GO and rollback plan'}
    after_gate = {'spec': 'approved spec', 'plan': 'approved plan', 'release': None}
    main = [n for n in PIPELINE if n in cmds]
    boxes = {}
    for i, name in enumerate(main):
        h = box(name, X, W, y)
        boxes[name] = (y, h)
        y += h
        nxt = main[i + 1] if i + 1 < len(main) else None
        if name in HUMAN_GATE_AFTER:
            arrow(cx, y, y + 34, edge_label.get(name))
            gy = y + 34 + 15
            out.append(f'<rect x="{cx - 13}" y="{gy - 13}" width="26" height="26" class="f-diamond" '
                       f'transform="rotate(45 {cx} {gy})"/>')
            out.append(f'<text x="{cx + 32}" y="{gy + 5}" class="f-gate">You decide: {e(HUMAN_GATE_AFTER[name])}</text>')
            y = gy + 15
            if nxt:
                arrow(cx, y, y + 34, after_gate.get(name))
                y += 34
        elif nxt:
            gap = 46
            arrow(cx, y, y + gap, edge_label.get(name))
            y += gap

    # Loops: out of the top of the source box's right edge, up a lane, into the
    # bottom of the target box's right edge. Lanes are grouped by target, the
    # nearest target innermost, so few lines cross.
    right = X + W
    loops = [l for l in LOOPS if l[0] in boxes and l[1] in boxes]
    loops.sort(key=lambda l: (-main.index(l[1]), main.index(l[0])))
    outgoing, incoming = {}, {}
    for lane, (frm, to, label, _, _) in enumerate(loops):
        k_out = outgoing.setdefault(frm, 0)
        outgoing[frm] += 1
        k_in = incoming.setdefault(to, 0)
        incoming[to] += 1
        sy = boxes[frm][0] + 24 + k_out * 26
        ty = boxes[to][0] + boxes[to][1] - 14 - k_in * 16
        lx = right + LABEL_W + lane * LANE
        out.append(f'<path d="M{right},{sy} H{lx} V{ty} H{right + 2}" class="f-back" marker-end="url(#f-arw)"/>')
        out.append(f'<text x="{right + 10}" y="{sy - 6}" class="f-edge-label">{e(label)}</text>')
    height = y + 16
    svg = (f'<svg viewBox="0 0 {SVGW} {height}" role="img" aria-label="The pipeline from intake to /release: each '
           'stage, who runs it and what it leaves behind, the three human decisions, and the routes back to an '
           'earlier stage.">'
           '<defs><marker id="f-arw" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
           'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" class="f-arw"/></marker></defs>'
           + ''.join(out) + '</svg>')
    return ('<figure class="flow">' + '<div class="flow-scroll">' + svg + '</div>'
            '<figcaption>Every arrow names what it carries. Nothing reaches the next stage past an orange diamond '
            'until you decide. /test runs after every /build and decides whether the change needs verifying; /review needs its result. '
            'The grey arrows on the right go back to an earlier stage. ' + e(ROUND_CAP_NOTE) +
            '</figcaption></figure>')


# The harness's shared vocabulary. Each entry names the file that defines it
# and the exact text that must still appear there; render() fails when it does
# not, so a renamed marker cannot leave this page describing the old one.
# The task, decision and checkpoint ids come from plan-quality-gates.md §3.
CONVENTIONS = [
    ('Ids', '`ws-<name>`', 'A workstream in the plan, e.g. `ws-main`', '/plan', 'references/templates/plan.md', 'ws-'),
    ('Ids', '`SEC-#`', 'A security finding', 'security-auditor', 'agents/security-auditor.md', 'SEC-'),
    ('Ids', '`DIST-#`', 'A retries, ordering or concurrency finding', 'distributed-systems-reviewer', 'agents/distributed-systems-reviewer.md', 'DIST-'),
    ('Ids', '`BLIND-#`', 'A finding from the review that never saw the goal', 'blind-reviewer', 'agents/blind-reviewer.md', 'BLIND-'),
    ('Ids', '`NNNN-title.md`', 'An architecture decision, 4-digit, never renumbered', 'you', 'skills/adr-recording/SKILL.md', 'NNNN'),
    ('Ids', '`~~T003~~ superseded by T007`', 'A dropped task keeps its id; the next one takes a new number', '/plan', 'references/plan-quality-gates.md', 'superseded by'),
    ('Ids', 'marked withdrawn', 'A withdrawn requirement keeps its id', '/spec', 'references/spec-quality-gates.md', 'marked withdrawn'),
    ('Fixed forms', '`### Requirement: REQ-001 — Title`', 'One requirement, followed by a `Source:` line', '/spec', 'references/templates/spec.md', '### Requirement: REQ-'),
    ('Fixed forms', '`#### Scenario: Name`', 'One case, written as GIVEN / WHEN / THEN', '/spec', 'references/templates/spec.md', '#### Scenario:'),
    ('Fixed forms', '`**Files/areas likely touched:**`', 'The places a task changes; plan recall reads this list', '/plan', 'references/templates/task.md', '**Files/areas likely touched:**'),
    ('Fixed forms', '`**Change-surface search:**`', 'The search that finds every consumer; /build reruns it', '/plan', 'references/templates/task.md', '**Change-surface search:**'),
    ('Fixed forms', '`path` — unchanged — reason', 'A place checked and deliberately left alone', '/plan', 'references/templates/task.md', 'unchanged — '),
    ('Fixed forms', '`MUST` / `SHOULD` / `MAY`', 'RFC 2119 obligation in a requirement; a SHOULD names its exception, a MAY needs no evidence', '/spec', 'skills/spec-driven-development/SKILL.md', 'RFC 2119'),
    ('Fixed forms', '`When <trigger>, the <system> MUST <response>.`', 'A requirement statement in an EARS pattern: ubiquitous, While, When, Where, If … then, or combined', '/spec', 'references/templates/spec.md', 'EARS pattern'),
    ('Fixed forms', '`Refs: LD-442` / `Task: T002`', 'Git trailers ending a ticket commit; `recall.py --trailer-only` reads `Refs:`', 'executor', 'skills/executor-development-discipline/SKILL.md', '### Ticket trailers'),
    ('Fixed forms', '`<type>[scope]: <description>`', 'Commit subject when the repository has no convention of its own', 'executor', 'skills/executor-development-discipline/SKILL.md', 'use Conventional Commits'),
    ('Fixed forms', '`path.md` §Section, `test-engineer` §6', 'A reference to a section; CI fails when the heading is gone', 'every file', '../tools/checks/check-references.py', 'NAMED = re.compile'),
    ('Fixed forms', 'One instruction per sentence, 20 words or fewer', 'Prose a person reads: active voice, one word for one thing, steps in a list, result first; `check-writing.py` measures ADR sentences', 'every stage', 'AGENTS.md', 'ASD-STE100'),
    ('Fixed forms', '`file:line`', 'How evidence and findings point at code', 'reviewers', 'agents/blind-reviewer.md', 'file:line'),
    ('Status words', 'Draft / Approved / Needs reapproval / Superseded', 'Spec header; only a human sets Approved', '/spec', 'references/spec-quality-gates.md', 'Needs reapproval'),
    ('Status words', 'New / Modify / Remove / Rename / Bugfix', 'Spec `Change kind`', '/spec', 'references/templates/spec.md', 'Change kind:'),
    ('Status words', 'Pending / Done', 'Task status in the todo; flipped to Done in the commit that finishes it', 'executor', 'references/templates/task.md', '**Status:** Pending'),
    ('Status words', 'BUILD COMPLETE / BUILD BLOCKED', 'The /build result', '/build', 'commands/build.md', 'BUILD COMPLETE'),
    ('Status words', 'VERIFY PASS / NOT REQUIRED / FAIL / BLOCKED', 'The /test result', '/test', 'commands/test.md', 'VERIFY BLOCKED'),
    ('Status words', 'BLOCKER / REQUIRED / ADVISORY', 'How serious a review finding is: the reviewer sets it, /release decides on it', 'reviewers', 'references/findings.md', '## Dispositions'),
    ('Status words', 'killed / survived', 'A mutation probe: a surviving mutant is a missing test', 'test-engineer', 'agents/test-engineer.md', 'has survived'),
    ('Status words', 'Weakened tests: none found / Not verified', 'The /review result of the weakened-test guard', '/review', 'commands/review.md', 'Weakened tests: none found'),
    ('Status words', 'GO / NO-GO / SHIP BLOCKED', 'The /release decision', '/release', 'commands/release.md', 'SHIP BLOCKED'),
    ('Status words', 'Open / Mitigated / Fixed — <check>', 'A failure row in the observation log; Fixed names the check that catches it', 'you', '../docs/observation-log.md', 'Fixed — <check>'),
    ('Flags', '`OPEN QUESTION:` block', 'A choice that is yours; the spec cannot be approved while one remains', '/spec', 'skills/spec-driven-development/SKILL.md', 'OPEN QUESTION:'),
    ('Flags', '`SPEC CONFLICT`', 'The spec promises what the code or plan cannot deliver; back to /spec', '/plan, /build', 'commands/plan.md', 'SPEC CONFLICT'),
    ('Flags', 'Not surveyed', 'Not looked at, so not known', 'repo-recon, /spec', 'references/repository-precedent.md', 'Not surveyed'),
    ('Flags', 'No precedent found for', 'Looked at; the repository gives no guidance', 'repo-recon, /spec', 'references/repository-precedent.md', 'No precedent found for'),
    ('Flags', 'Not verified', 'A check that did not run; never read as "works"', 'personas', 'agents/code-reviewer.md', 'Not verified'),
    ('Flags', '`Needs real-browser check: REQ-x — …`', 'Browser behavior the executor cannot prove; /test does it', 'executor', 'commands/build.md', 'Needs real-browser check'),
    ('Flags', '`Handoff:`', 'The last line of a stage, naming the next one', 'each stage', 'references/templates/plan.md', 'Handoff:'),
    ('Paths', '`docs/tickets/[TICKET]/[TICKET]-SPEC.md`', 'The one spec per ticket; any other spelling fails CI', '/spec', 'references/templates/plan.md', 'docs/tickets/[TICKET]/[TICKET]-SPEC.md'),
    ('Paths', '`docs/tickets/[TICKET]/[TICKET]-plan.md`, `-todo.md`', 'The plan and its task packets', '/plan', 'references/templates/plan.md', 'docs/tickets/[TICKET]/[TICKET]-'),
    ('Paths', '`docs/tickets/<TICKET>/<TICKET>.sarif`', 'The review findings as SARIF 2.1.0, one file per ticket; disposition decides the level (error / warning / note)', '/review', 'commands/review.md', 'docs/tickets/<TICKET>/<TICKET>.sarif'),
]
# Where a convention comes from, when it is an outside standard rather than
# the harness's own; keyed by the marker shown in CONVENTIONS.
ORIGIN = {
    '`NNNN-title.md`': 'Nygard ADRs, MADR-style numbering',
    '`### Requirement: REQ-001 — Title`': 'OpenSpec (ADR 0040)',
    '`#### Scenario: Name`': 'Gherkin / BDD, via OpenSpec',
    '`MUST` / `SHOULD` / `MAY`': 'RFC 2119, RFC 8174',
    '`When <trigger>, the <system> MUST <response>.`': 'EARS (Mavin et al., 2009)',
    '`Refs: LD-442` / `Task: T002`': 'git trailers',
    '`<type>[scope]: <description>`': 'Conventional Commits 1.0',
    'One instruction per sentence, 20 words or fewer': 'ASD-STE100 (its rules, not its dictionary)',
    '`file:line`': 'GNU error-message format',
    '`docs/tickets/<TICKET>/<TICKET>.sarif`': 'SARIF 2.1.0 (OASIS)',
    'killed / survived': 'Mutation testing',
}
# Seen in the target projects' history, not defined by any harness file.
OBSERVED = [
    ('`feat(area): … (LD-442 T002)`', 'Commit subject: conventional type, then ticket and task id. Older history; `recall.py --subject-only` reads it. New commits use the `Refs:` trailer.'),
    ('`(LD-442 review R-04)`', 'Review fix commits numbered by the review run; no reviewer file defines `R-##`.'),
]


def id_table():
    """Rows of plan-quality-gates.md §3, the owner table for REQ, DEC, TD, T and CP."""
    text = read(CLAUDE / 'references/plan-quality-gates.md')
    section = text.split('## 3.', 1)[1].split('\n## ', 1)[0]
    rows = []
    for line in section.splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) == 4 and cells[0].startswith('`') and cells[0] != '`Id`':
            rows.append(cells)
    if not rows:
        raise SystemExit('harness-map: plan-quality-gates.md §3 id table not found')
    return rows


def loops():
    """LOOPS, each checked against the command that defines the route."""
    flat = lambda t: ' '.join(t.split())
    missing = [f'{src}: {needle!r}' for _, _, _, src, needle in LOOPS
               if flat(needle) not in flat(read((CLAUDE / src).resolve()))]
    missing += [f'unknown stage in LOOPS: {a} -> {b}' for a, b, *_ in LOOPS if a not in PIPELINE or b not in PIPELINE]
    if missing:
        raise SystemExit('harness-map: routes back no longer found in their source:\n  ' + '\n  '.join(missing))


def conventions():
    """CONVENTIONS, each checked against the file that defines it."""
    missing = [f'{src}: {needle!r}' for _, _, _, _, src, needle in CONVENTIONS
               if needle not in read((CLAUDE / src).resolve())]
    missing += [f'ORIGIN key not in CONVENTIONS: {k}' for k in ORIGIN if k not in {c[1] for c in CONVENTIONS}]
    if missing:
        raise SystemExit('harness-map: conventions no longer found in their source:\n  ' + '\n  '.join(missing))
    return CONVENTIONS


LIFECYCLE = [('SessionStart', None, 'Session starts'),
             ('PreToolUse', 'Agent|Task', 'A persona is dispatched'),
             ('PreToolUse', 'Bash', 'Any shell command'),
             ('SubagentStop', None, 'A writer tries to finish')]


def table(heads, rows, cls=''):
    """A table from plain lists. A cell is its HTML, or (HTML, css class). Every cell after the
    first carries its column name, which the phone layout prints when a row stacks."""
    out = ['<div class="tablewrap"><table' + (f' class="{cls}"' if cls else '') + '><thead><tr>'
           + ''.join(f'<th scope="col">{e(h)}</th>' for h in heads) + '</tr></thead><tbody>']
    for row in rows:
        out.append('<tr>')
        for i, cell in enumerate(row):
            body, css = cell if isinstance(cell, tuple) else (cell, '')
            out.append('<td' + (f' class="{css}"' if css else '') + (f' data-label="{e(heads[i])}"' if i else '')
                       + f'>{body}</td>')
        out.append('</tr>')
    out.append('</tbody></table></div>')
    return ''.join(out)


def inventory(items):
    """[(id, text)] as a list in two columns that read top to bottom."""
    return (f'<ul class="inv" style="--rows:{(len(items) + 1) // 2}">'
            + ''.join(f'<li><span class="id">{e(a)}</span><span>{e(b)}</span></li>' for a, b in items) + '</ul>')


def filter_box(scope, label):
    """A text filter over the rows inside #scope. Scripting shows and runs it."""
    return (f'<p class="filter"><label for="filter-{scope}">{e(label)}</label>'
            f'<input type="search" id="filter-{scope}" data-scope="{scope}" autocomplete="off">'
            '<span class="muted" role="status" hidden>Nothing matches.</span></p>')


def render():
    settings = json.loads(read(CLAUDE / 'settings.json'))
    persona_rows = personas()
    writers = {p['name'] for p in persona_rows if p['writer']}
    cmds = commands([p['name'] for p in persona_rows])
    rules, other_sections = agents_rules()
    hook_rows = hooks(settings, persona_rows)
    ref_rows = references()
    skill_rows = skills()
    steps = ci_steps()
    adr_rows = adrs()
    templates = [r for r in ref_rows if r[0].startswith('templates/')]
    refs = [r for r in ref_rows if not r[0].startswith('templates/')]
    dispatched_by = {p['name']: [f'/{n}' for n in PIPELINE if p['name'] in cmds.get(n, {}).get('personas', [])]
                     for p in persona_rows}

    ids = id_table()
    conv = conventions()
    loops()
    runner_rows = runners()
    sections = [('pipeline', 'Pipeline', len([n for n in PIPELINE if n in cmds])),
                ('runners', 'Run tools', len(runner_rows)),
                ('personas', 'Personas', len(persona_rows)), ('guards', 'Guards', len(hook_rows)),
                ('conventions', 'Conventions', len(ids) + len(conv)),
                ('session', 'Session setup', len(rules)), ('skills', 'Skills', len(skill_rows)),
                ('references', 'References', len(ref_rows)), ('ci', 'Self-tests', len(steps)),
                ('decisions', 'Decisions', len(adr_rows))]
    lede = ('How a ticket moves through the Claude Code harness, who does the work at each step, and which '
            'rules the host enforces. Generated from the harness files; CI fails when it is out of date.')

    out = ['<!doctype html>', '<html lang="en">', '<head>', '<meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">',
           '<title>Harness Map</title>',
           f'<meta name="description" content="{html.escape(lede.split(". ")[0])}.">',
           '<!-- Generated by tools/checks/harness-map.py. Do not edit by hand; CI fails when this page is stale. -->',
           '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible+Mono:wght@400;500&family=Chivo+Mono:wght@400;500;800&family=Host+Grotesk:wght@400;500&family=Inter:wght@400;600&family=JetBrains+Mono:wght@400;500&family=Space+Grotesk:wght@500;700&display=swap">',
           '<style>' + CSS + skin_css() + '</style>',
           # Scripting hides what it controls; without it every view and row stays on the page.
           # A saved look applies before the first paint.
           "<script>document.documentElement.className='js';"
           "var k=null;try{k=localStorage.getItem('harness-map-skin')}catch(err){}"
           f"if({json.dumps([k for k, *_ in SKINS])}.indexOf(k)<0)k='{DEFAULT_LOOK}';"
           "document.documentElement.dataset.scheme=k</script>",
           '</head>', '<body>', '<div class="layout">',
           '<nav class="index" aria-label="Sections"><strong>Harness map</strong>'
           + ''.join(f'<a href="#{i}">{e(t)}<span>{n}</span></a>' for i, t, n in sections)
           + '<strong class="skins-label" id="skins-label">Look</strong><div class="skins" role="group" '
           'aria-labelledby="skins-label">'
           + ''.join(f'<button type="button" data-skin="{k}" aria-pressed="{str(k == DEFAULT_LOOK).lower()}">{e(n)}</button>'
                     for k, n, *_ in SKINS) + '</div></nav>',
           '<main>',
           f'<header class="top"><h1>Harness Map</h1><p>{e(lede)}</p></header>']

    # Pipeline
    out.append('<section id="pipeline"><h2>Pipeline</h2>'
               '<p class="summary">Commands run in this order, and a stage can send the ticket back. '
               'Personas never start other personas. '
               'The rows with a diamond are decisions only you make.</p>'
               '<p class="legend"><span><i class="diamond" aria-hidden="true"></i>you decide</span>'
               '<span><span class="persona write">executor</span> can change files</span>'
               '<span><span class="persona">code-reviewer</span> read-only</span></p>')
    views = {'list': ('Stage list', pipeline_list),
             'strip': ('Strip', pipeline_strip),
             'flow': ('Flowchart', pipeline_flow)}
    out.append('<div class="tabs" role="tablist" aria-label="Pipeline views">')
    for key in PIPELINE_VIEWS:
        on = key == DEFAULT_VIEW
        out.append(f'<button type="button" role="tab" id="tab-{key}" aria-controls="view-{key}" '
                   f'aria-selected="{"true" if on else "false"}" tabindex="{0 if on else -1}" data-view="{key}">'
                   f'{e(views[key][0])}</button>')
    out.append('</div>')
    for key in PIPELINE_VIEWS:
        label, view = views[key]
        out.append(f'<div role="tabpanel" id="view-{key}" aria-labelledby="tab-{key}" '
                   f'class="view{" on" if key == DEFAULT_VIEW else ""}"><h3>{e(label)}</h3>'
                   + view(cmds, writers) + '</div>')
    for name in sorted(n for n in cmds if n not in PIPELINE):
        out.append(f'<p class="note">Outside the pipeline: <code>/{e(name)}</code>: {e(cmds[name]["description"])}.</p>')
    out.append('</section>')

    # Run tools
    out.append(f'<section id="runners"><h2>Run tools</h2>'
               f'<p class="summary">{len(runner_rows)} script(s) in <code>tools/run</code> that you run by hand '
               'during ticket work. The pipeline works without them.</p>')
    out.append(table(['Script', 'Exit codes', 'Tested by'],
                     [[f'<code>{e(name)}</code><span class="sub">{e(what)}</span>', e(exits),
                       ('<br>'.join(e(t) for t in tested) or 'none', 'tested')]
                      for name, what, exits, tested in runner_rows]))
    out.append('</section>')

    # Personas
    ordered = sorted(persona_rows, key=lambda p: (not p['writer'], p['name']))
    out.append(f'<section id="personas"><h2>Personas</h2>'
               f'<p class="summary">{len(persona_rows)} personas; {len(writers)} can change files. Read-only is a '
               'tool grant, not an instruction.</p>')
    rows = []
    for p in ordered:
        access = '<span class="badge write">writes</span>' if p['writer'] else '<span class="badge">read-only</span>'
        if p['isolation']:
            access += f' <span class="badge">{e(p["isolation"])}</span>'
        rows.append([f'{persona_label(p["name"], writers)}<span class="sub">{e(first_sentence(p["description"], 140))}</span>',
                     access, (e(p['model']), 'id nowrap'), e(p['effort'] or 'not set'), (e(p['maxTurns']), 'num'),
                     (e(', '.join(dispatched_by[p['name']]) or 'direct use'), 'id'),
                     ('<br>'.join(e(s[:-3]) for _, s in p['hooks']) or 'none', 'id nowrap')])
    out.append(table(['Persona', 'Access', 'Model', 'Effort', 'Max turns', 'Started by', 'Hooks'], rows))
    out.append('</section>')

    # Guards
    out.append('<section id="guards"><h2>Guards</h2>'
               '<p class="summary">Rules the host enforces, in the order they fire. A guard here cannot be argued '
               'past; each one has a self-test.</p>')
    guard_heads = ['Hook', 'Applies to', 'What it does', 'Tested by']
    tested_by = lambda tests: ('<br>'.join(e(t.rsplit('/', 1)[1]) for t in tests) or 'none', 'tested')
    placed = set()
    for event, matcher, title in LIFECYCLE:
        rows = [r for r in hook_rows if r[1] == event and (matcher is None or r[2] == matcher)]
        if not rows:
            continue
        placed.update((r[0], r[1], r[2]) for r in rows)
        out.append(f'<h3>{e(title)} <code>{e(event)}</code>' + (f' <code>{e(matcher)}</code>' if matcher else '') + '</h3>'
                   + table(guard_heads, [[(e(script), 'id'), e(scope), e(summary), tested_by(tests)]
                                         for script, _, _, scope, summary, tests in rows], 'cols-guard'))
    rest = [r for r in hook_rows if (r[0], r[1], r[2]) not in placed]
    if rest:
        out.append('<h3>Other</h3>'
                   + table(guard_heads, [[(e(script), 'id'), f'{e(ev)}, {e(scope)}', e(summary), tested_by(tests)]
                                         for script, ev, _, scope, summary, tests in rest], 'cols-guard'))
    out.append('</section>')

    # Conventions
    out.append('<section id="conventions"><h2>Conventions</h2>'
               '<p class="summary">The ids, fixed forms, status words and flags every stage reads and writes. '
               'Each names the file that defines it; this page fails to build if one disappears from there. '
               'A row names its origin when the convention comes from an outside standard.</p>'
               + filter_box('conventions', 'Filter conventions'))
    conv_heads = ['Convention', 'Means', 'Owner', 'Defined in']
    groups = {'Ids': [[(e(ident), 'id nowrap'), f'{e(meaning)} <span class="sub">in the {e(lives)}</span>',
                       (e(owner), 'id'), ('references/plan-quality-gates.md', 'id')]
                      for ident, lives, owner, meaning in ids]}
    for grp, marker, meaning, owner, src, _ in conv:
        shown = src.replace('../docs/', 'docs/').replace('../tools/', 'tools/')
        origin = f'<span class="sub">Origin: {e(ORIGIN[marker])}</span>' if marker in ORIGIN else ''
        groups.setdefault(grp, []).append([(literal(marker), 'id'), e(meaning), (e(owner), 'id'), (e(shown) + origin, 'id')])
    notes = {'Ids': 'never renumbered; one owner each'}
    for grp, rows in groups.items():
        out.append(f'<div class="group"><h3>{e(grp)}</h3>'
                   + (f'<p class="note">{e(notes[grp])}</p>' if grp in notes else '')
                   + table(conv_heads, rows, 'cols-conv') + '</div>')
    out.append('<div class="group"><h3>Seen in project history</h3><p class="note">not defined by the harness</p>'
               + table(['Convention', 'Means'], [[(literal(marker), 'id'), e(meaning)] for marker, meaning in OBSERVED],
                       'cols-conv') + '</div>')
    out.append('</section>')

    # Session setup
    env = settings.get('env', {})
    pins = [(k, v) for k, v in sorted(env.items()) if k.startswith('CLAUDE_CODE_')]
    sandbox = settings.get('sandbox', {})
    perms = settings.get('permissions', {})
    read_denied = [r for r in perms.get('deny', []) if r.startswith('Read(')]
    defaults = [
        ('model', settings.get('model', 'not set')),
        ('effortLevel', settings.get('effortLevel', 'not set')),
        ('advisorModel', settings.get('advisorModel', 'not set')),
        ('modelSettings', ', '.join(f'{k} → {v.get("effortLevel", v)}' if isinstance(v, dict) else f'{k} → {v}'
                                    for k, v in sorted(settings.get('modelSettings', {}).items())) or 'not set'),
        ('permissions', f'{perms.get("defaultMode", "default")}, {len(perms.get("allow", []))} allow, '
                        f'{len(perms.get("deny", []))} deny'),
        ('sandbox', f'{"on" if sandbox.get("enabled") else "off"} (adr 0085), '
                    f'{len(read_denied)} credential files denied to Read'),
        ('worktree.baseRef', settings.get('worktree', {}).get('baseRef', 'not set')),
    ]
    out.append('<section id="session"><h2>Session setup</h2>'
               '<p class="summary">What every session loads: the rules in <code>AGENTS.md</code> and the pins in '
               '<code>settings.json</code>.</p><div class="two">'
               '<div><h3>AGENTS.md rules</h3><ol class="rules">')
    for title, lead, catches in rules:
        out.append(f'<li><b>{e(title)}</b>' + (f'<span class="sub">{e(lead)}</span>' if lead else '')
                   + (f'<span class="sub">Catches: {e(catches)}</span>' if catches else '') + '</li>')
    out.append('</ol></div><div><h3>settings.json env pins</h3><dl class="kv">')
    for k, v in pins:
        out.append(f'<dt>{literal(k.replace("CLAUDE_CODE_", ""))}</dt><dd><code>{e(str(v))}</code></dd>')
    out.append('</dl><h3>settings.json defaults</h3><dl class="kv">')
    for k, v in defaults:
        out.append(f'<dt>{e(k)}</dt><dd>{e(str(v))}</dd>')
    out.append(f'</dl><p class="note">AGENTS.md also covers: {", ".join(e(s) for s in other_sections)}.</p>'
               '</div></div></section>')

    # Skills
    explicit = [s for s in skill_rows if s[2]]
    out.append(f'<section id="skills"><h2>Skills</h2>'
               f'<p class="summary">{len(skill_rows)} skills. {len(explicit)} are explicit-only: a stage or role loads '
               'them, never a keyword match.</p>')
    for title, group in (('Explicit', explicit), ('On match', [s for s in skill_rows if not s[2]])):
        if group:
            out.append(f'<h3>{title}</h3>'
                       + table(['Skill', 'What it is for'],
                               [[(e(name), 'id'), e(first_sentence(desc, 160))] for name, desc, _ in sorted(group)],
                               'cols-conv'))
    out.append('</section>')

    # References
    out.append(f'<section id="references"><h2>References</h2>'
               f'<p class="summary">{len(refs)} references and {len(templates)} templates. Each rule is written once, '
               'here, and the commands point at it.</p>'
               f'<h3>Reference files</h3>{inventory(refs)}<h3>Templates</h3>{inventory(templates)}</section>')

    # Self-tests: one closed disclosure per step, so the list stays short and the reason is one click away.
    out.append(f'<section id="ci"><h2>Self-tests</h2>'
               f'<p class="summary">{len(steps)} CI steps on every push to main and every pull request. Runs that '
               'spend model tokens stay manual.</p>' + filter_box('ci', 'Filter steps')
               + f'<div class="steps" style="--rows:{(len(steps) + 1) // 2}">')
    for name, runs, comment in steps:
        out.append(f'<details><summary>{e(name)}</summary>' + (f'<p>{e(comment)}</p>' if comment else '')
                   + f'<p class="id">{"<br>".join(html.escape(r) for r in runs)}</p></details>')
    out.append('</div></section>')

    # Decisions
    out.append(f'<section id="decisions"><h2>Decisions</h2>'
               f'<p class="summary">{len(adr_rows)} architecture decisions; the twenty most recent below. Full index: '
               '<code>docs/adr/README.md</code>.</p>'
               + inventory([(num, title) for num, title, _ in adr_rows[-20:][::-1]]) + '</section>')

    out.append('<footer>Generated by tools/checks/harness-map.py from the stanimirdim92/harness repository sources. '
               'Do not edit by hand.</footer></main></div>')
    out.append('''<script>
(function () {
  var tabs = Array.prototype.slice.call(document.querySelectorAll('[role="tab"]'));
  function show(key, focus, keep) {
    tabs.forEach(function (tab) {
      var on = tab.dataset.view === key;
      tab.setAttribute('aria-selected', on ? 'true' : 'false');
      tab.tabIndex = on ? 0 : -1;
      document.getElementById('view-' + tab.dataset.view).classList.toggle('on', on);
      if (on && focus) { tab.focus(); }
    });
    if (!keep) { try { localStorage.setItem('harness-map-view', key); saved = key; } catch (err) {} }
  }
  var saved = null;
  try { saved = localStorage.getItem('harness-map-view'); } catch (err) {}
  tabs.forEach(function (tab, i) {
    tab.addEventListener('click', function () { show(tab.dataset.view); });
    tab.addEventListener('keydown', function (ev) {
      var step = ev.key === 'ArrowRight' ? 1 : ev.key === 'ArrowLeft' ? -1 : 0;
      if (step) { ev.preventDefault(); show(tabs[(i + step + tabs.length) % tabs.length].dataset.view, true); }
    });
  });
  if (!(saved && document.getElementById('view-' + saved))) { saved = null; }
  show(saved || '__DEFAULT_VIEW__', false, true);

  // Look: one of the palettes in the index; the choice stays in this browser.
  var looks = Array.prototype.slice.call(document.querySelectorAll('.skins button'));
  function look(key) {
    if (key === 'studio') { delete document.documentElement.dataset.scheme; } else { document.documentElement.dataset.scheme = key; }
    looks.forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.skin === key ? 'true' : 'false'); });
    try { localStorage.setItem('harness-map-skin', key); } catch (err) {}
    if (!saved) { show(lookView[key] || '__DEFAULT_VIEW__', false, true); }
  }
  var lookView = __LOOK_VIEW__;
  looks.forEach(function (b) { b.addEventListener('click', function () { look(b.dataset.skin); }); });
  look(document.documentElement.dataset.scheme || '__DEFAULT_LOOK__');

  // Filter: hide the rows that do not hold the text, then the groups left with no row.
  Array.prototype.forEach.call(document.querySelectorAll('.filter input'), function (input) {
    var scope = document.getElementById(input.dataset.scope);
    var rows = scope.querySelectorAll('tbody tr, details');
    var groups = scope.querySelectorAll('.group');
    var none = input.parentNode.querySelector('[role="status"]');
    input.addEventListener('input', function () {
      var q = input.value.trim().toLowerCase(), shown = 0;
      Array.prototype.forEach.call(rows, function (row) {
        row.hidden = row.textContent.toLowerCase().indexOf(q) === -1;
        if (!row.hidden) { shown += 1; }
      });
      Array.prototype.forEach.call(groups, function (group) {
        group.hidden = !group.querySelector('tbody tr:not([hidden])');
      });
      none.hidden = shown > 0;
    });
  });
})();
</script>'''.replace('__DEFAULT_VIEW__', DEFAULT_VIEW).replace('__DEFAULT_LOOK__', DEFAULT_LOOK).replace('__LOOK_VIEW__', json.dumps(LOOK_VIEW)))
    out.append('</body>\n</html>\n')
    return '\n'.join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--check', action='store_true', help='exit 1 if docs/harness-map.html is stale')
    args = parser.parse_args(argv)
    page = render()
    if args.check:
        current = OUT.read_text(encoding='utf-8') if OUT.is_file() else ''
        if current != page:
            print(f'{rel(OUT)} is stale: run python3 tools/checks/harness-map.py and commit the result', file=sys.stderr)
            return 1
        print(f'{rel(OUT)} is current')
        return 0
    OUT.write_text(page, encoding='utf-8')
    print(f'wrote {rel(OUT)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
