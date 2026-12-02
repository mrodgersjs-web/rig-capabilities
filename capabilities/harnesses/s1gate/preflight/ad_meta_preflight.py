#!/usr/bin/env python3
"""Deterministic length preflight for Meta feed ad copy. Run BEFORE `rig-s1gate check ad.meta.feed`.

Owner: rig-capabilities s1gate owner (ROD-804; drafted by CMO under ROD-583).
Input: an ad file (or '-' for stdin) with lines 'Headline:', 'Primary text:' (may span lines),
'Description:', 'Button:'. A full gate state (LANDING PAGE FACTS block, then an AD block) is accepted:
only the text after the line 'AD' is parsed, so landing-page lines cannot be read as ad fields.

Exit 0 = within hard limits (warnings may be present), 1 = a hard limit failed, 3 = could not parse.
Hard: headline <= 40 chars, description <= 30 chars, primary text <= 125 words (house ceiling).
Warn: primary text > 125 chars (Meta truncates feed primary text before 'See more'); prints the
visible first 125 chars so the writer can check the problem and the free offer sit inside it.
Usage: ad_meta_preflight.py AD_FILE|- [--json]
"""
import json
import re
import sys

HEADLINE_MAX, DESCRIPTION_MAX, PRIMARY_WORDS_MAX, PRIMARY_VISIBLE_CHARS = 40, 30, 125, 125
FIELD_RE = re.compile(r"^\s*(Headline|Primary text|Description|Button)\s*:\s*(.*)$")


def ad_block(text):
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.strip() == "AD":
            return "\n".join(lines[i + 1:])
    return text


def parse(text):
    out, cur = {}, None
    for line in ad_block(text).splitlines():
        m = FIELD_RE.match(line)
        if m:
            cur = m.group(1)
            out[cur] = m.group(2).strip()
        elif cur == "Primary text":
            out[cur] = out[cur] + "\n" + line
    if "Primary text" in out:
        out["Primary text"] = out["Primary text"].strip()
    return out


def check(ad):
    hard, warn = [], []
    h, d, p = ad.get("Headline", ""), ad.get("Description", ""), ad.get("Primary text", "")
    if len(h) > HEADLINE_MAX:
        hard.append("headline %d chars > %d" % (len(h), HEADLINE_MAX))
    if len(d) > DESCRIPTION_MAX:
        hard.append("description %d chars > %d" % (len(d), DESCRIPTION_MAX))
    words = len(p.split())
    if words > PRIMARY_WORDS_MAX:
        hard.append("primary text %d words > %d" % (words, PRIMARY_WORDS_MAX))
    if len(p) > PRIMARY_VISIBLE_CHARS:
        warn.append("primary text %d chars > %d: Meta truncates before 'See more'; visible: %r"
                    % (len(p), PRIMARY_VISIBLE_CHARS, p[:PRIMARY_VISIBLE_CHARS]))
    return hard, warn


def main(argv):
    args = [a for a in argv[1:] if a != "--json"]
    if len(args) != 1:
        print(__doc__.strip().splitlines()[-1], file=sys.stderr)
        return 3
    src = sys.stdin.read() if args[0] == "-" else open(args[0], encoding="utf-8").read()
    ad = parse(src)
    missing = [f for f in ("Headline", "Primary text") if not ad.get(f)]
    if missing:
        print(json.dumps({"verdict": "ERROR", "missing": missing}))
        return 3
    hard, warn = check(ad)
    p = ad.get("Primary text", "")
    res = {"verdict": "FAIL" if hard else "PASS", "hard": hard, "warn": warn,
           "lengths": {"headline": len(ad.get("Headline", "")), "description": len(ad.get("Description", "")),
                       "primary_chars": len(p), "primary_words": len(p.split())}}
    if "--json" in argv:
        print(json.dumps(res))
    else:
        print("\n".join([res["verdict"]] + hard + ["warn: " + w for w in warn]))
    return 1 if hard else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
