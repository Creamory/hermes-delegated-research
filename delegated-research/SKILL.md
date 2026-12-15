---
name: delegated-research
description: "Use when delegating research or compose work to subagents."
version: 1.0.0
author: Cera
license: MIT
metadata:
  hermes:
    tags: [delegation, research, subagents, verification, citations, orchestration]
    category: research
---

# Delegated research

Subagents do the reading; the parent keeps the judgement. That only works if the brief makes
failing loudly cheaper than bluffing. Load this before dispatching any research, gathering,
extraction or compose task with `delegate_task`.

## When to use

Load before: any `delegate_task` whose child must read the web (research, extraction,
fact-gathering, monitoring); any two-hop gather → compose run; any case where a child's
output will carry numbers or citations into something a human acts on. Skip it for mechanical
code or file work, where a child's failure is visible in the artifact itself.

## The one failure that matters

A child whose search dies does not report failure — it writes a confident, URL-citing report
from model memory. Observed live: one child spent 80 s, returned a polished citation set, and
had completed zero retrievals. The tell was a URL ending `?utm_source=openai`: that parameter
is a ChatGPT-side artifact, not something a fetch produces.

Root cause, mechanical: children reach for `execute_code` to batch several searches, and a
subagent's `execute_code` approvals resolve non-interactively
(`delegation.subagent_auto_approve` defaults false → auto-deny). The child waits, then
improvises. Children DO have `web_search` and `web_extract` as direct tools, so the fix is
instruction, not configuration.

Rule 0 — in every research brief:

> Call the `web_search` and `web_extract` tools directly, one query per call. Never import
> `web_search` inside `execute_code` — that path is auto-denied for subagents, and you will be
> left writing from memory.

Rule 0b — the fetch ladder, cheapest first. Name the rung; do not let a child freestyle:

1. **A local reader, if the machine has one** — a CLI wrapping trafilatura (HTML) and
   `pdftotext`, printing the first ~12k chars and saving the full text to a path it prints.
   Zero credits, about a second per page, several URLs in parallel. Default for every URL you
   already have. Vanilla Hermes does not ship one; skip to 2 unless your setup provides it.
   Whatever reader a child uses, keep the saved page text — `scripts/claims.py` audits against
   it.
2. **`web_search`** — snippets only, discovery. Free and keyless when `web.search_backend` is
   pinned to a keyless backend (`ddgs`); a Tavily-backed search costs a credit per query, so
   never route search through the paid extractor.
3. **`web_extract`** — the paid reader (Tavily, ~0.2 credits, ~1 s). Use **only** when the free
   rung failed (JS-only page, bot wall, login) — that is what the credits are for.
4. **`curl` + `pdftotext` by hand** — last resort if both fail; label figures
   `[curl fallback]`.
5. **Browser tool** — interaction only (clicks, logins, JS apps), never plain reading: it
   returns rendered innerText full of consent banners and costs far more tokens.

## Routing

If your install exposes per-task delegation routes (the `advanced-delegation` plugin,
`delegation.backend: model_map` — inspect with `hermes delegation config --show` or your
`delegation` config), pick by task shape and **pass the route in the task object every time**:

| Task shape | Route tier |
|---|---|
| Extraction from named URLs, summarising fetched text, tidying | cheapest |
| Conflicting sources, reconciliation, a judgement call | cheapest at high effort |
| Multi-hop retrieval with no obvious source list, tool chaining | mid |
| Composition of a deliverable from a pack, formatting, computer use | mid-high |
| Top tier | almost never — no demonstrated edge over mid-high here, and quota burn |

- **The route is a parameter, not an inference.** A brief whose prose says "run this on the
  big model" still lands on the default route unless the task object carries the option. The
  completion banner names the model the child actually got, so read it before saying which
  model did the work; re-dispatch rather than describing the model you intended.
- On the default backend (no `model_map`) there are no per-task routes: children run on your
  configured child model and this section is a no-op. Do not invent route names.
- **Do not buy a higher tier to settle a taste call.** Whether a sentence reads right is the
  user's judgement; a bigger model adds opinions, not measurements. Escalate when there is a
  failure surface to catch — a contradicting source, a parse testable against text.
- **Scout tier, conditionally.** When the source set is unknown, split search from reading: a
  scout runs search-only, returns 5-8 candidate URLs with one line each, and a reader extracts
  only those and writes the report. Skip it when the brief already names the URLs — the extra
  spawn costs 17-25k prompt tokens to save an extraction that was never going to fail.
- **Budget every child.** A child has a per-turn cap on tool calls
  (`tool_loop_guardrails.loop_caps.max_web_searches`, default 50). Past it every `web_search`
  returns `Blocked … per-turn limit`; the child reliably retries the blocked call, then ends
  its run asking the parent how to proceed. A subagent cannot ask questions, so that spawn is
  lost. Put both clauses in every brief: *"After roughly N searches, stop and return what you
  have; list the sources you did not reach. Never end with a question — you cannot ask, and an
  unanswered question is a failed run."* A weak search backend makes this worse because poor
  snippets push the child to keep re-querying; the budget, not a bigger cap, is the fix.
- Choose the number of researchers for source coverage and the depth asked for; more children
  can raise quota use and latency without better findings. For a broad fan-out on a small
  host, run bounded sequential waves and verify actual child count and elapsed time.

## Procedure

1. **Pick the shape.** Gather → compose, not gather-and-compose in one hop. One batch of
   research children returning raw retrieved text + claims rows, then one composer working only
   from that pack. A dead gather is then visible instead of disguised as prose.
