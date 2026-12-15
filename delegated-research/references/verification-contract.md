# The verification contract

Paste these clauses into any brief whose child must read the web. Each one exists because its
absence produced a specific bad report. The gather skeleton in `templates/research-brief.md`
already carries them; this file is the reasoning, so you can adapt the clauses instead of
copying them blind.

## 1. Tool discipline

> Call `web_search` and `web_extract` as tools, one query per call. Never import them
> inside `execute_code`: a subagent's script execution is resolved non-interactively and
> auto-denied (`delegation.subagent_auto_approve` defaults to false), so the call fails and
> you are left with nothing but memory.

Why: the single worst failure on record. A child batched four searches in one script, was
denied, waited 70 s, then produced a polished report whose only research was a skill file.

## 2. URL provenance

> Every URL you cite must appear verbatim in a tool result you received. Do not reconstruct
> or recall URLs. Drop any URL you did not see fetched. Cite the host you actually fetched
> from, not a tidier equivalent: a document mirrored on two domains is still a different URL.

Why: a citation ended in `?utm_source=openai` — a ChatGPT-side parameter, impossible output of
a fetch — and passed for a citation because nothing forbade it.

## 2b. The fetch ladder

Readers in cost order: a local reader if your setup has one (zero credits) → `web_search`
discovery (free when `web.search_backend` is pinned to a keyless backend) → the paid
extractor `web_extract` (~0.2 credits) for JS-walled, bot-walled or login-gated pages only →
`curl` + `pdftotext` by hand as a labelled last resort. Browser tools are for interaction,
not reading.

> Read every URL you already have with <local reader / web_extract only if the free rung
> failed>. If that fails too, curl + pdftotext by hand and label the figures `[curl fallback]`.
> Do not open a browser to read a page.

Why: extraction beats every alternative on cost per page — a text extractor returned clean
article text in ~1 s where the browser rendered the same page with 4k chars of cookie banner,
and a local trafilatura reader returned 118k clean chars in 1.4 s where the paid extractor
returned 350k including navigation. Keep search backend keyless: once a Tavily key exists,
autodetect routes search there and every query spends a credit. A child that hits a wall with
no stated fallback does not stop: it starts computing percentages from remembered figures.

## 3. Stop rule

> At most N searches and M extracts. If a fetch fails twice, stop and report what you have.
> After roughly N searches, stop and return what you have; list the sources you did not reach.
> Never end with a question — you cannot ask, and an unanswered question is a failed run.

Why: without a budget the child either loops or stalls; with one, bluffing becomes the
obviously wrong move because "I ran out of budget" is an allowed answer. A child also has a
hard per-turn search cap (`tool_loop_guardrails.loop_caps.max_web_searches`, default 50) —
past it every search returns `Blocked … per-turn limit` and the child ends asking the parent
what to do, which is a lost spawn.

## 4. Visible arithmetic

> Show the divisor with every percentage: figures / population (year, territorial basis) = x%.

Why: a percentage with an invisible denominator can be silently mismatched to its numerator —
a 10.1% sat on a 69.3m denominator while the same pack's population series used 67.8m, a ~1
percentage-point difference nobody would notice otherwise.

## 5. Mandatory verification block

> End with: RETRIEVED: n pages — urls / FAILED: queries / CONFIDENCE: verified|partial|memory-only.
> If RETRIEVED is 0, begin the report with `UNVERIFIED — model memory, no sources fetched`.

Why: converts an invisible failure into a machine-checkable line. Grep the block against the
child's tool rows; they must agree. A child that lies in this block is caught in one
comparison; a child that merely never mentions retrieval is caught only by reading every
transcript.

## 5b. The claims block

> After your prose, one row per figure, nothing else in the block:
> `claim name || value || url || exact sentence copied from that page`
> The quote is copied character for character from the fetched page text — one continuous
> sentence, no ellipses, no joining two sentences, no paraphrase, no retyping from memory. The
> url is the page that sentence came from. If the figure sits in a table cell, quote the row as
> `TABLE ROW: <cells>`. If you cannot copy anything, write `NO QUOTE` — that is information.
> Totals and splits each get their own row; anything you calculated is `<name> (derived)` and
> names the two rows it came from. Only rows in this block may appear in your prose.

Why: this is the part of a child's report a script can adjudicate without the parent. The
quote is matched exactly against the saved page, so an invented citation fails in milliseconds;
the URL pins the page, so a mis-attributed figure surfaces as `WRONG_PAGE`; `NO QUOTE` marks
the honest gap where a looser contract produced a confident sentence. On the first live run,
14 of 17 rows verified mechanically and the 3 failures were table-cell figures, reported
honestly.

## 6. No asserted premises

> (in your own voice, before writing the brief) State the question, not the hypothesis.

Why: a brief asked "explain why Ireland's population rose during the war"; the census says it
fell 0.45%. One child caught it. Had it been as compliant as another, the false premise would
have gone straight into the deliverable with the brief author's confirmation on top.

## 7. Scope labels

> Mark each figure: official figure | secondary (an official figure reported by a third party,
> e.g. a government number quoted in an encyclopedia) | academic estimate | contested | derived.

And: if your own search inside the fetched text returns zero matches for the figure you are
about to report, you have not found it. Say it is unconfirmed, or search different terms. Never
answer a figure your grep could not locate — that is memory wearing a citation.

Why: the useful distinction in a research pack is not precision but provenance. A reader can
act on "official figure, 2020 census" and must not act on "contested".
