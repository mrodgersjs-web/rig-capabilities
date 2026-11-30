#!/usr/bin/env python3
"""JakeBrain NotebookLM Connector & Source-Pack Engine (stdlib only).

Inward-only / Gate-D safe: registry, pack compilation and export ingest are local.
Any write to notebooklm.google.com is returned as a staged `browser_handoff_plan`
for Aside's logged-in browser; this module never makes network calls.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

DEFAULT_REGISTRY = Path("/Users/rig128gb/.aside/u/0/data/jakebrain/notebooklm_registry.json")
DEFAULT_PACK_DIR = Path("/Users/rig128gb/.rig/live/notebooklm-pack")
DAILY_PACK_SCRIPT = Path("/Users/rig128gb/.rig/bin/notebooklm-daily-pack")
DEFAULT_NOTEBOOK_ID = "6584b266"
NOTEBOOK_BASE = "https://notebooklm.google.com/notebook/"
SOURCE_CHAR_LIMIT = 180000  # matches notebooklm-daily-pack truncation
SECRET_RE = re.compile(
    r"(?i)(api[_-]?key|token|secret|password|cookie|authorization|bearer)(\s*[:=]\s*|\s+)([^\s\"']{6,})"
)
DEFAULT_NOTEBOOK = {
    "notebook_id": DEFAULT_NOTEBOOK_ID,
    "title": "RIG Daily Intel",
    "url": NOTEBOOK_BASE + DEFAULT_NOTEBOOK_ID,
    "topic": "Daily capability-queue + rig36gb intel ingest pack (uid 0, mrodgersjs)",
    "tags": ["daily", "intel", "default"],
    "source": str(DAILY_PACK_SCRIPT),
    "default": True,
}


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def redact(text: str) -> str:
    """Mask credential-looking values so packs never carry secrets."""
    return SECRET_RE.sub(lambda m: f"{m.group(1)}{m.group(2)}[REDACTED]", text or "")


def _slug(text: str) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "-", text or "").strip("-").lower()
    return (s or "pack")[:60]


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


class NotebookLMConnector:
    def __init__(self, registry_path: str | Path | None = None, pack_dir: str | Path | None = None):
        self.registry_path = Path(registry_path).expanduser() if registry_path else DEFAULT_REGISTRY
        self.pack_dir = Path(pack_dir).expanduser() if pack_dir else DEFAULT_PACK_DIR

    # ---------------- registry ----------------
    def _load(self) -> Dict[str, Any]:
        if self.registry_path.exists():
            try:
                data = json.loads(self.registry_path.read_text(encoding="utf-8"))
                if isinstance(data, dict) and isinstance(data.get("notebooks"), dict):
                    return data
            except Exception:
                pass
        return {"version": 1, "notebooks": {}, "updated_at": None}

    def _save(self, reg: Dict[str, Any]) -> None:
        reg["updated_at"] = _now()
        _atomic_write(self.registry_path, json.dumps(reg, indent=2, sort_keys=True) + "\n")

    def _notebooks(self) -> Dict[str, Dict[str, Any]]:
        nbs = {DEFAULT_NOTEBOOK_ID: dict(DEFAULT_NOTEBOOK)}
        for nid, nb in self._load()["notebooks"].items():
            nbs[nid] = {**nbs.get(nid, {}), **nb}
        return nbs

    def notebook_url(self, notebook_id: str) -> str:
        nb = self._notebooks().get(notebook_id)
        return (nb or {}).get("url") or NOTEBOOK_BASE + notebook_id

    def health(self) -> dict:
        reg_exists = self.registry_path.exists()
        reg_ok = True
        if reg_exists:
            try:
                json.loads(self.registry_path.read_text(encoding="utf-8"))
            except Exception:
                reg_ok = False
        packs = sorted(self.pack_dir.glob("*.md")) if self.pack_dir.is_dir() else []
        nbs = self._notebooks()
        return {
            "ok": reg_ok,
            "registry_path": str(self.registry_path),
            "registry_exists": reg_exists,
            "registry_valid": reg_ok,
            "daily_pack_script": str(DAILY_PACK_SCRIPT),
            "daily_pack_script_exists": DAILY_PACK_SCRIPT.exists(),
            "daily_pack_script_executable": os.access(DAILY_PACK_SCRIPT, os.X_OK),
            "pack_dir": str(self.pack_dir),
            "pack_dir_exists": self.pack_dir.is_dir(),
            "pack_count": len(packs),
            "latest_pack": str(packs[-1]) if packs else None,
            "notebook_count": len(nbs),
            "default_notebook_id": DEFAULT_NOTEBOOK_ID,
            "remote_mode": "staged_browser_handoff_only",
        }

    def list_notebooks(self) -> dict:
        nbs = sorted(self._notebooks().values(), key=lambda n: (not n.get("default"), n["notebook_id"]))
        return {"ok": True, "count": len(nbs), "notebooks": nbs}

    def register_notebook(self, notebook_id: str, title: str, url: str = "", topic: str = "",
                          tags: list[str] | None = None) -> dict:
        nid = (notebook_id or "").strip()
        if not re.fullmatch(r"[A-Za-z0-9_-]{4,80}", nid):
            return {"ok": False, "error": "invalid notebook_id"}
        if url and not url.startswith("https://notebooklm.google.com/"):
            return {"ok": False, "error": "url must be on https://notebooklm.google.com/"}
        reg = self._load()
        prev = reg["notebooks"].get(nid)
        now = _now()
        entry = {
            "notebook_id": nid, "title": title or nid, "url": url or NOTEBOOK_BASE + nid,
            "topic": topic, "tags": sorted(set(tags or [])),
            "registered_at": (prev or {}).get("registered_at", now), "updated_at": now,
            "default": nid == DEFAULT_NOTEBOOK_ID,
        }
        reg["notebooks"][nid] = entry
        self._save(reg)
        return {"ok": True, "action": "updated" if prev else "created", "notebook": entry,
                "registry_path": str(self.registry_path)}

    # ---------------- packs ----------------
    @staticmethod
    def _render_source(i: int, src: dict) -> str:
        title = str(src.get("title") or src.get("name") or f"Source {i}")
        content = redact(str(src.get("content") or src.get("text") or "").strip())
        lines = [f"## [S{i}] {title}", ""]
        for key in ("url", "kind", "origin", "date", "author"):
            if src.get(key):
                lines.append(f"- {key}: {redact(str(src[key]))}")
        lines.append(f"- content_sha256: {_sha(content)}")
        lines += ["", content, ""]
        return "\n".join(lines)

    def compile_source_pack(self, title: str, sources: list[dict], notebook_id: str = DEFAULT_NOTEBOOK_ID,
                            max_chars: int = SOURCE_CHAR_LIMIT, out_path: str | Path | None = None) -> dict:
        if not isinstance(sources, list) or not sources:
            return {"ok": False, "error": "sources must be a non-empty list"}
        max_chars = max(2000, min(int(max_chars), SOURCE_CHAR_LIMIT))
        stamp = _now()
        header = (f"# {title}\n\n- notebook_id: {notebook_id}\n- compiled_at: {stamp}\n"
                  f"- source_count: {len(sources)}\n- compiler: jakebrain connector_notebooklm\n\n")
        cites = ["## Citations", ""]
        blocks = []
        for i, src in enumerate(sources, 1):
            src = src if isinstance(src, dict) else {"content": str(src)}
            blocks.append(self._render_source(i, src))
            cites.append(f"- [S{i}] {src.get('title') or f'Source {i}'}"
                         + (f" <{src['url']}>" if src.get("url") else ""))
        footer = "\n".join(cites) + "\n"
        budget = max_chars - len(header) - len(footer) - 200
        # split oversized blocks, then greedily pack into parts
        pieces: List[str] = []
        for b in blocks:
            while len(b) > budget:
                cut = b.rfind("\n", 0, budget)
                cut = cut if cut > budget // 2 else budget
                pieces.append(b[:cut] + "\n\n_(continued in next part)_\n")
                b = b[cut:]
            pieces.append(b)
        parts: List[str] = []
        cur = ""
        for p in pieces:
            if cur and len(cur) + len(p) > budget:
                parts.append(cur)
                cur = ""
            cur += p + "\n"
        if cur:
            parts.append(cur)
        base = Path(out_path).expanduser() if out_path else (
            self.pack_dir / f"{dt.datetime.now().strftime('%Y%m%d-%H%M%S')}-{_slug(title)}.md")
        base.parent.mkdir(parents=True, exist_ok=True)
        files = []
        total = len(parts)
        for n, body in enumerate(parts, 1):
            hdr = header if total == 1 else header.replace(f"# {title}", f"# {title} (part {n}/{total})", 1)
            text = hdr + body + footer
            path = base if total == 1 else base.with_name(f"{base.stem}.part{n:02d}{base.suffix or '.md'}")
            _atomic_write(path, text)
            files.append({"path": str(path), "sha256": _sha(text), "char_count": len(text)})
        url = self.notebook_url(notebook_id)
        manifest = {"title": title, "notebook_id": notebook_id, "compiled_at": stamp, "parts": files,
                    "source_count": len(sources)}
        _atomic_write(base.with_name(base.stem + ".manifest.json"), json.dumps(manifest, indent=2) + "\n")
        plan = {
            "status": "staged", "gate": "Gate-D", "auto_execute": False,
            "action": "add_text_sources", "target": "aside_logged_in_browser",
            "url": url, "notebook_id": notebook_id,
            "pack_path": files[0]["path"], "char_count": files[0]["char_count"], "sha256": files[0]["sha256"],
            "parts": files,
            "steps": [f"Open {url} in Aside (logged in as notebook owner)",
                      "Add source -> Copied text; paste each part's contents in order",
                      "Verify the new source title appears; record read-back"],
            "requires": "explicit command to execute; never auto-posted",
        }
        return {"ok": True, "pack_path": files[0]["path"], "sha256": files[0]["sha256"],
                "char_count": files[0]["char_count"], "total_char_count": sum(f["char_count"] for f in files),
                "part_count": total, "parts": files, "source_count": len(sources),
                "notebook_url": url, "browser_handoff_plan": plan}

    def build_from_jakebrain(self, state: Any, query: str, notebook_id: str = DEFAULT_NOTEBOOK_ID,
                             limit: int = 20) -> dict:
        sources: List[dict] = []
        counts = {"semantic": 0, "episodic": 0, "graveyard": 0}
        for e in state.search_semantic(query, active_only=True, limit=limit):
            counts["semantic"] += 1
            sources.append({"title": f"Fact: {e['entity_type']}/{e['name']}", "kind": "semantic",
                            "origin": e.get("source"), "date": e.get("valid_from"),
                            "content": json.dumps(e.get("attributes", {}), indent=2, ensure_ascii=False)
                            + f"\n\nconfidence: {e.get('confidence')}"})
        for ep in state.search_episodes(query, limit=limit):
            counts["episodic"] += 1
            sources.append({"title": f"Episode #{ep['id']}: {ep['summary'][:80]}", "kind": "episodic",
                            "origin": ep.get("actor"), "date": ep.get("ts"),
                            "content": f"{ep['summary']}\n\ncategory: {ep['category']}\ntags: {ep.get('tags')}\n"
                            + json.dumps(ep.get("payload", {}), ensure_ascii=False)})
        for g in state.search_graveyard(query, limit=limit):
            counts["graveyard"] += 1
            sources.append({"title": f"Graveyard {g['fingerprint']}: {g['approach'][:80]}", "kind": "graveyard",
                            "date": g.get("last_seen"),
                            "content": f"approach: {g['approach']}\nfailure: {g['failure_reason']}\n"
                            f"root cause: {g['root_cause']}\nnever repeat: {g['never_repeat_rule']}\nhits: {g['hits']}"})
        if not sources:
            return {"ok": False, "error": "no JakeBrain items matched query", "query": query, "counts": counts}
        res = self.compile_source_pack(f"JakeBrain pack: {query}", sources, notebook_id=notebook_id)
        res.update({"query": query, "counts": counts})
        return res

    def list_packs(self, limit: int = 20) -> dict:
        if not self.pack_dir.is_dir():
            return {"ok": True, "count": 0, "packs": [], "pack_dir": str(self.pack_dir)}
        files = sorted(self.pack_dir.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True)
        packs = [{"path": str(p), "name": p.name, "bytes": p.stat().st_size,
                  "modified": dt.datetime.fromtimestamp(p.stat().st_mtime, dt.timezone.utc)
                  .replace(microsecond=0).isoformat()} for p in files[: max(0, int(limit))]]
        return {"ok": True, "count": len(files), "returned": len(packs), "packs": packs,
                "pack_dir": str(self.pack_dir)}

    # ---------------- ingest ----------------
    @staticmethod
    def _sections(text: str) -> List[Dict[str, Any]]:
        secs: List[Dict[str, Any]] = []
        cur = {"heading": "Overview", "lines": []}
        for line in text.splitlines():
            m = re.match(r"^\s{0,3}#{1,4}\s+(.+?)\s*#*\s*$", line)
            if m:
                if any(l.strip() for l in cur["lines"]):
                    secs.append(cur)
                cur = {"heading": m.group(1).strip(), "lines": []}
            else:
                cur["lines"].append(line)
        if any(l.strip() for l in cur["lines"]):
            secs.append(cur)
        return secs

    def ingest_export(self, text_or_path: str, notebook_id: str, state: Any,
                      export_kind: str = "briefing_doc") -> dict:
        src_path = None
        text = text_or_path or ""
        if len(text) < 4096 and "\n" not in text:
            p = Path(text).expanduser()
            if p.is_file():
                src_path, text = str(p), p.read_text(encoding="utf-8", errors="replace")
        text = redact(text).strip()
        if not text:
            return {"ok": False, "error": "empty export"}
        digest = _sha(text)
        provenance = {"notebook_id": notebook_id, "notebook_url": self.notebook_url(notebook_id),
                      "export_kind": export_kind, "source_path": src_path, "export_sha256": digest,
                      "ingested_at": _now()}
        source_tag = f"notebooklm:{notebook_id}:{export_kind}:{digest[:12]}"
        doc = state.upsert_entity("notebooklm_export", f"{notebook_id}:{export_kind}:{digest[:12]}",
                                  {**provenance, "char_count": len(text)}, source=source_tag)
        entities, episodes = [], []
        for sec in self._sections(text):
            body = "\n".join(sec["lines"]).strip()
            bullets = [re.sub(r"^\s*([-*+]|\d+[.)])\s+", "", l).strip() for l in sec["lines"]
                       if re.match(r"^\s*([-*+]|\d+[.)])\s+", l)]
            qa = re.findall(r"(?im)^\s*\**Q[:.]\**\s*(.+?)\s*$\s*^\s*\**A[:.]\**\s*(.+?)\s*$", body)
            attrs = {"heading": sec["heading"], "text": body[:4000], "key_points": bullets[:50],
                     "qa": [{"q": q, "a": a} for q, a in qa][:50], **provenance}
            ent = state.upsert_entity("notebooklm_section",
                                      f"{notebook_id}:{digest[:12]}:{_slug(sec['heading'])}",
                                      attrs, source=source_tag, confidence=0.8)
            entities.append(ent["id"])
            try:
                state.add_edge(ent["id"], "part_of", doc["id"], source=source_tag)
            except Exception:
                pass
        ep = state.record_episode("NotebookLM", "notebooklm_ingest",
                                  f"Ingested NotebookLM {export_kind} from notebook {notebook_id} "
                                  f"({len(entities)} sections)",
                                  payload={**provenance, "doc_entity_id": doc["id"], "section_entity_ids": entities},
                                  outcome_score=1.0, tags=["notebooklm", export_kind, notebook_id])
        episodes.append(ep["id"])
        try:
            state.append_event("notebooklm.export.ingested", {**provenance, "sections": len(entities)})
        except Exception:
            pass
        return {"ok": True, "notebook_id": notebook_id, "export_kind": export_kind, "sha256": digest,
                "doc_entity_id": doc["id"], "section_count": len(entities), "entity_ids": entities,
                "episode_ids": episodes, "provenance": provenance}


if __name__ == "__main__":  # pragma: no cover
    print(json.dumps(NotebookLMConnector().health(), indent=2))
