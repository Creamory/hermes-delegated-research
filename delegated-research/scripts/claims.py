#!/usr/bin/env python3
"""Tier 0 claim checker for delegated research.

The contract: a child returns one row per figure it wants to assert —

    claim || value || url || verbatim quote

Every check here is exact string matching or arithmetic. No model, no judgement,
no network. It resolves the URL to a saved page text file, proves the quote is
present verbatim, proves the figure appears in that page, recognises derived
figures (a sum, difference or ratio of other single-figure rows), and prints
exceptions only.

Pages: one text file per fetched URL, named sha256(url)[:12].txt inside a pages
directory (default: $DELEGATED_RESEARCH_PAGES or ~/.cache/delegated-research/pages).
Save a page with `add-page <url> <file>` — the file is the text your reader or
web_extract returned. A local reader that caches pages under the same naming needs
no step at all; otherwise add-page each page once.

Exit 1 if any row is REJECTED / WRONG_PAGE / VALUE_MISSING / NO_PAGE / NO_QUOTE / NO_URL.
Exit 0 when every row is OK, DERIVED or AMBIGUOUS (AMBIGUOUS is a Tier 1 job).

Usage:
    python3 claims.py add-page <url> <saved-text-file> [--pages DIR]
    python3 claims.py check rows.txt [--pages DIR] [--json] [--quiet]
    python3 claims.py verify-verdicts verdicts.txt [--pages DIR]

Row format (one per line; '#' starts a comment):
    claim name || value || https://url || the exact sentence from the page
    claim name || value || https://url || NO QUOTE

Verdict row format (from an auditor):
    claim name || supports|contradicts|insufficient || the exact line relied on
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import re
import shutil
import sys

DEFAULT_PAGES = os.path.expanduser(
    os.environ.get("DELEGATED_RESEARCH_PAGES", "~/.cache/delegated-research/pages")
)
FAIL_STATUSES = ("REJECTED", "WRONG_PAGE", "VALUE_MISSING", "NO_PAGE", "NO_QUOTE", "NO_URL")


# ---------------------------------------------------------------- numbers

NUM_TOKEN = re.compile(r"\d[\d.,]*(?:\s\d{3})*")


def num_tokens(value: str) -> list[str]:
    """Raw numeric tokens in a value field, separators kept.

    '325 and 580 TWh' -> ['325','580']. A range must never collapse into one
    number: 325 and 580 concatenated to 325580 fabricates arithmetic that no
    source performed.
    """
    toks = [m.group(0).strip() for m in NUM_TOKEN.finditer(value)]
    return [t for t in toks if any(ch.isdigit() for ch in t)]


def to_int(s: str) -> int | None:
    s = s.strip().replace("\u00a0", " ")
    s = re.sub(r"[^\d,.\s]", "", s)
    s = re.sub(r"\s+", "", s)
    if not s:
        return None
    if s.count(",") and s.count("."):
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif s.count(","):
        head, _, tail = s.rpartition(",")
        s = s.replace(",", "") if len(tail) == 3 else s.replace(",", ".")
    elif s.count(".") > 1:
        s = s.replace(".", "")
    try:
        return int(round(float(s)))
    except ValueError:
        return None


def to_float(s: str) -> float | None:
    """Parse with thousands/decimal separators distinguished by digit count.

    '73,884' is seventy-three thousand, not 73.884 — a single comma followed by
    exactly three digits is a thousands separator. Getting this wrong invents
    arithmetic that looks plausible inside a verdict.
    """
    t = s.strip().replace("\u00a0", "").replace(" ", "")
    if not t:
        return None
    has_c, has_d = "," in t, "." in t
    if has_c and has_d:
        if t.rfind(",") > t.rfind("."):          # 1.234,5
            t = t.replace(".", "").replace(",", ".")
        else:                                     # 1,234.5
            t = t.replace(",", "")
    elif has_c:
        head, _, tail = t.rpartition(",")
        t = t.replace(",", "") if len(tail) == 3 else t.replace(",", ".")
    elif has_d and t.count(".") > 1:
        t = t.replace(".", "")
    try:
        return float(t)
    except ValueError:
        n = to_int(s)
        return float(n) if n is not None else None


def variants(tok: str) -> list[str]:
    """Every plausible written form of one numeric token."""
    out = {tok, tok.replace(",", ""), tok.replace(" ", "")}
    n = to_int(tok)
    if n is not None:
        out.add(f"{n:,}")
        grp = f"{n:,}"
        # Space-, nbsp- and dot-grouped forms: '69 310 000' is the same figure as 69,310,000.
        out |= {grp.replace(",", " "), grp.replace(",", "\u00a0"), grp.replace(",", ".")}
        if n >= 1_000_000:
            m = n / 1_000_000
            out |= {f"{m:g} million", f"{m:g}m", f"{m:.1f} million", f"{m:.2f} million", f"{m:g} M"}
    return sorted(x for x in out if len(x) > 0)


# ---------------------------------------------------------------- pages

def page_path(url: str, pages_dir: str) -> str:
    """Saved pages live at sha256(url)[:12].txt, so a child's URL pins the page."""
    return os.path.join(pages_dir, hashlib.sha256(url.strip().encode()).hexdigest()[:12] + ".txt")


