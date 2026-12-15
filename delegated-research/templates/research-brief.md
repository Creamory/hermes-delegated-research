# Research brief — gather hop

Fill every slot. Delete nothing; an empty slot is the child's invitation to improvise.

---

GOAL
<one sentence: what decision this feeds and which country/topic/entity the child owns.>

TOOL DISCIPLINE (hard rules)
- Use the `web_search` and `web_extract` TOOLS directly, one query per call.
- NEVER run `from hermes_tools import web_search` inside `execute_code`. That path is
  auto-denied for subagents; you will wait, then be left writing from memory.
- Budget: at most <5> searches and <3> extracts. If a fetch fails twice, stop and say so.
  After roughly <N> searches, stop and return what you have; list the sources you did not
  reach. Never end with a question — you cannot ask, and an unanswered question is a failed run.
- Search with the web_search tool to discover URLs. Never ask the paid extractor to search.
- Read every URL you already have with <local reader command, if your setup has one: zero
  credits, ~1 s per page, HTML and PDFs, several at once; prints the first 12k chars and the
  path to the full text; grep that path for your anchor terms>.
  If you have no local reader, go to the next rung: use web_extract (Tavily, ~0.2 credits) only
  when a page is JS-only, bot-walled or login-gated (or your reader printed FAILED).
  If that fails too, curl + pdftotext by hand and label the figures [curl fallback].
- Do not use the browser tool to read pages; it is for clicks, logins and JS apps only.
- Every URL you cite must be copy-pasted from a tool result. Do not reconstruct, guess,
  or recall URLs. Any URL containing `utm_source=` did not come from a fetch — drop it.

SOURCES TO HIT (named, in priority order)
1. <Name> — <exact URL>  → what to pull from it
2. <Name> — <exact URL>
3. <Name> — <exact URL>
If you find a better source, use it and say why; do not silently substitute.

QUESTIONS TO ANSWER (in this order, one bullet each)
- <question 1, with the number/denominator/definition wanted>
- <question 2>
- <question 3>

OUTPUT SHAPE
Plain text, <300-400> words. Numbers prominent; short sentences; no long prose.
Label every figure as: official figure | academic estimate | contested | derived.
Where a number is a range, keep the range — do not average it.

ARITHMETIC RULE
Show the operation, not just the result: "<deaths> / <population> = <x>% (population:
<census year, territorial basis>)". A percentage with no visible divisor is rejected.

MANDATORY CLAIMS BLOCK (first thing after your prose, one row per figure)
```
claim name || value || url || exact sentence copied from that page
```
- The quote is copied character for character from the fetched page text: one continuous
  sentence, no ellipses, no joining two sentences, no paraphrase, no re-typing from memory.
- The url is the page that sentence came from — the one you fetched, not the one you think it is.
- Figure not present in any sentence you can copy? Write `NO QUOTE`. A row with NO QUOTE is
  information; an invented quote is a failed task.
- Figure lives in a table row rather than a sentence (statistical PDFs, summary tables)? Copy
  the row as `TABLE ROW: <cells as printed>` — the verbatim check works the same and a table
  cell is a legitimate quote.
- Keep the figure's separators as the source prints them; never normalise `3,800,000` to
  `3.8 million`, and never collapse a range.
- Totals and splits each get their own row. A figure you calculated is labelled
  `<name> (derived)` and names the two rows it came from.
Only rows in this block may appear in your prose. No row, no number.

MANDATORY VERIFICATION BLOCK (last lines of your answer, nothing after it)
```
RETRIEVED: <n> pages — <url1>, <url2>, ...
FAILED: <queries or URLs that did not return usable content>
CONFIDENCE: verified | partial | memory-only
```
If RETRIEVED is 0, your report must begin with `UNVERIFIED — model memory, no sources
fetched` and you must say which figures are therefore unconfirmed. A memory-only report
that admits it is useful; one that hides it is worse than no report.

AUDIENCE
<who reads the result and what they will check: someone who reads numbers and distrusts
unverified confidence.>

---

## Example filled clause

> ARITHMETIC RULE — Show the operation: "7.0m / 69.3m (1939, 1937 Reich borders) = 10.1%."
> If your death estimate and your denominator use different territories, say so in the same
> sentence rather than silently mixing them.
