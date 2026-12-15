# Acceptance checklist

Run this before any child output enters a deliverable. Five minutes here is cheaper than a
wrong document with your name on it.

## 1. Did it retrieve anything?

Read the child's tool rows. `parent_session_id` on `sessions` gives the child session id;
`messages` gives its rows (adjust table names if your Hermes version differs).

```sql
select role, tool_name, length(content) as chars, substr(content,1,60)
from messages where session_id='<child id>' order by rowid;
```

Pass: at least one `web_extract` (or local-reader / `terminal(curl)`) row with chars > 0 that
actually returned page content — a search result row is **not** a retrieved page. A child
claiming `RETRIEVED: 1 page` off a snippet with a `?:~:text=` anchor retrieved nothing; that
anchor is a search-target artifact, not a fetched URL.
Fail: only `skill_view`, or `execute_code` rows that are errors, or `terminal` fiddling.
On fail: the report is model memory — re-dispatch with the contract, do not "verify" it.

Live check while running: read the live transcript (`~/.hermes/cache/delegation/live/` when
present, or the transcript path the dispatch returns). Steer or stop a child whose first tool
call errored; waiting only produces a confident bluff.

## 2. Do the citations exist where it says they do?

Take the URLs from the child's summary and confirm each appears in its tool output (not in
its own reasoning text). A URL that appears only in the answer is recollection.

Mechanical first: save the fetched page texts, put the children's claims blocks into one rows
file, and run `python3 scripts/claims.py check <rows> --pages <dir>`. It resolves each URL to
its saved page and returns `OK`, `DERIVED`, `AMBIGUOUS`, `NO_QUOTE`, `WRONG_PAGE`,
`VALUE_MISSING`, `NO_PAGE` or `REJECTED` — read the exceptions only. `NO_QUOTE` and `AMBIGUOUS`
go to a Tier 1 auditor; `WRONG_PAGE` means the quote belongs to another page (fix the URL, keep
the figure); `REJECTED` means nothing fetched contains that string. A grep hit proves a string
exists, never that it supports the claim — read the matched line before accepting it.

If a `grounded-citations` ledger exists (bundled skill, `scripts/sources.py`), `verify
draft.md --evidence --strict` settles the citation half for the deliverable itself; register the
audited rows into it before citing them, or `verify` will fail your own draft on an id it has
never seen.

## 3. Does the verification block agree with the tool rows?

`RETRIEVED: n` must equal the distinct successful fetches. Any `utm_source=`, any bare domain
without a path, any suspiciously convenient PDF link → treat as invented.

## 4. Arithmetic

Recompute every percentage, ratio and difference from the stated inputs. Check that the
denominator is the one the pack says to use, and that the territorial basis did not drift
between two adjacent numbers.

Quote verification passing says nothing about arithmetic — it checks that citations and quotes
exist, not that the draft's figure matches the source's. `claims.py` covers the variant search
and flags figures it can derive from other rows, but any figure the deliverable *computes*
(percentage, difference, multiple) is still yours to recompute from the stated inputs. Before
declaring a figure unsupported or fabricated, search variants by hand too
(`grep -E '3\.8 ?million|3,?800,?000' page.txt`): a miss on the literal form the report used
is the commonest false accusation, yours and an auditor's alike.

### Attribution, not just arithmetic

A number can be real, present on the page, correctly quoted, and still attached to the wrong
claim. This is the error that survives every script, and it is the commonest one left once
quotes pass. Grep the figure **with surrounding context**, never bare:

```bash
grep -o '.\{160\}66%.\{200\}' page.txt   # the sentence that owns the number
```

Three shapes it catches:

- **A figure borrowed from an adjacent row.** A child reported "808 copies of a false
  preference"; the source said 191 exact copies of one sentence, and 808 belonged to a
  different quote in the same thread. Gist right, number from a neighbouring claim.
- **A "zero" or "eliminated" claim.** Papers print the residual in prose beside a table of
  zeros. When a child reports zero failures or complete prevention, grep the source for the
  negation (`not zero`, `not all`, `residual`, `remaining`) before repeating it — a claim of
  perfection is the highest-risk class in a security or evaluation paper.
- **A pair quoted as one.** "89% and 84% on two data sets" where only 89% appears; the second
  number belonged to a different metric, threshold or paper. Check each member of a pair
  separately.

## 5. Scope and definition drift

- Is the figure for the same population the denominator describes (Japan proper vs empire,
  1937 Reich vs post-war Germany, Republic vs all-island Ireland)?
- Are overlapping categories being added (merchant marine + service dead + bombing)?
- Did the child answer the question asked, or a neighbouring one it found easier?

## 6. Then, and only then, compose

Pack into `templates/compose-brief.md`, keep ranges and [contested] markers, tell the composer
about any contradiction you already know about, and recompute its numbers again when it
returns. Report what you verified yourself, in one or two lines, not a replay.