def add_page(url: str, src: str, pages_dir: str) -> str:
    """Copy the fetched text of one URL into the pages directory under its hashed name."""
    os.makedirs(pages_dir, exist_ok=True)
    dest = page_path(url, pages_dir)
    shutil.copyfile(src, dest)
    return dest


def page_variants(url: str, pages_dir: str) -> list[str]:
    """The url as fetched, plus trailing-slash and case variants — never a different path."""
    u = url.strip()
    cands = [u, u.rstrip("/"), u.rstrip("/") + "/"]
    low = u.lower()
    if low != u:
        cands += [low, low.rstrip("/")]
    seen, paths = set(), []
    for c in cands:
        p = page_path(c, pages_dir)
        if p not in seen:
            seen.add(p)
            paths.append(p)
    return paths


def load_pages(pages_dir: str) -> dict[str, str]:
    out = {}
    for f in glob.glob(os.path.join(pages_dir, "*.txt")):
        try:
            out[os.path.basename(f)] = open(f, encoding="utf-8", errors="ignore").read()
        except OSError:
            pass
    return out


def normalise(text: str) -> str:
    """Collapse whitespace only — quotes must still match word for word."""
    return re.sub(r"\s+", " ", text)


# ---------------------------------------------------------------- rows

def logical_records(path: str) -> list[tuple[int, str]]:
    """Group physical lines into records: a line with no field separator continues
    the previous record's last field. Quotes copied from pages wrap; splitting on
    newlines turns one claim into two broken ones and one of them looks fabricated.
    """
    recs: list[tuple[int, str]] = []
    for i, line in enumerate(open(path, encoding="utf-8"), 1):
        line = line.rstrip("\n")
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if "||" in line or "\t" in line:
            recs.append((i, line))
        elif recs:
            recs[-1] = (recs[-1][0], recs[-1][1] + " " + line.strip())
        else:
            print(f"line {i}: no '||' or tab separator, skipped", file=sys.stderr)
    return recs


def parse_rows(path: str) -> list[dict]:
    rows = []
    for i, rec in logical_records(path):
        parts = [p.strip() for p in (rec.split("||") if "||" in rec else rec.split("\t"))]
        parts += [""] * (4 - len(parts))
        rows.append({"line": i, "claim": parts[0], "value": parts[1],
                     "url": parts[2], "quote": " ".join(parts[3:]).strip()})
    return rows


def derived_by(value: str, rows: list[dict]) -> str:
    """Name the arithmetic producing this figure from other single-figure rows.

    Only rows whose value is exactly one numeric token are eligible as operands.
    Ranges and multi-figure fields are excluded: concatenating them invents
    arithmetic nobody performed.
    """
    toks = num_tokens(value)
    if len(toks) != 1:
        return ""
    target = to_float(toks[0])
    if target is None or target == 0:
        return ""
    vals = []
    for r in rows:
        t = num_tokens(r["value"])
        if len(t) == 1:
            f = to_float(t[0])
            if f is not None and f != 0:
                vals.append((r["claim"], f))
    tol = max(1.0, abs(target) * 0.0005)
    for name_a, a in vals:
        for name_b, b in vals:
            if name_a == name_b:
                continue
            if abs((a - b) - target) <= tol:
                return f"{name_a} - {name_b}"
            if abs((a + b) - target) <= tol:
                return f"{name_a} + {name_b}"
    ptol = max(0.005, abs(target) * 0.01)
    for name_a, a in vals:
        for name_b, b in vals:
            if name_a == name_b or not b:
                continue
            if abs(a / b * 100 - target) <= ptol:
                return f"{name_a} / {name_b} x 100"
    return ""