2. **Fill the brief from `templates/research-brief.md`.** Non-optional slots: named sources
   with URLs, explicit queries, a stop rule, the claims block, the verification block, the
   output shape. Never assert a premise — ask the question; a wrong framing propagates silently
   into every downstream artifact. Every task in a batch carries its own data in `context`: a
   goal with no rows and no URLs dispatches a child that will invent them. Read the assembled
   payload once before the call, and check every task's route against what you intended.
   **Do not block the dispatch on a clarify.** When the scope has a defensible default, state
   the default and cost cap in one line, dispatch, and adjust on the steer if the answer
   changes the shape. If a reply lands mid-run and contradicts the default, stop and re-brief.
3. **Watch the first 60 s.** Read the live transcript. If the child's first tool row is an
   error or an approval prompt, steer it or stop it; do not wait for a report that will be
   memory.
4. **Audit before believing.** Collect claims rows into one file, save the fetched page texts
   (step 0 below), run `python3 scripts/claims.py check <rows> --pages <dir>`, and read the
   exceptions — not the rows. Send only the residue to a Tier 1 auditor, re-check its quoted
   lines with `claims.py verify-verdicts`, then walk `references/acceptance-checklist.md`.
   Nothing from a child enters a deliverable until its retrieval rows exist.
5. **Compose** with `templates/compose-brief.md`: the composer gets the pack verbatim, the
   output shape, and "use only figures present in the pack".
6. **Recompute every derived number yourself** and check denominators and territorial bases
   against the pack, then say what you verified when handing over.

## Auditing in three tiers

One row per figure, pasted verbatim, is the whole contract:

```
claim name || value || url || exact sentence copied from that page
```

**Tier 0 — `scripts/claims.py`, zero judgement.** Saves pages and resolves each URL to its
saved text, proves the quote is present verbatim, proves the figure is on that page, catches a
quote that actually lives on a different page than the cited one, recognises figures derived
from other rows, and prints exceptions only. Measured on a 17-row, four-child run: 14 verified
on arrival, 3 flagged `NO_QUOTE` — one summary line plus three exception lines to read.

**Tier 1 — one auditor child, on the residue only.** `NO_QUOTE`, `AMBIGUOUS`, `VALUE_MISSING`,
contested rows. Give it the claim, the figure and the URLs — never the report prose, so it
cannot anchor on the author's wording — and require answer rows:
`claim || supports|contradicts|insufficient || the exact line it relied on`. Then Tier 0
re-checks that line (`claims.py verify-verdicts`). A rubber-stamping auditor cannot survive
that second pass; a prose auditor cannot be checked at all.

**Tier 2 — the parent.** What the deliverable asserts, whether the evidence set is sufficient
in kind, definitions and territorial bases, arithmetic that depends on the claim, sign-off.
Nothing else. Your context then scales with the number of exceptions, not the number of
claims.

Two blind spots survive every script:

- **Arithmetic.** Quote checks test that a citation exists and its quote is real; they do not
  compare the draft's figure with the source's. "3.8 million" against "3,800,000" passes
  clean. `claims.py` expands figures into written variants and spots arithmetic that produces
  a missing figure from other rows, but any figure the deliverable *computes* is still yours
  to recompute.
- **Attribution.** A number that is real, on the page and correctly quoted can still be
  attached to a neighbouring claim. Grep each load-bearing figure *with context*
  (`grep -o '.\{160\}<value>.\{200\}' page.txt`) so the sentence that owns it is in front of
  you, and treat any "zero", "eliminates" or "fully prevents" claim as needing a search for
  the negation before it is repeated. Details in the checklist.

An auditor's NOT FOUND is a prompt to check, never a verdict: an auditor mis-greps too (one
called a verbatim line NOT FOUND because its pattern landed on an adjacent table row). Same
for rewrites — take the finding, then test each replacement against the source text.

## Checker pitfalls (handled in claims.py — do not hand-roll them)

- **Ranges stay ranges.** "325 and 580 TWh" tokenised as one number invents a derivation from a
  figure nobody computed.
- **A single comma with three digits after it is a thousands separator.** `73,884` is 73884,
  not 73.884. Parse separators by digit count, not by symbol.
- **Quotes wrap.** A line without `||` continues the previous row; splitting on newlines turns
  one claim into two and the fragment looks fabricated.
- **Figures in table cells have no sentence to quote.** Accept `TABLE ROW: <cells>` as a quote
  — the verbatim check works the same; only then is `NO QUOTE` a real gap.
- **Never call a figure fabricated on one pattern miss.** Search written variants and read the
  matched line before accusing.

## Files

- `scripts/claims.py` — Tier 0 checker, verdict re-checker, and page saver. stdlib only, no
  network. Usage in its docstring; quick form below.
- `templates/research-brief.md` — gather brief skeleton, ready to fill.
- `templates/compose-brief.md` — composer brief skeleton.
- `references/verification-contract.md` — exact clauses to paste, with the failure each one
  prevents.
- `references/acceptance-checklist.md` — mechanical and by-eye checks before composing.

Quick form:

```bash
S=~/.hermes/skills/research/delegated-research/scripts/claims.py
PAGES=~/.cache/delegated-research/pages           # or pass --pages DIR
python3 "$S" add-page <url> page.txt --pages "$PAGES"   # one saved page per fetched URL
python3 "$S" check rows.txt --pages "$PAGES"            # exceptions only
python3 "$S" verify-verdicts verdicts.txt --pages "$PAGES"
```

If your install ships the bundled `grounded-citations` skill, its `scripts/sources.py` ledger
composes with this: children return claims rows, the parent writes the ledger (subagents
cannot run scripts), and `verify --evidence` covers citations for the final draft.

## Scope

Covers research, gathering, extraction and composition. Not covered: code work (delegation of
coding has its own lanes), Hermes mechanics (`delegation.*` keys, route config → the
`hermes-agent` skill and its docs), and mechanical fan-out where failure is visible in the
artifact itself (skip the contract there; it only adds words).
