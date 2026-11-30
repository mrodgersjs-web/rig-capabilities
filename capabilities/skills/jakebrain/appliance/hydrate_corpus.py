#!/usr/bin/env python3
"""JakeBrain v30 Corpus Batch Hydrator (`appliance/hydrate_corpus.py`).

Reads and normalizes local RIG knowledge sources into Exemplar Cortex items,
redacts secret patterns, and posts batches to the JakeBrain Appliance:
  POST <endpoint>/v1/brain/exemplars/batch
  (automatic fallback to POST <endpoint>/v1/brain/exemplars/add on HTTP 404)

Sources:
  - recall:     ~/.jake/recall/cards/* (json/md/txt cards -> domain "recall_knowledge")
  - heuristics: skills/user/jakebrain/rules/learned-heuristics.json (-> domain "learned_heuristics")
  - substrate:  ~/.jake/{JAKE_PAI_SUBSTRATE,MIKE_MODEL,JAKE_DIRECTION}.md (-> domain "jake_substrate")
  - memory:     ~/.aside/u/0/memory/{people,projects,concepts,agent}/*.md (-> domain "rig_memory")

Python 3.9+ stdlib only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

DEFAULT_ENDPOINT = "http://192.168.68.62:18890"
DEFAULT_SOURCES = ("recall", "heuristics", "substrate", "memory")
MAX_SUMMARY_CHARS = 1500

RECALL_CARDS_DIR = Path("/Users/rig128gb/.jake/recall/cards")
HEURISTICS_PATH = Path("/Users/rig128gb/.aside/u/0/skills/user/jakebrain/rules/learned-heuristics.json")
SUBSTRATE_FILES: Tuple[Path, ...] = (
    Path("/Users/rig128gb/.jake/JAKE_PAI_SUBSTRATE.md"),
    Path("/Users/rig128gb/.jake/MIKE_MODEL.md"),
    Path("/Users/rig128gb/.jake/JAKE_DIRECTION.md"),
)
MEMORY_ROOT = Path("/Users/rig128gb/.aside/u/0/memory")
MEMORY_SUBDIRS: Tuple[str, ...] = ("people", "projects", "concepts", "agent")

# Secret redaction patterns (applied before any text leaves disk)
SECRET_PATTERNS: Tuple[Tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"sk-[A-Za-z0-9_-]{16,}"), "[REDACTED_SK]"),
    (re.compile(r"ghp_[A-Za-z0-9]{20,}"), "[REDACTED_GHP]"),
    (re.compile(r"xoxb-[A-Za-z0-9-]+"), "[REDACTED_XOXB]"),
    (re.compile(r"wfx_[A-Za-z0-9_-]+"), "[REDACTED_WFX]"),
    (re.compile(r"Bearer [A-Za-z0-9._-]{16,}"), "Bearer [REDACTED_TOKEN]"),
)


def redact_secrets(text: str) -> Tuple[str, int]:
    """Redact known secret/token patterns and return (cleaned_text, replacements)."""
    if not text:
        return "", 0
    total = 0
    out = text
    for pattern, repl in SECRET_PATTERNS:
        out, count = pattern.subn(repl, out)
        total += count
    return out, total


def compact_text(text: str, max_chars: int = MAX_SUMMARY_CHARS) -> str:
    """Collapse excessive blank lines/whitespace and trim cleanly to max_chars."""
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n")
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    if len(cleaned) <= max_chars:
        return cleaned
    return cleaned[: max_chars - 3].rstrip() + "..."


def _extract_heading_or_stem(text: str, path: Path) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            heading = stripped.lstrip("#").strip()
            if heading:
                return heading
    return path.stem


def _redact_item(item: Dict[str, Any]) -> Tuple[Dict[str, Any], int]:
    redactions = 0
    out = dict(item)
    for key in ("situation", "gold_response", "anti_pattern"):
        val = str(out.get(key) or "")
        cleaned, count = redact_secrets(val)
        out[key] = cleaned
        redactions += count
    cits = out.get("citations")
    if isinstance(cits, list):
        new_cits: List[str] = []
        for c in cits:
            cleaned, count = redact_secrets(str(c))
            new_cits.append(cleaned)
            redactions += count
        out["citations"] = new_cits
    return out, redactions


def load_recall_items(cards_dir: Path = RECALL_CARDS_DIR) -> Tuple[List[Dict[str, Any]], int]:
    """Load and normalize Recall cards from cards_dir."""
    items: List[Dict[str, Any]] = []
    redactions = 0
    if not cards_dir.is_dir():
        return items, redactions

    for entry in sorted(cards_dir.iterdir()):
        if not entry.is_file():
            continue
        suffix = entry.suffix.lower()
        if suffix not in (".json", ".md", ".txt"):
            continue
        try:
            raw = entry.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        title = entry.stem
        body = ""
        citations: List[str] = [f"recall:{entry.name}"]
        tag_names: List[str] = []

        if suffix == ".json":
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if not isinstance(data, dict):
                continue
            title = str(data.get("title") or "").strip() or entry.stem
            src_url = str(data.get("source_url") or data.get("url") or "").strip()
            if src_url:
                citations.append(src_url)
            raw_tags = data.get("tags") or []
            if isinstance(raw_tags, list):
                for t in raw_tags:
                    if isinstance(t, dict) and t.get("name"):
                        tag_names.append(str(t["name"]).strip())
                    elif isinstance(t, str) and t.strip():
                        tag_names.append(t.strip())
            chunks = data.get("chunks")
            if isinstance(chunks, list) and chunks:
                parts: List[str] = []
                total_len = 0
                for ch in chunks:
                    if isinstance(ch, dict):
                        txt = str(ch.get("content") or ch.get("text") or "").strip()
                    else:
                        txt = str(ch).strip()
                    if not txt:
                        continue
                    parts.append(txt)
                    total_len += len(txt) + 2
                    if total_len >= MAX_SUMMARY_CHARS + 400:
                        break
                body = "\n\n".join(parts)
            else:
                body = str(data.get("summary") or data.get("content") or data.get("text") or "").strip()
        else:
            title = _extract_heading_or_stem(raw, entry)
            body = raw

        summary = compact_text(body, MAX_SUMMARY_CHARS)
        if not summary:
            continue
        tag_prefix = f" [tags: {', '.join(tag_names[:5])}]" if tag_names else ""
        item = {
            "domain": "recall_knowledge",
            "situation": f"Recall card: {title}{tag_prefix}",
            "reasoning_level": "L1",
            "gold_response": summary,
            "anti_pattern": "",
            "outcome_score": 0.90,
            "citations": citations,
        }
        cleaned_item, r_cnt = _redact_item(item)
        redactions += r_cnt
        items.append(cleaned_item)

    return items, redactions


def load_heuristics_items(path: Path = HEURISTICS_PATH) -> Tuple[List[Dict[str, Any]], int]:
    """Load and normalize learned heuristics JSON."""
    items: List[Dict[str, Any]] = []
    redactions = 0
    if not path.is_file():
        return items, redactions

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return items, redactions

    heuristics = data.get("heuristics") if isinstance(data, dict) else data
    if not isinstance(heuristics, list):
        return items, redactions

    for h in heuristics:
        if not isinstance(h, dict):
            continue
        hid = str(h.get("id") or "heuristic").strip()
        cat = str(h.get("category") or "general").strip()
        trig = str(h.get("trigger_pattern") or "").strip()
        rule = str(h.get("rule_text") or "").strip()
        src = str(h.get("source") or str(path)).strip()
        score = float(h.get("score") if h.get("score") is not None else 0.95)
        if not rule:
            continue

        situation = f"Heuristic [{cat}] {hid}"
        if trig:
            situation += f" (triggers: {trig})"
        item = {
            "domain": "learned_heuristics",
            "situation": compact_text(situation, 400),
            "reasoning_level": "L1",
            "gold_response": compact_text(rule, MAX_SUMMARY_CHARS),
            "anti_pattern": "",
            "outcome_score": max(0.0, min(1.0, score)),
            "citations": [src],
        }
        cleaned_item, r_cnt = _redact_item(item)
        redactions += r_cnt
        items.append(cleaned_item)

    return items, redactions


def load_substrate_items(files: Sequence[Path] = SUBSTRATE_FILES) -> Tuple[List[Dict[str, Any]], int]:
    """Load Jake substrate markdown files, split by '## ' sections."""
    items: List[Dict[str, Any]] = []
    redactions = 0

    for path in files:
        if not path.is_file():
            continue
        try:
            raw = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        doc_name = path.name
        sections = re.split(r"(?m)^##\s+", raw)
        for idx, block in enumerate(sections):
            block_stripped = block.strip()
            if not block_stripped:
                continue
            lines = block_stripped.splitlines()
            if idx == 0:
                sec_title = _extract_heading_or_stem(block_stripped, path)
                sec_body = block_stripped
            else:
                sec_title = lines[0].strip()
                sec_body = "\n".join(lines[1:]).strip() or sec_title
            summary = compact_text(sec_body, MAX_SUMMARY_CHARS)
            if not summary or len(summary) < 12:
                continue

            item = {
                "domain": "jake_substrate",
                "situation": f"{doc_name} :: {sec_title}",
                "reasoning_level": "L2",
                "gold_response": summary,
                "anti_pattern": "",
                "outcome_score": 0.96,
                "citations": [str(path)],
            }
            cleaned_item, r_cnt = _redact_item(item)
            redactions += r_cnt
            items.append(cleaned_item)

    return items, redactions


def load_memory_items(
    memory_root: Path = MEMORY_ROOT,
    subdirs: Sequence[str] = MEMORY_SUBDIRS,
) -> Tuple[List[Dict[str, Any]], int]:
    """Load markdown memory pages from people, projects, concepts, agent (excluding _l1-archive)."""
    items: List[Dict[str, Any]] = []
    redactions = 0

    for sub in subdirs:
        sub_path = memory_root / sub
        if not sub_path.is_dir():
            continue
        for md_file in sorted(sub_path.glob("*.md")):
            if not md_file.is_file():
                continue
            if "_l1-archive" in md_file.parts:
                continue
            try:
                raw = md_file.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            title = _extract_heading_or_stem(raw, md_file)
            summary = compact_text(raw, MAX_SUMMARY_CHARS)
            if not summary:
                continue

            item = {
                "domain": "rig_memory",
                "situation": f"RIG memory [{sub}/{md_file.name}]: {title}",
                "reasoning_level": "L2",
                "gold_response": summary,
                "anti_pattern": "",
                "outcome_score": 0.93,
                "citations": [f"memory/{sub}/{md_file.name}"],
            }
            cleaned_item, r_cnt = _redact_item(item)
            redactions += r_cnt
            items.append(cleaned_item)

    return items, redactions


def collect_corpus(
    sources: Sequence[str],
    limit: int = 0,
) -> Tuple[List[Dict[str, Any]], Dict[str, int], int]:
    """Collect normalized exemplar items across requested sources."""
    all_items: List[Dict[str, Any]] = []
    by_source: Dict[str, int] = {}
    total_redactions = 0

    loaders = {
        "recall": load_recall_items,
        "heuristics": load_heuristics_items,
        "substrate": load_substrate_items,
        "memory": load_memory_items,
    }

    for src in sources:
        loader = loaders.get(src)
        if loader is None:
            raise ValueError(f"Unknown source {src!r}; valid sources: {', '.join(DEFAULT_SOURCES)}")
        src_items, r_cnt = loader()
        by_source[src] = len(src_items)
        total_redactions += r_cnt
        all_items.extend(src_items)

    if limit > 0:
        all_items = all_items[:limit]

    return all_items, by_source, total_redactions


def _http_post_json(
    url: str,
    payload: Dict[str, Any],
    api_key: str = "",
    timeout: float = 60.0,
) -> Tuple[int, Dict[str, Any]]:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "jakebrain-hydrate-corpus/30.1.0",
    }
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = int(resp.status)
            raw = resp.read().decode("utf-8", errors="replace")
            parsed = json.loads(raw) if raw.strip() else {}
            if not isinstance(parsed, dict):
                parsed = {"result": parsed}
            return status, parsed
    except urllib.error.HTTPError as exc:
        body = ""
        try:
            body = exc.read().decode("utf-8", errors="replace")
        except Exception:
            pass
        try:
            parsed = json.loads(body) if body.strip() else {"error": body}
        except json.JSONDecodeError:
            parsed = {"error": body[:300]}
        return int(exc.code), parsed


def send_batches(
    endpoint: str,
    items: Sequence[Dict[str, Any]],
    batch_size: int = 25,
    timeout: float = 60.0,
    embed: bool = True,
) -> Dict[str, Any]:
    """Post items in batches to /v1/brain/exemplars/batch, falling back to /add on 404."""
    base = endpoint.rstrip("/")
    batch_url = f"{base}/v1/brain/exemplars/batch"
    add_url = f"{base}/v1/brain/exemplars/add"
    api_key = os.environ.get("JAKEBRAIN_API_KEY", "").strip()

    batches_sent = 0
    inserted = 0
    skipped_duplicates = 0
    errors = 0
    fallback_to_single = False
    error_samples: List[str] = []

    for start in range(0, len(items), max(1, batch_size)):
        chunk = list(items[start : start + max(1, batch_size)])
        if not fallback_to_single:
            try:
                status, res = _http_post_json(
                    batch_url,
                    {"items": chunk, "embed": bool(embed)},
                    api_key=api_key,
                    timeout=timeout,
                )
            except Exception as exc:
                errors += len(chunk)
                if len(error_samples) < 5:
                    error_samples.append(f"batch@{start}: {exc}")
                continue

            if status == 404:
                fallback_to_single = True
            elif 200 <= status < 300:
                batches_sent += 1
                ins = int(res.get("inserted", res.get("created", 0)) or 0)
                dup = int(
                    res.get(
                        "skipped_duplicates",
                        res.get("duplicates", res.get("skipped", 0)),
                    )
                    or 0
                )
                err_cnt = int(res.get("errors", 0) or 0)
                if ins == 0 and dup == 0 and err_cnt == 0 and res.get("ok"):
                    ins = len(chunk)
                inserted += ins
                skipped_duplicates += dup
                errors += err_cnt
                continue
            else:
                errors += len(chunk)
                if len(error_samples) < 5:
                    error_samples.append(f"batch@{start} HTTP {status}: {str(res.get('error', res))[:160]}")
                continue

        # Single-item fallback via /v1/brain/exemplars/add
        batches_sent += 1
        for idx, item in enumerate(chunk):
            try:
                status, res = _http_post_json(add_url, item, api_key=api_key, timeout=timeout)
            except Exception as exc:
                errors += 1
                if len(error_samples) < 5:
                    error_samples.append(f"add@{start + idx}: {exc}")
                continue

            if 200 <= status < 300:
                if res.get("duplicate") or res.get("skipped"):
                    skipped_duplicates += 1
                else:
                    inserted += 1
            elif status == 409:
                skipped_duplicates += 1
            else:
                errors += 1
                if len(error_samples) < 5:
                    error_samples.append(f"add@{start + idx} HTTP {status}: {str(res.get('error', res))[:160]}")

    return {
        "batches_sent": batches_sent,
        "inserted": inserted,
        "skipped_duplicates": skipped_duplicates,
        "errors": errors,
        "fallback_to_single": fallback_to_single,
        "error_samples": error_samples,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hydrate_corpus.py",
        description="Batch-hydrate RIG Recall, Heuristics, Substrate, and Memory into JakeBrain Exemplar Cortex.",
    )
    parser.add_argument(
        "--endpoint",
        default=DEFAULT_ENDPOINT,
        help=f"JakeBrain Appliance base URL (default: {DEFAULT_ENDPOINT})",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=25,
        help="Items per batch request (default: 25)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Maximum total items to process (default: 0 = all)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Scan, normalize, and redact locally without sending HTTP requests",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emit machine-readable JSON summary",
    )
    parser.add_argument(
        "--sources",
        default=",".join(DEFAULT_SOURCES),
        help="Comma-separated sources to include (default: recall,heuristics,substrate,memory)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=60.0,
        help="HTTP timeout per request in seconds (default: 60.0)",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.batch_size < 1:
        print(json.dumps({"ok": False, "error": "--batch-size must be >= 1"}), file=sys.stderr)
        return 1
    if args.limit < 0:
        print(json.dumps({"ok": False, "error": "--limit must be >= 0"}), file=sys.stderr)
        return 1

    sources = [s.strip().lower() for s in str(args.sources).split(",") if s.strip()]
    if not sources:
        print(json.dumps({"ok": False, "error": "--sources must specify at least one source"}), file=sys.stderr)
        return 1

    t0 = time.monotonic()
    try:
        items, by_source, redactions = collect_corpus(sources=sources, limit=args.limit)
    except ValueError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        return 1

    if args.dry_run:
        batches_planned = (len(items) + args.batch_size - 1) // args.batch_size if items else 0
        summary: Dict[str, Any] = {
            "ok": True,
            "dry_run": True,
            "endpoint": args.endpoint.rstrip("/"),
            "sources": sources,
            "batch_size": args.batch_size,
            "limit": args.limit,
            "total_scanned": len(items),
            "by_source": by_source,
            "batches_planned": batches_planned,
            "batches_sent": 0,
            "inserted": 0,
            "skipped_duplicates": 0,
            "errors": 0,
            "redactions_applied": redactions,
            "elapsed_sec": round(time.monotonic() - t0, 3),
        }
    else:
        res = send_batches(
            endpoint=args.endpoint,
            items=items,
            batch_size=args.batch_size,
            timeout=args.timeout,
            embed=True,
        )
        summary = {
            "ok": res["errors"] == 0,
            "dry_run": False,
            "endpoint": args.endpoint.rstrip("/"),
            "sources": sources,
            "batch_size": args.batch_size,
            "limit": args.limit,
            "total_scanned": len(items),
            "by_source": by_source,
            "batches_sent": res["batches_sent"],
            "inserted": res["inserted"],
            "skipped_duplicates": res["skipped_duplicates"],
            "errors": res["errors"],
            "fallback_to_single": res["fallback_to_single"],
            "error_samples": res["error_samples"],
            "redactions_applied": redactions,
            "elapsed_sec": round(time.monotonic() - t0, 3),
        }

    if args.as_json:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        mode = "DRY-RUN" if summary["dry_run"] else "LIVE"
        print(
            f"HYDRATE CORPUS [{mode}] scanned={summary['total_scanned']} "
            f"batches_sent={summary['batches_sent']} inserted={summary['inserted']} "
            f"skipped_duplicates={summary['skipped_duplicates']} errors={summary['errors']} "
            f"redactions={summary['redactions_applied']} elapsed={summary['elapsed_sec']}s"
        )
    return 0 if summary["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
