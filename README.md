# delegated-research — a Hermes skill for delegating research to subagents

Turn `delegate_task` fan-outs into work you can trust: briefs that make a failing child fail
loudly instead of bluffing, a three-tier audit (mechanical checker → one auditor child →
your own sign-off), and brief/compose templates that keep the parent's context small.

## What's inside

```
delegated-research/
├── SKILL.md                          # the procedure and the reasoning
├── scripts/claims.py                 # Tier 0 checker: quote + figure verification, exit codes
├── templates/research-brief.md       # gather brief skeleton
├── templates/compose-brief.md        # composer brief skeleton
└── references/
    ├── verification-contract.md      # clauses to paste, with the failure each prevents
    └── acceptance-checklist.md       # what to check before composing
```

## Install

```bash
git clone <this repo> ~/src/hermes-delegated-research
cp -r ~/src/hermes-delegated-research/delegated-research \
     ~/.hermes/skills/research/delegated-research
hermes skills list | grep delegated-research     # should show it enabled
```

Or symlink the folder; Hermes loads any directory with a `SKILL.md` under
`~/.hermes/skills/<category>/`.

## Requirements

- Hermes Agent with `delegate_task` (recent version; tested on the 0.23 line).
- Python 3.10+ for `scripts/claims.py` (stdlib only, no network).
- Nothing else. The skill is instruction-only — it works with whatever web tools your install
  has.

## Optional pieces you may or may not have

- **Named delegation routes** (`advanced-delegation` plugin, `delegation.backend: model_map`).
  If you have routes, the Routing section tells you how to pick one per task shape and why the
  route must be passed in the task object, not in the prose. Without routes, children run on
  your default child model and that section is a no-op.
- **A local zero-credit page reader** (a CLI around trafilatura/pdftotext that caches pages).
  The fetch ladder names it as the cheapest rung; without one, start at `web_search` and use
  `web_extract` only for walls. The skill's author has one; it is not included here.
- **`grounded-citations`** (bundled with Hermes on many installs). Its `sources.py` ledger
  composes with this: children return claims rows, you write the ledger.

## Quick start (the audit loop)

```bash
S=~/.hermes/skills/research/delegated-research/scripts/claims.py
PAGES=~/.cache/delegated-research/pages

# after children return and you've saved each fetched page's text:
python3 "$S" add-page "https://example.org/report.pdf" /tmp/report.txt --pages "$PAGES"

# rows.txt: one line per figure, from the child's claims block
python3 "$S" check rows.txt --pages "$PAGES"        # exceptions only
python3 "$S" verify-verdicts verdicts.txt --pages "$PAGES"
```

Row format: `claim name || value || url || exact sentence copied from that page`

## Where it came from

Distilled from real delegated-research runs — every rule in `SKILL.md` and
`references/verification-contract.md` exists because its absence produced a specific bad
report (a child returning confident citations from memory, a quote attached to a neighbouring
row, a percentage with an invisible denominator). Sanitized for sharing: no machine-specific
paths, route names, hooks, or cost figures from the author's box.

## License

MIT. Share, fork, adapt.