def check(rows: list[dict], pages_dir: str) -> list[dict]:
    pages = load_pages(pages_dir)
    norm = {n: normalise(t) for n, t in pages.items()}
    out = []
    for r in rows:
        v = {"claim": r["claim"], "value": r["value"], "url": r["url"], "status": "", "detail": "", "line": r["line"]}
        quote = r["quote"].strip()
        if not r["url"].startswith("http"):
            v.update(status="NO_URL", detail="row carries no http(s) url")
            out.append(v); continue
        candidates = page_variants(r["url"], pages_dir)
        found = [p for p in candidates if os.path.exists(p)]
        if not found:
            v.update(status="NO_PAGE",
                     detail=f"no saved page for url (expected {os.path.basename(candidates[0])}); "
                            "save it with `claims.py add-page <url> <file>`")
            out.append(v); continue
        name = os.path.basename(found[0])
        text = norm[name]
        if not quote or quote.upper().startswith("NO QUOTE"):
            v.update(status="NO_QUOTE", detail="page present but child pasted no quote")
            out.append(v); continue
        q = normalise(quote)
        if q not in text:
            elsewhere = [n for n, t in norm.items() if n != name and q in t]
            if elsewhere:
                v.update(status="WRONG_PAGE", detail="quote is verbatim in " + elsewhere[0] + " — fix the url")
            else:
                v.update(status="REJECTED", detail="quote not verbatim in any fetched page")
            out.append(v); continue

        toks = num_tokens(r["value"])
        if not toks:
            v.update(status="OK", detail="")
            out.append(v); continue
        in_text = [any(x in text for x in variants(t)) for t in toks]
        in_quote = [any(x in q for x in variants(t)) for t in toks]
        if all(in_text):
            if all(in_quote):
                v.update(status="OK", detail="")
            else:
                v.update(status="AMBIGUOUS", detail="figure is on the page but not inside the quoted sentence")
        elif not any(in_text):
            d = derived_by(r["value"], rows)
            if d:
                v.update(status="DERIVED", detail=f"figure absent as written; equals {d}")
            else:
                v.update(status="VALUE_MISSING", detail="quote verified but the figure itself is not on the page")
        else:
            missing = [t for t, hit in zip(toks, in_text) if not hit]
            v.update(status="VALUE_MISSING", detail=f"some figures absent from the page: {', '.join(missing)}")
        out.append(v)
    return out


# ---------------------------------------------------------------- verdicts

def verify_verdicts(path: str, pages_dir: str) -> list[dict]:
    """An auditor's verdict is only usable if its quoted line exists verbatim."""
    pages = load_pages(pages_dir)
    norm = {n: normalise(t) for n, t in pages.items()}
    rows = []
    for i, rec in logical_records(path):
        parts = [p.strip() for p in (rec.split("||") if "||" in rec else rec.split("\t"))]
        parts += [""] * (3 - len(parts))
        claim, verdict, relied = parts[0], parts[1].lower(), " ".join(parts[2:]).strip()
        ok = [n for n, t in norm.items() if normalise(relied) and normalise(relied) in t]
        rows.append({"line": i, "claim": claim, "verdict": verdict, "relied": relied,
                     "status": "VERIFIED" if ok else "UNVERIFIABLE", "page": ok[0] if ok else ""})
    return rows


# ---------------------------------------------------------------- cli

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["check", "verify-verdicts", "add-page"])
    ap.add_argument("file", help="rows/verdicts file, or the URL for add-page")
    ap.add_argument("source", nargs="?", help="add-page only: the saved page text file")
    ap.add_argument("--pages", default=DEFAULT_PAGES)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--quiet", action="store_true", help="print nothing on full success")
    a = ap.parse_args()

    if a.command == "add-page":
        if not a.source:
            print("usage: claims.py add-page <url> <saved-text-file> [--pages DIR]", file=sys.stderr)
            return 2
        try:
            dest = add_page(a.file, a.source, a.pages)
        except OSError as e:
            print(f"add-page failed: {e}", file=sys.stderr)
            return 2
        print(dest)
        return 0

    if a.command == "check":
        rows = parse_rows(a.file)
        if not rows:
            print("no rows parsed", file=sys.stderr)
            return 2
        res = check(rows, a.pages)
        tally: dict[str, int] = {}
        for r in res:
            tally[r["status"]] = tally.get(r["status"], 0) + 1
        if a.json:
            print(json.dumps({"summary": tally, "rows": res}, indent=1))
        else:
            fails = [r for r in res if r["status"] not in ("OK", "DERIVED", "AMBIGUOUS")]
            good = len(res) - len(fails)
            if not a.quiet or fails:
                print(f"claims {len(res)} | verified {good} | exceptions {len(fails)} | "
                      + " ".join(f"{k}={v}" for k, v in sorted(tally.items())))
            for r in res:
                if r["status"] == "OK":
                    continue
                print(f"  {r['status']:<14} {r['claim'][:44]:<44} {r['detail']}")
        return 0 if not [r for r in res if r["status"] in FAIL_STATUSES] else 1

    res = verify_verdicts(a.file, a.pages)
    bad = [r for r in res if r["status"] != "VERIFIED"]
    print(f"verdicts {len(res)} | verified {len(res) - len(bad)} | unverifiable {len(bad)}")
    for r in bad:
        print(f"  UNVERIFIABLE   {r['claim'][:44]:<44} auditor's line not found in any fetched page")
    for r in res:
        if r["verdict"] in ("contradicts", "insufficient"):
            print(f"  {r['verdict'].upper():<14} {r['claim'][:44]:<44} {r['page']}")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
