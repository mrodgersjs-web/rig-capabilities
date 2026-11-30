#!/usr/bin/env python3
"""sm_route.py - deterministic helpers for the /socialmedia router skill.

Stdlib only. No model calls. Three verbs:

  doctor                 exit 0 when the pinned mirror is present, at the pinned
                         commit, holds 106 skills, and lane dirs exist.
  route "<ask>" --json   keyword match against ROUTES (ordered, first hit wins
                         per rule); prints the ordered specialist chain.
  foundation --lane L    reports which of brand-profile.md / voice.md /
                         audience.md exist for a lane.

Exit codes: 0 ok, 1 failed check / no route, 2 usage.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

MIRROR = Path.home() / ".rig" / "social-media-skills"
PIN = "f28cef2b7067ec64e79c9d85421c022c06659e03"
EXPECTED_SKILLS = 106
LANES_ROOT = Path.home() / ".rig" / "socialmedia" / "lanes"
LANES = {
    "li-personal": "LinkedIn personal, pop-culture only",
    "li-rig": "LinkedIn RIG page (Lane B)",
    "ig-rodgemd1": "Instagram @rodgemd1",
    "ig-rig": "Instagram rodgersintelligencegroup (brand)",
    "threads-rig": "Threads rodgersintelligencegroup",
    "tiktok-rig": "TikTok rodgersintelligencegroup",
    "youtube-birch": "YouTube @AskBirch",
}
FOUNDATION_FILES = ("brand-profile.md", "voice.md", "audience.md")

# (regex over the lower-cased ask, [skills in load order], note)
# Order matters: first matching rule wins. X is checked first on purpose.
ROUTES: list[tuple[str, list[str], str]] = [
    (r"\b(x|twitter|tweet)\b", [], "X @RodgersRIG is RETIRED (2026-11-11). No X work. Use Threads or LinkedIn."),
    (r"woopsocial|schedule|queue this|post this|publish", ["platform-specs-and-validation", "scheduling-and-queue"],
     "OVERRIDE: scheduling-and-queue is WoopSocial upstream; here it means packet + /eden-mcp DRAFT only."),
    (r"who (am i|is this) (making|for)|audience|persona", ["brand-profile", "audience-research", "competitor-analysis"], ""),
    (r"strategy|which channels|what should i post|sort out my social|social plan", ["brand-profile", "social-strategy", "goals-and-kpis", "content-pillars"], ""),
    (r"calendar|posting plan|batch|plan the (week|month)|content plan", ["brand-profile", "batch-content-plan", "content-calendar", "seasonal-and-moment-marketing"], "Cadence is Mike's decision."),
    (r"(plan|run|orchestrat|strateg).*(launch|campaign)|(launch|campaign).*(plan|run|orchestrat|strateg|weeks?)", ["brand-profile", "campaign-and-launch-planning", "batch-content-plan"], ""),
    (r"(grow|growth|followers|more reach).*(linkedin|li\b)|(linkedin|li\b).*(grow|growth|followers)",
     ["brand-profile", "linkedin-growth", "engagement-routine", "content-audit"], "Personal lane pop-culture only; company page uses linkedin-company-pages. Profile edits are Mike's."),
    (r"(grow|growth|followers|more reach).*(instagram|ig\b)|(instagram|ig\b).*(grow|growth|followers)",
     ["brand-profile", "instagram-growth", "instagram-seo", "engagement-routine", "content-audit"], "Profile edits are Mike's."),
    (r"(grow|growth|followers|more reach).*(threads|tiktok|youtube|pinterest|facebook)|(threads|tiktok|youtube|pinterest|facebook).*(grow|growth|followers)",
     ["brand-profile", "content-audit", "engagement-routine"], "Load the matching *-growth skill for the platform. Profile edits are Mike's."),
    (r"grow|growth|followers|more reach", ["brand-profile", "profile-optimization", "engagement-routine", "content-audit"], "Name the platform first; then load its *-growth skill. Profile edits are Mike's."),
    (r"audit|what'?s working|analytics|report|kpi|measure", ["content-audit", "analytics-and-reporting", "goals-and-kpis"], ""),
    (r"(script|write|draft|ideas? for).*\breels?|\breels? .*(script|write|draft)|instagram.*(video|short)|ig.*(video|short)",
     ["brand-profile", "reels-script", "hook-writer", "scripting-and-storyboarding"], ""),
    (r"tiktok", ["brand-profile", "tiktok-script", "hook-writer", "scripting-and-storyboarding"], ""),
    (r"youtube|shorts|long[- ]form|thumbnail", ["brand-profile", "youtube-long-form", "youtube-shorts", "thumbnail-design", "youtube-publishing-and-metadata"], ""),
    (r"story|stories", ["brand-profile", "story-writer", "hook-writer"], ""),
    (r"carousel|slides|document post", ["brand-profile", "carousel-writer", "design-and-templates", "canva"], ""),
    (r"thread", ["brand-profile", "thread-writer", "hook-writer", "writing-style-and-tone"], "Threads or LinkedIn only; X retired."),
    (r"linkedin", ["brand-profile", "linkedin-post-writer", "hook-writer", "writing-style-and-tone"], "Personal lane: post.eden AND post.viral. RIG page: post.linkedin."),
    (r"comment|repl(y|ies)|dm\b|community", ["brand-profile", "reply-and-comment-writer", "community-management"], "Drafts only. LinkedIn comment: comment.linkedin rubric."),
    (r"hashtag|seo|discover|keyword", ["hashtag-strategy", "social-seo", "instagram-seo"], ""),
    (r"repurpose|recycl|turn this into|one piece|multiple posts|cross[- ]post", ["brand-profile", "cross-platform-repurposing", "content-recycling"], ""),
    (r"hook|opening line|first line", ["brand-profile", "hook-writer"], ""),
    (r"trend|meme|viral", ["trend-jacking", "meme-and-culture", "viral-reverse-engineering"], ""),
    (r"image|graphic|quote card|infographic|thumbnail|design", ["image-prompt", "design-and-templates", "quote-cards-and-text-graphics", "canva"], "Owned assets and estate generators; quote cost before paid frames."),
    (r"video|script", ["brand-profile", "short-form-video-script", "hook-writer", "scripting-and-storyboarding"], ""),
    (r"caption|write (a|the) (post|copy)|post about", ["brand-profile", "caption-writer", "hook-writer", "writing-style-and-tone", "hashtag-strategy"], ""),
    (r"idea|ideat|what (to|should) (i )?post|brainstorm", ["brand-profile", "idea-generation-and-ideation", "content-research-and-sourcing", "content-pillars"], ""),
]


def _git_head(repo: Path) -> str | None:
    try:
        return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                              capture_output=True, text=True, timeout=10).stdout.strip() or None
    except Exception:
        return None


def _skill_names(repo: Path) -> set[str]:
    skills = repo / "skills"
    if not skills.is_dir():
        return set()
    return {p.parent.name for p in skills.glob("*/SKILL.md")}


def cmd_doctor(_: argparse.Namespace) -> int:
    checks: dict[str, object] = {}
    ok = True
    checks["mirror_exists"] = MIRROR.is_dir()
    ok &= bool(checks["mirror_exists"])
    head = _git_head(MIRROR) if checks["mirror_exists"] else None
    checks["head"] = head
    checks["pin_matches"] = head == PIN
    ok &= bool(checks["pin_matches"])
    names = _skill_names(MIRROR) if checks["mirror_exists"] else set()
    checks["skill_count"] = len(names)
    checks["skill_count_ok"] = len(names) == EXPECTED_SKILLS
    ok &= bool(checks["skill_count_ok"])
    # every skill named in ROUTES must exist in the mirror
    referenced = sorted({s for _, chain, _ in ROUTES for s in chain})
    missing = [s for s in referenced if s not in names]
    checks["referenced_skills"] = len(referenced)
    checks["missing_in_mirror"] = missing
    ok &= not missing
    checks["lanes_root_exists"] = LANES_ROOT.is_dir()
    ok &= bool(checks["lanes_root_exists"])
    checks["lanes"] = sorted(p.name for p in LANES_ROOT.iterdir() if p.is_dir()) if LANES_ROOT.is_dir() else []
    checks["ok"] = ok
    print(json.dumps(checks, indent=1))
    return 0 if ok else 1


def cmd_route(ns: argparse.Namespace) -> int:
    q = ns.ask.lower()
    for pattern, chain, note in ROUTES:
        if re.search(pattern, q):
            out = {"ask": ns.ask, "matched": pattern, "chain": chain, "note": note,
                   "skill_root": str(MIRROR / "skills")}
            print(json.dumps(out, indent=1) if ns.json else "\n".join(chain) or note)
            return 0 if chain else 1
    out = {"ask": ns.ask, "matched": None, "chain": ["brand-profile", "social-strategy"],
           "note": "No keyword rule matched; default to foundation + strategy.", "skill_root": str(MIRROR / "skills")}
    print(json.dumps(out, indent=1) if ns.json else "\n".join(out["chain"]))
    return 0


def cmd_foundation(ns: argparse.Namespace) -> int:
    lane = LANES_ROOT / ns.lane
    out = {"lane": ns.lane, "known": ns.lane in LANES, "dir": str(lane),
           "files": {f: (lane / f).is_file() for f in FOUNDATION_FILES}}
    out["complete"] = all(out["files"].values())
    out["next"] = ("load brand-profile.md + voice.md (+ audience.md)" if out["complete"]
                   else "build missing files with brand-profile + voice-builder from Mike's real posts before writing")
    print(json.dumps(out, indent=1))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="sm_route.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor", help="verify mirror, pin, skill count, lanes").set_defaults(fn=cmd_doctor)
    r = sub.add_parser("route", help="route an ask to the ordered specialist chain")
    r.add_argument("ask")
    r.add_argument("--json", action="store_true")
    r.set_defaults(fn=cmd_route)
    f = sub.add_parser("foundation", help="which foundation files exist for a lane")
    f.add_argument("--lane", required=True, choices=sorted(LANES))
    f.set_defaults(fn=cmd_foundation)
    ns = ap.parse_args(argv)
    try:
        return ns.fn(ns)
    except KeyError:
        return 2


if __name__ == "__main__":
    sys.exit(main())
