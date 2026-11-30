#!/usr/bin/env python3
"""Direct Production Connectors for app.recall.it & consensus.app in JakeBrain.

Provides read-only, secret-hygienic connectors with unified normalized outputs
and direct ingestion into ``JakeBrainState`` (Tier 3 Semantic + Tier 2 Episodic):

- ``RecallConnector``:
  - Offline-first card listing & local card hydration from ``~/.jake/recall/``
    (``index.json`` + ``cards/*.json``).
  - Live semantic search and missing/focused card retrieval via
    ``https://backend.getrecall.ai/api/v1`` with automatic offline mirror fallback.
  - Key loaded by reference from ``~/.hermes/.env`` (``RECALL_API_KEY``), never printed
    or returned in any payload or error string.

- ``ConsensusConnector``:
  - Direct JSON-RPC 2.0 over Streamable-HTTP to ``https://mcp.consensus.app/mcp``
    with automatic stdio JSON-RPC fallback to ``~/.rig/bin/consensus-mcp``.
  - Token loaded strictly in doctrine order: ``$CONSENSUS_API_KEY``, mode-0600
    ``~/.rig/secrets/consensus-mcp.token``, or macOS Keychain
    ``com.rig.env.CONSENSUS_API_KEY`` — never printed or returned.
  - Exposes read-only ``search``, ``get_full_text``, ``find_threads``, ``get_thread``,
    and ``sync_to_jakebrain``.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import httpx

RECALL_DEFAULT_BASE_URL = "https://backend.getrecall.ai/api/v1"
RECALL_DEFAULT_MIRROR_ROOT = Path.home() / ".jake" / "recall"
RECALL_DEFAULT_ENV_FILE = Path.home() / ".hermes" / ".env"

CONSENSUS_DEFAULT_MCP_URL = "https://mcp.consensus.app/mcp"
CONSENSUS_DEFAULT_BRIDGE_PATH = Path.home() / ".rig" / "bin" / "consensus-mcp"
CONSENSUS_DEFAULT_TOKEN_FILE = Path.home() / ".rig" / "secrets" / "consensus-mcp.token"
CONSENSUS_DEFAULT_KEYCHAIN_SERVICE = "com.rig.env.CONSENSUS_API_KEY"
CONSENSUS_MCP_PROTOCOL_VERSION = "2024-11-05"

CONSENSUS_ALLOWED_READ_TOOLS = frozenset({"search", "get_full_text", "find_threads", "get_thread"})

_BEARER_RE = re.compile(r"(Bearer\s+)[A-Za-z0-9._~+/=-]+", re.IGNORECASE)
_ENV_KEY_RE = re.compile(
    r"((?:RECALL_API_KEY|CONSENSUS_API_KEY|Authorization)\s*[:=]\s*)(?:Bearer\s+)?[^\s,;\"']+",
    re.IGNORECASE,
)


def _utc_iso_from_epoch(epoch_sec: float) -> str:
    return (
        dt.datetime.fromtimestamp(epoch_sec, tz=dt.timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def _sha256_short(text: str, length: int = 16) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:length]


def _scrub_text(text: str, secrets: Sequence[str]) -> str:
    """Remove any known secret literals and auth header tokens from text."""
    if not text:
        return text
    cleaned = text
    for secret in secrets:
        if secret and len(secret) >= 4 and secret in cleaned:
            cleaned = cleaned.replace(secret, "[REDACTED]")
    cleaned = _BEARER_RE.sub(r"\1[REDACTED]", cleaned)
    cleaned = _ENV_KEY_RE.sub(r"\1[REDACTED]", cleaned)
    return cleaned


def _scrub_payload(obj: Any, secrets: Sequence[str]) -> Any:
    """Recursively sanitize dictionaries, lists, and strings against secret leaks."""
    if isinstance(obj, str):
        return _scrub_text(obj, secrets)
    if isinstance(obj, dict):
        return {
            _scrub_text(str(k), secrets) if isinstance(k, str) else k: _scrub_payload(v, secrets)
            for k, v in obj.items()
        }
    if isinstance(obj, list):
        return [_scrub_payload(item, secrets) for item in obj]
    if isinstance(obj, tuple):
        return tuple(_scrub_payload(item, secrets) for item in obj)
    return obj


def _extract_tag_strings(raw_tags: Any) -> List[str]:
    """Normalize Recall tag objects or strings into deduplicated tag path/name strings."""
    if not isinstance(raw_tags, list):
        return []
    out: List[str] = []
    for item in raw_tags:
        val = ""
        if isinstance(item, dict):
            val = str(item.get("path") or item.get("name") or "").strip()
        elif isinstance(item, str):
            val = item.strip()
        if val and val not in out:
            out.append(val)
    return out


def _compact_snippet(text: str, max_chars: int = 320) -> str:
    collapsed = " ".join((text or "").split())
    if len(collapsed) <= max_chars:
        return collapsed
    return collapsed[: max_chars - 3].rstrip() + "..."


def _episode_exists(state: Any, category: str, needle: str) -> bool:
    """Check whether an episodic record for this exact item already exists in state."""
    if not hasattr(state, "connect"):
        return False
    try:
        conn = state.connect()
        row = conn.execute(
            "SELECT 1 FROM episodic_memory WHERE category = ? AND payload_json LIKE ? LIMIT 1",
            (category, f"%{needle}%"),
        ).fetchone()
        return row is not None
    except Exception:
        return False


class RecallConnector:
    """Read-only connector for Mike's Recall knowledge base (live API + local mirror)."""

    def __init__(
        self,
        base_url: str = RECALL_DEFAULT_BASE_URL,
        mirror_root: str | Path | None = None,
        env_file: str | Path | None = None,
        timeout: float = 20.0,
        http_client: Optional[httpx.Client] = None,
        allow_env_override: bool = False,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.mirror_root = Path(mirror_root).expanduser() if mirror_root is not None else RECALL_DEFAULT_MIRROR_ROOT
        self._explicit_env_file = env_file is not None
        self.env_file = Path(env_file).expanduser() if env_file is not None else RECALL_DEFAULT_ENV_FILE
        self.timeout = float(timeout)
        self._http_client = http_client
        self._allow_env_override = bool(allow_env_override)
        self._known_secrets: List[str] = []
        self._index_cache: Optional[Tuple[float, List[Dict[str, Any]], Dict[str, Dict[str, Any]]]] = None

    @property
    def index_path(self) -> Path:
        return self.mirror_root / "index.json"

    @property
    def cards_dir(self) -> Path:
        return self.mirror_root / "cards"

    def _register_secret(self, secret: Optional[str]) -> None:
        if secret and len(secret) >= 4 and secret not in self._known_secrets:
            self._known_secrets.append(secret)

    def _sanitize(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return _scrub_payload(payload, self._known_secrets)

    def _resolve_api_key(self) -> Tuple[Optional[str], Optional[str], Optional[str]]:
        """Return (api_key, source_label, error_reason) without exposing the secret."""
        if self._allow_env_override:
            env_val = os.environ.get("RECALL_API_KEY", "").strip().strip("\"'")
            if env_val:
                self._register_secret(env_val)
                return env_val, "env:RECALL_API_KEY", None

        if self.env_file.is_file():
            try:
                for raw_line in self.env_file.read_text(encoding="utf-8", errors="replace").splitlines():
                    line = raw_line.strip()
                    if line.startswith("export "):
                        line = line[len("export ") :].strip()
                    if line.startswith("RECALL_API_KEY="):
                        val = line.split("=", 1)[1].strip().strip("\"'")
                        if val:
                            self._register_secret(val)
                            return val, f"file:{self.env_file}:RECALL_API_KEY", None
            except OSError as exc:
                return None, None, f"Unable to read env file {self.env_file}: {exc.__class__.__name__}"

        if not self._explicit_env_file:
            env_val = os.environ.get("RECALL_API_KEY", "").strip().strip("\"'")
            if env_val:
                self._register_secret(env_val)
                return env_val, "env:RECALL_API_KEY", None

        return None, None, f"RECALL_API_KEY not found in {self.env_file}"

    def _load_index_with_map(self) -> Tuple[List[Dict[str, Any]], Dict[str, Dict[str, Any]]]:
        """Load local mirror index.json with mtime caching and card_id lookup map."""
        idx_file = self.index_path
        if idx_file.is_file():
            try:
                mtime = idx_file.stat().st_mtime
                if self._index_cache is not None and self._index_cache[0] == mtime:
                    return self._index_cache[1], self._index_cache[2]
                raw = json.loads(idx_file.read_text(encoding="utf-8"))
                if isinstance(raw, list):
                    cards = [c for c in raw if isinstance(c, dict)]
                    by_id = {
                        str(c.get("id") or c.get("card_id")): c
                        for c in cards
                        if (c.get("id") or c.get("card_id"))
                    }
                    self._index_cache = (mtime, cards, by_id)
                    return cards, by_id
            except Exception:
                pass

        # Fallback: synthesize minimal index from cards/*.json if index.json is absent
        synthesized: List[Dict[str, Any]] = []
        by_id_fallback: Dict[str, Dict[str, Any]] = {}
        if self.cards_dir.is_dir():
            for p in sorted(self.cards_dir.glob("*.json")):
                try:
                    data = json.loads(p.read_text(encoding="utf-8"))
                    if isinstance(data, dict):
                        cid = str(data.get("card_id") or data.get("id") or p.stem)
                        entry = {
                            "id": cid,
                            "title": data.get("title") or "",
                            "created_at": data.get("created_at") or "",
                            "tags": data.get("tags") or [],
                            "image": data.get("image") or "",
                            "source_url": data.get("source_url") or "",
                        }
                        synthesized.append(entry)
                        by_id_fallback[cid] = entry
                except Exception:
                    continue
        return synthesized, by_id_fallback

    def _request_live_json(self, path: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Perform a read-only GET against the Recall REST API."""
        key, _, key_err = self._resolve_api_key()
        if not key:
            raise RuntimeError(key_err or "missing_recall_api_key")

        url = f"{self.base_url}{path}"
        headers = {
            "Authorization": f"Bearer {key}",
            "Accept": "application/json",
        }
        clean_params = {k: v for k, v in (params or {}).items() if v is not None}

        if self._http_client is not None:
            resp = self._http_client.get(url, params=clean_params, headers=headers, timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
        else:
            with httpx.Client(timeout=self.timeout, follow_redirects=True) as client:
                resp = client.get(url, params=clean_params, headers=headers)
                resp.raise_for_status()
                data = resp.json()

        if not isinstance(data, dict):
            raise ValueError("Unexpected non-object JSON response from Recall API")
        return data

    def _normalize_card(
        self,
        raw: Dict[str, Any],
        provenance: str,
        index_lookup: Optional[Dict[str, Dict[str, Any]]] = None,
        score: Optional[float] = None,
        max_chunks: Optional[int] = None,
    ) -> Dict[str, Any]:
        cid = str(raw.get("card_id") or raw.get("id") or "").strip()
        idx_meta = (index_lookup or {}).get(cid, {})

        raw_tags = raw.get("tags") if raw.get("tags") else idx_meta.get("tags", [])
        tags = _extract_tag_strings(raw_tags)
        source_url = str(raw.get("source_url") or idx_meta.get("source_url") or "").strip()
        created_at = str(raw.get("created_at") or idx_meta.get("created_at") or "").strip()
        updated_at = str(raw.get("updated_at") or idx_meta.get("updated_at") or "").strip()
        title = str(raw.get("title") or idx_meta.get("title") or "(untitled)").strip()
        image = str(raw.get("image") or idx_meta.get("image") or "").strip()

        raw_chunks = raw.get("chunks") if isinstance(raw.get("chunks"), list) else []
        if max_chunks is not None:
            raw_chunks = raw_chunks[: max(0, int(max_chunks))]

        chunks: List[Dict[str, Any]] = []
        snippets: List[str] = []
        for ch in raw_chunks:
            if not isinstance(ch, dict):
                continue
            content = str(ch.get("content") or "").strip()
            chunks.append(
                {
                    "chunk_id": str(ch.get("chunk_id") or ""),
                    "content": content,
                    "timestamps": ch.get("timestamps") if isinstance(ch.get("timestamps"), list) else [],
                }
            )
            if content and len(snippets) < 3:
                snippets.append(_compact_snippet(content, 280))

        mirrored = (self.cards_dir / f"{cid}.json").is_file() if cid else False
        out: Dict[str, Any] = {
            "card_id": cid,
            "id": cid,
            "title": title,
            "source_url": source_url,
            "url": source_url,
            "created_at": created_at,
            "updated_at": updated_at,
            "tags": tags,
            "image": image,
            "snippets": snippets,
            "summary": snippets[0] if snippets else title,
            "chunks": chunks,
            "mirrored": mirrored,
            "provenance": provenance,
        }
        if score is not None:
            out["score"] = round(float(score), 4)
        return out

    @staticmethod
    def _matches_tag(tags: Sequence[str], wanted_tag: Optional[str]) -> bool:
        if not wanted_tag:
            return True
        needle = wanted_tag.strip().lower()
        if not needle:
            return True
        return any(needle in t.lower() for t in tags)

    @staticmethod
    def _matches_since(created_at: str, since: Optional[str]) -> bool:
        if not since:
            return True
        s_clean = since.strip()
        if not s_clean:
            return True
        return (created_at or "") >= s_clean

    @staticmethod
    def _safe_card_id(card_id: str) -> str:
        cleaned = (card_id or "").strip()
        if not cleaned or "/" in cleaned or "\\" in cleaned or ".." in cleaned:
            raise ValueError("Invalid card_id")
        return cleaned

    def health(self) -> Dict[str, Any]:
        """Inspect local Recall mirror metrics and API key presence without exposing secrets."""
        key, key_source, key_error = self._resolve_api_key()
        idx_exists = self.index_path.is_file()
        idx_mtime: Optional[float] = None
        idx_mtime_iso: Optional[str] = None
        if idx_exists:
            try:
                idx_mtime = self.index_path.stat().st_mtime
                idx_mtime_iso = _utc_iso_from_epoch(idx_mtime)
            except OSError:
                idx_mtime = None

        index_cards, _ = self._load_index_with_map()
        mirrored_count = 0
        if self.cards_dir.is_dir():
            try:
                mirrored_count = sum(1 for _ in self.cards_dir.glob("*.json"))
            except OSError:
                mirrored_count = 0

        manifest_exists = (self.mirror_root / "manifest.jsonl").is_file()
        key_present = key is not None
        ok = bool(key_present or len(index_cards) > 0 or mirrored_count > 0)

        return self._sanitize(
            {
                "ok": ok,
                "connector": "recall",
                "read_only": True,
                "live_base_url": self.base_url,
                "mirror_root": str(self.mirror_root),
                "index_exists": idx_exists,
                "index_card_count": len(index_cards),
                "mirrored_card_count": mirrored_count,
                "index_mtime": idx_mtime,
                "index_mtime_iso": idx_mtime_iso,
                "manifest_exists": manifest_exists,
                "api_key_present": key_present,
                "api_key_source": key_source,
                "api_key_error": None if key_present else key_error,
            }
        )

    def list_cards(
        self,
        tag: str | None = None,
        since: str | None = None,
        limit: int = 25,
    ) -> Dict[str, Any]:
        """List Recall cards offline-first from ~/.jake/recall/index.json."""
        cap = max(1, int(limit))
        cards, by_id = self._load_index_with_map()
        if not cards:
            return self._sanitize(
                {
                    "ok": False,
                    "connector": "recall",
                    "source": "mirror",
                    "total_matching": 0,
                    "count": 0,
                    "cards": [],
                    "results": [],
                    "error_code": "mirror_empty",
                    "error": f"Recall mirror index empty or missing at {self.index_path}",
                }
            )

        filtered: List[Dict[str, Any]] = []
        for raw in cards:
            norm = self._normalize_card(raw, provenance="mirror", index_lookup=by_id, max_chunks=0)
            if not self._matches_tag(norm["tags"], tag):
                continue
            if not self._matches_since(norm["created_at"], since):
                continue
            filtered.append(norm)

        filtered.sort(key=lambda c: (c.get("created_at") or "", c.get("card_id") or ""), reverse=True)
        shown = filtered[:cap]
        return self._sanitize(
            {
                "ok": True,
                "connector": "recall",
                "source": "mirror",
                "tag": tag,
                "since": since,
                "total_matching": len(filtered),
                "count": len(shown),
                "cards": shown,
                "results": shown,
            }
        )

    def _rank_local_chunks(self, chunks: List[Dict[str, Any]], query: str) -> List[Dict[str, Any]]:
        tokens = [t.lower() for t in re.findall(r"[A-Za-z0-9_]{2,}", query or "")]
        phrase = (query or "").strip().lower()
        if not tokens and not phrase:
            return chunks

        scored: List[Tuple[float, int, Dict[str, Any]]] = []
        for idx, ch in enumerate(chunks):
            content_l = str(ch.get("content") or "").lower()
            s = 0.0
            if phrase and phrase in content_l:
                s += 5.0
            for tok in tokens:
                cnt = content_l.count(tok)
                if cnt:
                    s += 1.0 + min(cnt, 5) * 0.25
            scored.append((s, -idx, ch))

        scored.sort(reverse=True)
        matched = [ch for s, _, ch in scored if s > 0]
        return matched if matched else chunks

    def get_card(
        self,
        card_id: str,
        focus: str | None = None,
        max_chunks: int = 20,
    ) -> Dict[str, Any]:
        """Retrieve a single Recall card (offline mirror first unless focus query is given)."""
        try:
            cid = self._safe_card_id(card_id)
        except ValueError as exc:
            return self._sanitize(
                {
                    "ok": False,
                    "connector": "recall",
                    "card_id": card_id,
                    "error_code": "invalid_card_id",
                    "error": str(exc),
                }
            )

        _, by_id = self._load_index_with_map()
        local_file = self.cards_dir / f"{cid}.json"

        if local_file.is_file() and not focus:
            try:
                raw_local = json.loads(local_file.read_text(encoding="utf-8"))
                norm = self._normalize_card(
                    raw_local,
                    provenance="mirror",
                    index_lookup=by_id,
                    max_chunks=max_chunks,
                )
                return self._sanitize(
                    {
                        "ok": True,
                        "connector": "recall",
                        "source": "mirror",
                        "fallback_used": False,
                        "card_id": cid,
                        "card": norm,
                    }
                )
            except Exception:
                pass

        params: Dict[str, Any] = {"max_chunks": int(max_chunks)}
        if focus:
            params["focus_query"] = focus

        live_err_msg: Optional[str] = None
        try:
            live_data = self._request_live_json(f"/cards/{cid}", params=params)
            norm = self._normalize_card(
                live_data,
                provenance="live",
                index_lookup=by_id,
                max_chunks=max_chunks,
            )
            return self._sanitize(
                {
                    "ok": True,
                    "connector": "recall",
                    "source": "live",
                    "fallback_used": False,
                    "card_id": cid,
                    "card": norm,
                }
            )
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if status == 404 and not local_file.is_file():
                return self._sanitize(
                    {
                        "ok": False,
                        "connector": "recall",
                        "source": "live",
                        "card_id": cid,
                        "status_code": 404,
                        "error_code": "not_found",
                        "error": f"Recall card {cid} not found (HTTP 404)",
                    }
                )
            live_err_msg = f"HTTP {status}"
        except Exception as exc:
            live_err_msg = f"{exc.__class__.__name__}: {exc}"

        if local_file.is_file():
            try:
                raw_local = json.loads(local_file.read_text(encoding="utf-8"))
                if focus and isinstance(raw_local.get("chunks"), list):
                    raw_local = dict(raw_local)
                    raw_local["chunks"] = self._rank_local_chunks(raw_local["chunks"], focus)
                norm = self._normalize_card(
                    raw_local,
                    provenance="mirror",
                    index_lookup=by_id,
                    max_chunks=max_chunks,
                )
                return self._sanitize(
                    {
                        "ok": True,
                        "connector": "recall",
                        "source": "mirror",
                        "fallback_used": True,
                        "live_error": live_err_msg,
                        "card_id": cid,
                        "card": norm,
                    }
                )
            except Exception as exc:
                live_err_msg = f"{live_err_msg}; mirror read failed: {exc.__class__.__name__}"

        return self._sanitize(
            {
                "ok": False,
                "connector": "recall",
                "card_id": cid,
                "error_code": "not_found" if not local_file.is_file() else "card_unavailable",
                "error": live_err_msg or f"Card {cid} unavailable",
            }
        )

    def _search_mirror(
        self,
        query: str,
        tag: Optional[str],
        since: Optional[str],
        limit: int,
    ) -> List[Dict[str, Any]]:
        """Full-text + metadata ranked offline search across ~/.jake/recall."""
        cards, by_id = self._load_index_with_map()
        if not cards:
            return []

        q_clean = (query or "").strip()
        phrase = q_clean.lower()
        tokens = []
        for t in re.findall(r"[A-Za-z0-9_]+", phrase):
            if (len(t) >= 2 or t.isdigit()) and t not in tokens:
                tokens.append(t)

        scored_hits: List[Tuple[float, str, Dict[str, Any]]] = []
        for entry in cards:
            cid = str(entry.get("id") or entry.get("card_id") or "").strip()
            if not cid:
                continue
            tags = _extract_tag_strings(entry.get("tags") or [])
            created_at = str(entry.get("created_at") or "")
            if not self._matches_tag(tags, tag):
                continue
            if not self._matches_since(created_at, since):
                continue

            title = str(entry.get("title") or "")
            title_l = title.lower()
            tags_l = " ".join(tags).lower()
            url_l = str(entry.get("source_url") or "").lower()

            score = 0.0
            if phrase:
                if phrase in title_l:
                    score += 8.0
                if phrase in tags_l:
                    score += 4.0
                if phrase in url_l:
                    score += 2.5

            for tok in tokens:
                if tok in title_l:
                    score += 3.0
                if tok in tags_l:
                    score += 2.0
                if tok in url_l:
                    score += 1.0

            matched_chunks: List[Dict[str, Any]] = []
            card_file = self.cards_dir / f"{cid}.json"
            if card_file.is_file() and (tokens or phrase):
                try:
                    raw_text = card_file.read_text(encoding="utf-8", errors="replace")
                    raw_low = raw_text.lower()
                    body_tok_hits = sum(1 for tok in tokens if tok in raw_low)
                    phrase_in_body = bool(phrase and len(phrase) >= 3 and phrase in raw_low)
                    if body_tok_hits > 0 or phrase_in_body or score > 0:
                        if phrase_in_body:
                            score += 4.0
                        score += body_tok_hits * 1.5
                        card_obj = json.loads(raw_text)
                        raw_chunks = card_obj.get("chunks") if isinstance(card_obj.get("chunks"), list) else []
                        ranked = self._rank_local_chunks(raw_chunks, q_clean)
                        matched_chunks = ranked[:3]
                except Exception:
                    pass

            if score > 0 or not q_clean:
                merged = dict(entry)
                merged["card_id"] = cid
                if matched_chunks:
                    merged["chunks"] = matched_chunks
                norm = self._normalize_card(
                    merged,
                    provenance="mirror",
                    index_lookup=by_id,
                    score=min(1.0, score / 12.0) if score > 0 else 0.1,
                    max_chunks=3,
                )
                scored_hits.append((score, created_at, norm))

        scored_hits.sort(key=lambda item: (item[0], item[1]), reverse=True)
        return [item[2] for item in scored_hits[: max(1, int(limit))]]

    def search(
        self,
        query: str,
        mode: str = "focused",
        tag: str | None = None,
        since: str | None = None,
        limit: int = 10,
        offline_fallback: bool = True,
    ) -> Dict[str, Any]:
        """Semantic search via live Recall API with offline local mirror fallback."""
        cap = max(1, int(limit))
        norm_mode = (mode or "focused").strip().lower()
        if norm_mode not in {"focused", "exhaustive", "offline"}:
            return self._sanitize(
                {
                    "ok": False,
                    "connector": "recall",
                    "query": query,
                    "mode": mode,
                    "count": 0,
                    "results": [],
                    "error_code": "invalid_mode",
                    "error": f"Unsupported Recall search mode {mode!r}; expected 'focused', 'exhaustive', or 'offline'",
                }
            )

        if not (query or "").strip():
            listed = self.list_cards(tag=tag, since=since, limit=cap)
            return self._sanitize(
                {
                    "ok": listed["ok"],
                    "connector": "recall",
                    "query": query,
                    "mode": norm_mode,
                    "source": "mirror",
                    "fallback_used": False,
                    "count": listed["count"],
                    "results": listed["results"],
                    "error_code": listed.get("error_code"),
                    "error": listed.get("error"),
                }
            )

        _, by_id = self._load_index_with_map()

        if norm_mode == "offline":
            mirror_hits = self._search_mirror(query=query, tag=tag, since=since, limit=cap)
            return self._sanitize(
                {
                    "ok": True,
                    "connector": "recall",
                    "query": query,
                    "mode": norm_mode,
                    "source": "mirror",
                    "fallback_used": False,
                    "count": len(mirror_hits),
                    "results": mirror_hits,
                }
            )

        live_error: Optional[str] = None
        live_error_code: Optional[str] = None
        try:
            params: Dict[str, Any] = {"q": query, "mode": norm_mode}
            if since:
                s_val = since.strip()
                params["date_from"] = s_val if "T" in s_val else f"{s_val}T00:00:00Z"

            data = self._request_live_json("/search", params=params)
            docs = data.get("documents") if isinstance(data.get("documents"), list) else []

            results: List[Dict[str, Any]] = []
            for rank_idx, doc in enumerate(docs):
                if not isinstance(doc, dict):
                    continue
                norm = self._normalize_card(
                    doc,
                    provenance="live",
                    index_lookup=by_id,
                    score=max(0.1, round(1.0 / (1.0 + rank_idx * 0.15), 4)),
                    max_chunks=3,
                )
                if not self._matches_tag(norm["tags"], tag):
                    continue
                if not self._matches_since(norm["created_at"], since):
                    continue
                results.append(norm)
                if len(results) >= cap:
                    break

            return self._sanitize(
                {
                    "ok": True,
                    "connector": "recall",
                    "query": query,
                    "mode": norm_mode,
                    "source": "live",
                    "fallback_used": False,
                    "total_chunks": data.get("total_chunks"),
                    "count": len(results),
                    "results": results,
                }
            )
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            live_error_code = "rate_limited" if status == 429 else ("unauthorized" if status in (401, 403) else "http_error")
            live_error = f"Recall API HTTP {status}"
        except Exception as exc:
            live_error_code = "live_unavailable"
            live_error = f"{exc.__class__.__name__}: {exc}"

        if offline_fallback:
            mirror_hits = self._search_mirror(query=query, tag=tag, since=since, limit=cap)
            has_mirror = self.index_path.is_file() or self.cards_dir.is_dir()
            if has_mirror:
                return self._sanitize(
                    {
                        "ok": True,
                        "connector": "recall",
                        "query": query,
                        "mode": norm_mode,
                        "source": "mirror",
                        "fallback_used": True,
                        "live_error_code": live_error_code,
                        "live_error": live_error,
                        "count": len(mirror_hits),
                        "results": mirror_hits,
                    }
                )

        return self._sanitize(
            {
                "ok": False,
                "connector": "recall",
                "query": query,
                "mode": norm_mode,
                "source": "live",
                "fallback_used": False,
                "count": 0,
                "results": [],
                "error_code": live_error_code or "search_failed",
                "error": live_error or "Recall search failed and offline mirror unavailable",
            }
        )

    def sync_to_jakebrain(
        self,
        state: Any,
        query: str = "",
        limit: int = 20,
    ) -> Dict[str, Any]:
        """Ingest Recall cards into JakeBrainState (semantic entities + episodic memory)."""
        cap = max(1, int(limit))
        if (query or "").strip():
            fetched = self.search(query=query, limit=cap, offline_fallback=True)
        else:
            fetched = self.list_cards(limit=cap)

        if not fetched.get("ok"):
            return self._sanitize(
                {
                    "ok": False,
                    "connector": "recall",
                    "query": query,
                    "ingested_count": 0,
                    "entities_upserted": 0,
                    "episodes_recorded": 0,
                    "entity_ids": [],
                    "episode_ids": [],
                    "error_code": fetched.get("error_code") or "fetch_failed",
                    "error": fetched.get("error") or "Unable to fetch Recall cards for sync",
                }
            )

        items = fetched.get("results") or fetched.get("cards") or []
        src_surface = str(fetched.get("source") or "mirror")

        entity_ids: List[int] = []
        episode_ids: List[int] = []
        skipped_duplicate_episodes = 0

        for item in items[:cap]:
            cid = str(item.get("card_id") or item.get("id") or "").strip()
            if not cid:
                continue

            snippets = list(item.get("snippets") or [])
            if not snippets:
                card_file = self.cards_dir / f"{cid}.json"
                if card_file.is_file():
                    try:
                        local_obj = json.loads(card_file.read_text(encoding="utf-8"))
                        for ch in (local_obj.get("chunks") or [])[:2]:
                            if isinstance(ch, dict) and ch.get("content"):
                                snippets.append(_compact_snippet(str(ch["content"]), 280))
                    except Exception:
                        pass

            title = str(item.get("title") or "(untitled)")
            source_url = str(item.get("source_url") or "")
            tags = list(item.get("tags") or [])
            created_at = str(item.get("created_at") or "")
            card_prov = str(item.get("provenance") or src_surface)
            provenance_uri = f"app.recall.it:{card_prov}:{cid}"
            summary_snippet = snippets[0] if snippets else title

            attrs = {
                "card_id": cid,
                "title": title,
                "source_url": source_url,
                "tags": tags,
                "created_at": created_at,
                "snippet": summary_snippet,
                "provenance": provenance_uri,
            }
            ent = state.upsert_entity(
                entity_type="recall_card",
                name=f"recall:{cid}",
                attributes=attrs,
                source=provenance_uri,
                confidence=0.95 if card_prov == "live" else 0.90,
            )
            entity_ids.append(int(ent["id"]))

            if ent.get("action") == "unchanged" and _episode_exists(state, "recall.card_ingest", cid):
                skipped_duplicate_episodes += 1
                continue

            ep = state.record_episode(
                actor="RecallConnector",
                category="recall.card_ingest",
                summary=f"Synced Recall card: {title} [{cid}]",
                payload={
                    "card_id": cid,
                    "title": title,
                    "source_url": source_url,
                    "tags": tags,
                    "query": query,
                    "provenance": provenance_uri,
                    "entity_id": int(ent["id"]),
                },
                outcome_score=1.0,
                tags=["recall", card_prov, *tags[:5]],
            )
            episode_ids.append(int(ep["id"]))

        return self._sanitize(
            {
                "ok": True,
                "connector": "recall",
                "query": query,
                "source": src_surface,
                "provenance": f"app.recall.it:{src_surface}",
                "ingested_count": len(entity_ids),
                "entities_upserted": len(entity_ids),
                "episodes_recorded": len(episode_ids),
                "episodes_skipped_duplicate": skipped_duplicate_episodes,
                "entity_ids": entity_ids,
                "episode_ids": episode_ids,
            }
        )


def _split_top_level_commas(meta_str: str) -> List[str]:
    """Split comma-separated metadata while preserving nested parens and numeric thousands commas."""
    parts: List[str] = []
    buf: List[str] = []
    depth = 0
    n = len(meta_str)
    for idx, ch in enumerate(meta_str):
        if ch == "(":
            depth += 1
            buf.append(ch)
        elif ch == ")":
            depth = max(0, depth - 1)
            buf.append(ch)
        elif ch == "," and depth == 0:
            prev_is_digit = idx > 0 and meta_str[idx - 1].isdigit()
            next_three_digits = idx + 3 < n and meta_str[idx + 1 : idx + 4].isdigit() and (
                idx + 4 == n or not meta_str[idx + 4].isdigit()
            )
            if prev_is_digit and next_three_digits:
                buf.append(ch)
                continue
            token = "".join(buf).strip()
            if token:
                parts.append(token)
            buf = []
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def _parse_authors_list(authors_str: str) -> List[str]:
    raw = (authors_str or "").strip()
    if not raw:
        return []
    normalized = re.sub(r"\s+and\s+", ", ", raw)
    out: List[str] = []
    for piece in normalized.split(","):
        name = piece.strip()
        if name and name not in out:
            out.append(name)
    return out


def parse_consensus_markdown_papers(markdown_text: str, limit: int = 10) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Parse Consensus MCP search Markdown output into normalized paper dicts."""
    text = (markdown_text or "").strip()
    if not text:
        return [], {"total_found": 0}

    found_match = re.search(r"Found\s+([\d,]+)\s+papers?", text, re.IGNORECASE)
    total_found = int(found_match.group(1).replace(",", "")) if found_match else None

    blocks = re.split(r"(?m)^(?=\[\d+\]\s+\[)", text)
    papers: List[Dict[str, Any]] = []

    date_token_re = re.compile(r"^((?:19|20)\d{2})(?:-\d{2}(?:-\d{2})?)?$")
    cite_re = re.compile(r"^([\d,]+)\s+citations?(?:\s*\(([\d,]+)\s+influential\))?$", re.IGNORECASE)
    sjr_re = re.compile(r"^SJR\s+(Q[1-4])$", re.IGNORECASE)

    for block in blocks:
        b = block.strip()
        if not re.match(r"^\[\d+\]\s+\[", b):
            continue

        lines = b.splitlines()
        header = lines[0].strip()

        idx_prefix = re.match(r"^\[(\d+)\]\s+\[", header)
        if not idx_prefix:
            continue
        after_bracket = header[idx_prefix.end() :]
        url_sep = re.search(r"\]\((https?://[^\s)]+)\)", after_bracket)
        if not url_sep:
            continue

        title = after_bracket[: url_sep.start()].strip()
        url = url_sep.group(1).strip()
        rest_meta = after_bracket[url_sep.end() :].strip()
        if rest_meta.startswith("(") and rest_meta.endswith(")"):
            rest_meta = rest_meta[1:-1].strip()

        tokens = _split_top_level_commas(rest_meta) if rest_meta else []
        date_idx: Optional[int] = None
        year: Optional[int] = None
        published_date: Optional[str] = None

        for i, tok in enumerate(tokens):
            m_date = date_token_re.match(tok)
            if m_date:
                date_idx = i
                year = int(m_date.group(1))
                published_date = tok
                break

        authors_display = ""
        meta_tail: List[str] = []
        if date_idx is not None:
            authors_display = ", ".join(tokens[:date_idx]).strip()
            meta_tail = tokens[date_idx + 1 :]
        else:
            for i, tok in enumerate(tokens):
                if cite_re.match(tok) or tok.upper().startswith("DOI:") or sjr_re.match(tok):
                    authors_display = ", ".join(tokens[:i]).strip()
                    meta_tail = tokens[i:]
                    break
            else:
                authors_display = ", ".join(tokens).strip()

        citation_count = 0
        influential_citations = 0
        doi: Optional[str] = None
        sjr_quartile: Optional[str] = None
        is_preprint = False
        journal_parts: List[str] = []

        for tok in meta_tail:
            m_cite = cite_re.match(tok)
            if m_cite:
                citation_count = int(m_cite.group(1).replace(",", ""))
                if m_cite.group(2):
                    influential_citations = int(m_cite.group(2).replace(",", ""))
                continue
            if tok.upper().startswith("DOI:"):
                doi = tok.split(":", 1)[1].strip() or None
                continue
            m_sjr = sjr_re.match(tok)
            if m_sjr:
                sjr_quartile = m_sjr.group(1).upper()
                continue
            if tok.strip().lower() == "preprint":
                is_preprint = True
                continue
            if year is None:
                m_any_yr = re.search(r"\b((?:19|20)\d{2})\b", tok)
                if m_any_yr and tok.strip().isdigit():
                    year = int(m_any_yr.group(1))
                    continue
            journal_parts.append(tok)

        journal = ", ".join(journal_parts).strip() or None

        paper_id = ""
        full_text_available = False
        study_type: Optional[str] = None
        institutions: Optional[str] = None
        sample_size: Optional[str] = None
        population: Optional[str] = None
        body_lines: List[str] = []

        for raw_line in lines[1:]:
            stripped = raw_line.strip()
            if not stripped:
                continue
            if stripped.startswith("Copyright ") or stripped.startswith("©"):
                continue
            if stripped.lower().startswith("id:"):
                id_rhs = stripped.split(":", 1)[1].strip()
                if "full text available" in id_rhs.lower():
                    full_text_available = True
                paper_id = id_rhs.split("·")[0].strip()
                continue
            if stripped.startswith("Study:"):
                study_type = stripped.split(":", 1)[1].strip() or None
                continue
            if stripped.startswith("Institutions:"):
                institutions = stripped.split(":", 1)[1].strip() or None
                continue
            if stripped.startswith("Sample size:"):
                sample_size = stripped.split(":", 1)[1].strip() or None
                continue
            if stripped.startswith("Population:"):
                population = stripped.split(":", 1)[1].strip() or None
                continue
            body_lines.append(stripped)

        if not paper_id:
            m_url_id = re.search(r"/papers/details/([^/?#]+)", url)
            paper_id = m_url_id.group(1) if m_url_id else (doi or f"paper-{_sha256_short(title)}")

        summary_text = " ".join(body_lines).strip()
        short_summary = _compact_snippet(summary_text or title, 360)
        authors_list = _parse_authors_list(authors_display)

        paper_meter = {
            "study_type": study_type or "unspecified",
            "sjr_quartile": sjr_quartile,
            "citation_count": citation_count,
            "influential_citations": influential_citations,
            "peer_reviewed": not is_preprint,
            "summary": short_summary,
        }

        papers.append(
            {
                "paper_id": paper_id,
                "title": title,
                "authors": authors_list,
                "authors_display": authors_display,
                "year": year,
                "published_date": published_date,
                "doi": doi,
                "citation_count": citation_count,
                "influential_citations": influential_citations,
                "journal": journal,
                "sjr_quartile": sjr_quartile,
                "study_type": study_type,
                "institutions": institutions,
                "sample_size": sample_size,
                "population": population,
                "full_text_available": full_text_available,
                "is_preprint": is_preprint,
                "consensus_meter": paper_meter,
                "summary": summary_text or title,
                "url": url,
                "score": round(1.0 / (1.0 + len(papers) * 0.12), 4),
            }
        )
        if len(papers) >= max(1, int(limit)):
            break

    meta_info = {
        "total_found": total_found if total_found is not None else len(papers),
    }
    return papers, meta_info


class ConsensusConnector:
    """Read-only Streamable-HTTP + stdio bridge connector for Consensus MCP."""

    def __init__(
        self,
        mcp_url: str = CONSENSUS_DEFAULT_MCP_URL,
        bridge_path: str | Path | None = None,
        token_file: str | Path | None = None,
        env_key_var: str = "CONSENSUS_API_KEY",
        keychain_service: str = CONSENSUS_DEFAULT_KEYCHAIN_SERVICE,
        timeout: float = 45.0,
        http_client: Optional[httpx.Client] = None,
        bridge_runner: Optional[Callable[[List[Dict[str, Any]]], List[Dict[str, Any]]]] = None,
        allow_keychain: bool = True,
        allow_bridge_fallback: bool = True,
    ) -> None:
        self.mcp_url = mcp_url
        self.bridge_path = Path(bridge_path).expanduser() if bridge_path is not None else CONSENSUS_DEFAULT_BRIDGE_PATH
        if token_file is not None:
            self.token_file = Path(token_file).expanduser()
        else:
            env_tf = os.environ.get("CONSENSUS_TOKEN_FILE", "").strip()
            self.token_file = Path(env_tf).expanduser() if env_tf else CONSENSUS_DEFAULT_TOKEN_FILE
        self.env_key_var = env_key_var
        self.keychain_service = keychain_service
        self.timeout = float(timeout)
        self._http_client = http_client
        self._bridge_runner = bridge_runner
        self._allow_keychain = bool(allow_keychain)
        self.allow_bridge_fallback = bool(allow_bridge_fallback)

        self._session_id: Optional[str] = None
        self._protocol_version: Optional[str] = None
        self._rpc_seq: int = 10
        self._known_secrets: List[str] = []

    def _register_secret(self, secret: Optional[str]) -> None:
        if secret and len(secret) >= 4 and secret not in self._known_secrets:
            self._known_secrets.append(secret)

    def _sanitize(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return _scrub_payload(payload, self._known_secrets)

    def _next_rpc_id(self) -> int:
        self._rpc_seq += 1
        return self._rpc_seq

    def _resolve_token(self) -> Dict[str, Any]:
        """Resolve Consensus bearer token following doctrine order without exposing it."""
        env_val = os.environ.get(self.env_key_var, "").strip()
        if env_val:
            self._register_secret(env_val)
            return {
                "present": True,
                "token": env_val,
                "source": f"env:{self.env_key_var}",
                "token_file_mode_ok": None,
                "error_code": None,
                "error": None,
            }

        perm_error_code: Optional[str] = None
        perm_error_msg: Optional[str] = None
        token_file_mode_ok: Optional[bool] = None

        if self.token_file.exists():
            try:
                st = self.token_file.stat()
                mode_oct = st.st_mode & 0o777
                if st.st_mode & 0o077:
                    token_file_mode_ok = False
                    perm_error_code = "insecure_token_permissions"
                    perm_error_msg = (
                        f"Refusing Consensus token file {self.token_file} with mode "
                        f"{oct(mode_oct)} (must be 0o600)"
                    )
                else:
                    token_file_mode_ok = True
                    file_val = self.token_file.read_text(encoding="utf-8", errors="replace").strip()
                    if file_val:
                        self._register_secret(file_val)
                        return {
                            "present": True,
                            "token": file_val,
                            "source": f"file:{self.token_file}",
                            "token_file_mode_ok": True,
                            "error_code": None,
                            "error": None,
                        }
            except OSError as exc:
                perm_error_code = "token_file_read_error"
                perm_error_msg = f"Cannot inspect token file {self.token_file}: {exc.__class__.__name__}"

        if self._allow_keychain and sys.platform == "darwin" and self.keychain_service:
            try:
                proc = subprocess.run(
                    ["security", "find-generic-password", "-s", self.keychain_service, "-w"],
                    capture_output=True,
                    text=True,
                    timeout=8,
                )
                if proc.returncode == 0 and proc.stdout.strip():
                    kc_val = proc.stdout.strip()
                    self._register_secret(kc_val)
                    return {
                        "present": True,
                        "token": kc_val,
                        "source": f"keychain:{self.keychain_service}",
                        "token_file_mode_ok": token_file_mode_ok,
                        "error_code": None,
                        "error": None,
                    }
            except Exception:
                pass

        return {
            "present": False,
            "token": None,
            "source": None,
            "token_file_mode_ok": token_file_mode_ok,
            "error_code": perm_error_code or "missing_api_key",
            "error": perm_error_msg
            or (
                f"Consensus API key not found (checked ${self.env_key_var}, "
                f"{self.token_file} mode 0600, keychain {self.keychain_service})"
            ),
        }

    def health(self) -> Dict[str, Any]:
        """Verify Consensus token source hygiene and bridge binary availability."""
        tok = self._resolve_token()
        bridge_exists = self.bridge_path.is_file()
        bridge_executable = bool(bridge_exists and os.access(self.bridge_path, os.X_OK))
        tf_exists = self.token_file.exists()
        tf_mode_ok = tok["token_file_mode_ok"]
        if tf_exists and tf_mode_ok is None:
            try:
                tf_mode_ok = (self.token_file.stat().st_mode & 0o077) == 0
            except OSError:
                tf_mode_ok = False

        return self._sanitize(
            {
                "ok": bool(tok["present"]),
                "connector": "consensus",
                "read_only": True,
                "mcp_url": self.mcp_url,
                "token_present": bool(tok["present"]),
                "token_source": tok["source"],
                "token_file_path": str(self.token_file),
                "token_file_exists": tf_exists,
                "token_file_mode_ok": tf_mode_ok,
                "bridge_path": str(self.bridge_path),
                "bridge_exists": bridge_exists,
                "bridge_executable": bridge_executable,
                "error_code": tok["error_code"],
                "error": tok["error"],
            }
        )

    @staticmethod
    def _parse_streamable_http_messages(status_code: int, content_type: str, body: str) -> List[Dict[str, Any]]:
        if status_code == 202 or not (body or "").strip():
            return []
        msgs: List[Dict[str, Any]] = []
        if "event-stream" in (content_type or "").lower():
            for raw_line in body.splitlines():
                line = raw_line.strip()
                if line.startswith("data:"):
                    payload = line[5:].strip()
                    if payload:
                        try:
                            parsed = json.loads(payload)
                            if isinstance(parsed, dict):
                                msgs.append(parsed)
                            elif isinstance(parsed, list):
                                msgs.extend(x for x in parsed if isinstance(x, dict))
                        except Exception:
                            continue
        else:
            parsed = json.loads(body)
            if isinstance(parsed, dict):
                msgs.append(parsed)
            elif isinstance(parsed, list):
                msgs.extend(x for x in parsed if isinstance(x, dict))
        return msgs

    def _post_mcp_http(
        self,
        client: httpx.Client,
        token: str,
        rpc_msg: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        headers: Dict[str, str] = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self._session_id:
            headers["Mcp-Session-Id"] = self._session_id
        if self._protocol_version:
            headers["MCP-Protocol-Version"] = self._protocol_version

        resp = client.post(self.mcp_url, content=json.dumps(rpc_msg).encode("utf-8"), headers=headers)
        if resp.status_code >= 400:
            resp.raise_for_status()

        sid = resp.headers.get("mcp-session-id") or resp.headers.get("Mcp-Session-Id")
        if sid:
            self._session_id = sid

        return self._parse_streamable_http_messages(
            status_code=resp.status_code,
            content_type=resp.headers.get("content-type", ""),
            body=resp.text,
        )

    def _ensure_http_initialized(self, client: httpx.Client, token: str) -> None:
        if self._session_id is not None:
            return
        init_id = self._next_rpc_id()
        init_req = {
            "jsonrpc": "2.0",
            "id": init_id,
            "method": "initialize",
            "params": {
                "protocolVersion": CONSENSUS_MCP_PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "jakebrain-consensus-connector", "version": "1.0.0"},
            },
        }
        msgs = self._post_mcp_http(client, token, init_req)
        for m in msgs:
            proto = (m.get("result") or {}).get("protocolVersion") if isinstance(m.get("result"), dict) else None
            if proto:
                self._protocol_version = str(proto)
        self._post_mcp_http(client, token, {"jsonrpc": "2.0", "method": "notifications/initialized"})

    def _call_tool_http(self, tool_name: str, arguments: Dict[str, Any], token: str) -> Dict[str, Any]:
        req_id = self._next_rpc_id()
        call_msg = {
            "jsonrpc": "2.0",
            "id": req_id,
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": arguments},
        }

        def _run_with_client(client: httpx.Client) -> List[Dict[str, Any]]:
            try:
                self._ensure_http_initialized(client, token)
                return self._post_mcp_http(client, token, call_msg)
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code in (400, 404) and self._session_id is not None:
                    self._session_id = None
                    self._protocol_version = None
                    self._ensure_http_initialized(client, token)
                    return self._post_mcp_http(client, token, call_msg)
                raise

        if self._http_client is not None:
            msgs = _run_with_client(self._http_client)
        else:
            with httpx.Client(timeout=self.timeout, follow_redirects=True) as client:
                msgs = _run_with_client(client)

        target = next((m for m in msgs if m.get("id") == req_id), msgs[-1] if msgs else None)
        if target is None:
            return {
                "ok": False,
                "transport": "streamable_http",
                "error_code": "empty_mcp_response",
                "error": f"Empty JSON-RPC response from Consensus MCP for tool {tool_name!r}",
            }
        return self._unwrap_rpc_result(target, transport="streamable_http")

    def _call_tool_bridge(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        init_msg = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": CONSENSUS_MCP_PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "jakebrain-consensus-connector", "version": "1.0.0"},
            },
        }
        notif_msg = {"jsonrpc": "2.0", "method": "notifications/initialized"}
        call_msg = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": arguments},
        }

        if self._bridge_runner is not None:
            responses = self._bridge_runner([init_msg, notif_msg, call_msg])
            target = next((r for r in responses if r.get("id") == 2), responses[-1] if responses else None)
            if target is None:
                return {
                    "ok": False,
                    "transport": "stdio_bridge",
                    "error_code": "empty_bridge_response",
                    "error": "Bridge returned no JSON-RPC response",
                }
            return self._unwrap_rpc_result(target, transport="stdio_bridge")

        if not (self.bridge_path.is_file() and os.access(self.bridge_path, os.X_OK)):
            return {
                "ok": False,
                "transport": "stdio_bridge",
                "error_code": "bridge_unavailable",
                "error": f"Consensus bridge executable not found at {self.bridge_path}",
            }

        proc = subprocess.Popen(
            [str(self.bridge_path), self.mcp_url],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            assert proc.stdin is not None and proc.stdout is not None
            proc.stdin.write(json.dumps(init_msg) + "\n")
            proc.stdin.flush()
            init_line = proc.stdout.readline().strip()
            if not init_line:
                proc.wait(timeout=5)
                stderr_txt = (proc.stderr.read() if proc.stderr else "").strip()
                err_code = "missing_api_key" if proc.returncode == 2 else "bridge_init_failed"
                return {
                    "ok": False,
                    "transport": "stdio_bridge",
                    "error_code": err_code,
                    "error": stderr_txt or f"consensus-mcp exited with code {proc.returncode}",
                }

            proc.stdin.write(json.dumps(notif_msg) + "\n")
            proc.stdin.write(json.dumps(call_msg) + "\n")
            proc.stdin.flush()

            target_obj: Optional[Dict[str, Any]] = None
            for _ in range(10):
                line = proc.stdout.readline()
                if not line:
                    break
                line = line.strip()
                if not line:
                    continue
                try:
                    parsed = json.loads(line)
                    if isinstance(parsed, dict) and parsed.get("id") == 2:
                        target_obj = parsed
                        break
                except Exception:
                    continue

            proc.stdin.close()
            proc.wait(timeout=10)
            if target_obj is None:
                return {
                    "ok": False,
                    "transport": "stdio_bridge",
                    "error_code": "empty_bridge_response",
                    "error": "No matching tool response from consensus-mcp stdio bridge",
                }
            return self._unwrap_rpc_result(target_obj, transport="stdio_bridge")
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=3)

    @staticmethod
    def _unwrap_rpc_result(rpc_obj: Dict[str, Any], transport: str) -> Dict[str, Any]:
        if "error" in rpc_obj and rpc_obj["error"]:
            err = rpc_obj["error"]
            msg = str(err.get("message") if isinstance(err, dict) else err)
            low = msg.lower()
            code = "rate_limited" if ("429" in low or "rate limit" in low or "too many" in low) else (
                "unauthorized" if ("401" in low or "403" in low or "unauthorized" in low) else "rpc_error"
            )
            return {
                "ok": False,
                "transport": transport,
                "error_code": code,
                "rpc_code": err.get("code") if isinstance(err, dict) else None,
                "error": msg,
            }

        result = rpc_obj.get("result")
        if not isinstance(result, dict):
            return {
                "ok": False,
                "transport": transport,
                "error_code": "malformed_result",
                "error": "JSON-RPC result was not an object",
            }

        texts: List[str] = []
        for item in result.get("content") or []:
            if isinstance(item, dict) and isinstance(item.get("text"), str):
                texts.append(item["text"])
        combined_text = "\n".join(texts).strip()

        if result.get("isError"):
            low = combined_text.lower()
            code = "rate_limited" if ("429" in low or "rate limit" in low or "quota" in low) else "mcp_tool_error"
            return {
                "ok": False,
                "transport": transport,
                "error_code": code,
                "error": combined_text or "Consensus MCP returned isError=true",
            }

        return {
            "ok": True,
            "transport": transport,
            "text": combined_text,
            "structured": result.get("structuredContent"),
        }

    def _call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Invoke a read-only Consensus MCP tool via Streamable-HTTP with bridge fallback."""
        if tool_name not in CONSENSUS_ALLOWED_READ_TOOLS:
            return self._sanitize(
                {
                    "ok": False,
                    "connector": "consensus",
                    "error_code": "write_forbidden",
                    "error": f"Tool {tool_name!r} is not permitted on read-only ConsensusConnector",
                }
            )

        clean_args = {k: v for k, v in arguments.items() if v is not None}
        tok = self._resolve_token()

        if not tok["present"]:
            if self._bridge_runner is not None:
                return self._sanitize(self._call_tool_bridge(tool_name, clean_args))
            return self._sanitize(
                {
                    "ok": False,
                    "connector": "consensus",
                    "transport": "none",
                    "error_code": tok["error_code"] or "missing_api_key",
                    "error": tok["error"],
                }
            )

        try:
            return self._sanitize(self._call_tool_http(tool_name, clean_args, str(tok["token"])))
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            retry_after = exc.response.headers.get("retry-after") or exc.response.headers.get("Retry-After")
            if status == 429:
                return self._sanitize(
                    {
                        "ok": False,
                        "connector": "consensus",
                        "transport": "streamable_http",
                        "status_code": 429,
                        "retry_after": retry_after,
                        "error_code": "rate_limited",
                        "error": "Consensus API rate limit exceeded (HTTP 429)",
                    }
                )
            if status in (401, 403):
                return self._sanitize(
                    {
                        "ok": False,
                        "connector": "consensus",
                        "transport": "streamable_http",
                        "status_code": status,
                        "error_code": "unauthorized",
                        "error": f"Consensus API authentication rejected (HTTP {status})",
                    }
                )
            http_err = f"HTTP {status}"
        except Exception as exc:
            http_err = f"{exc.__class__.__name__}: {exc}"

        if self.allow_bridge_fallback and (
            self._bridge_runner is not None
            or (self.bridge_path.is_file() and os.access(self.bridge_path, os.X_OK))
        ):
            bridge_res = self._call_tool_bridge(tool_name, clean_args)
            bridge_res["http_fallback_reason"] = http_err
            return self._sanitize(bridge_res)

        return self._sanitize(
            {
                "ok": False,
                "connector": "consensus",
                "transport": "streamable_http",
                "error_code": "transport_error",
                "error": http_err,
            }
        )

    @staticmethod
    def _normalize_json_paper(raw: Dict[str, Any]) -> Dict[str, Any]:
        title = str(raw.get("title") or "(untitled)").strip()
        raw_authors = raw.get("authors")
        if isinstance(raw_authors, list):
            authors = [str(a).strip() for a in raw_authors if str(a).strip()]
            authors_display = ", ".join(authors)
        elif isinstance(raw_authors, str):
            authors_display = raw_authors.strip()
            authors = _parse_authors_list(authors_display)
        else:
            authors = []
            authors_display = ""

        year_raw = raw.get("year")
        year = int(year_raw) if isinstance(year_raw, (int, float)) or (isinstance(year_raw, str) and year_raw.isdigit()) else None
        doi = str(raw.get("doi") or "").strip() or None
        cites_raw = raw.get("citation_count", raw.get("citations", 0))
        citation_count = int(cites_raw) if isinstance(cites_raw, (int, float)) else 0
        summary = str(raw.get("summary") or raw.get("abstract") or title).strip()
        url = str(raw.get("url") or raw.get("link") or "").strip()
        paper_id = str(raw.get("paper_id") or raw.get("id") or doi or f"paper-{_sha256_short(title)}").strip()
        study_type = str(raw.get("study_type") or raw.get("study_design") or "").strip() or None
        is_preprint = bool(raw.get("is_preprint", False))
        meter = raw.get("consensus_meter") if isinstance(raw.get("consensus_meter"), dict) else {
            "study_type": study_type or "unspecified",
            "sjr_quartile": raw.get("sjr_quartile"),
            "citation_count": citation_count,
            "peer_reviewed": not is_preprint,
            "summary": _compact_snippet(summary, 360),
        }
        return {
            "paper_id": paper_id,
            "title": title,
            "authors": authors,
            "authors_display": authors_display,
            "year": year,
            "published_date": raw.get("published_date"),
            "doi": doi,
            "citation_count": citation_count,
            "influential_citations": int(raw.get("influential_citations") or 0),
            "journal": raw.get("journal"),
            "sjr_quartile": raw.get("sjr_quartile"),
            "study_type": study_type,
            "institutions": raw.get("institutions"),
            "full_text_available": bool(raw.get("full_text_available", False)),
            "is_preprint": is_preprint,
            "consensus_meter": meter,
            "summary": summary,
            "url": url,
        }

    def search(
        self,
        query: str,
        limit: int = 10,
        year_min: int | None = None,
        study_types: list[str] | None = None,
    ) -> Dict[str, Any]:
        """Search peer-reviewed papers via Consensus MCP and return normalized records."""
        q_clean = (query or "").strip()
        if not q_clean:
            return self._sanitize(
                {
                    "ok": False,
                    "connector": "consensus",
                    "query": query,
                    "count": 0,
                    "papers": [],
                    "results": [],
                    "error_code": "empty_query",
                    "error": "Consensus search query must be non-empty",
                }
            )

        cap = max(1, int(limit))
        args: Dict[str, Any] = {
            "query": q_clean,
            "page_size": cap,
        }
        if year_min is not None:
            args["year_min"] = int(year_min)
        if study_types is not None:
            args["study_types"] = list(study_types)

        raw_res = self._call_tool("search", args)
        if not raw_res.get("ok"):
            return self._sanitize(
                {
                    "ok": False,
                    "connector": "consensus",
                    "query": q_clean,
                    "count": 0,
                    "papers": [],
                    "results": [],
                    "transport": raw_res.get("transport"),
                    "status_code": raw_res.get("status_code"),
                    "retry_after": raw_res.get("retry_after"),
                    "error_code": raw_res.get("error_code") or "search_failed",
                    "error": raw_res.get("error") or "Consensus search failed",
                }
            )

        text = str(raw_res.get("text") or "").strip()
        structured = raw_res.get("structured")
        papers: List[Dict[str, Any]] = []
        total_found = 0

        if isinstance(structured, dict) and isinstance(structured.get("papers"), list):
            papers = [self._normalize_json_paper(p) for p in structured["papers"][:cap] if isinstance(p, dict)]
            total_found = int(structured.get("total_found") or len(papers))
        elif text.startswith("{") or text.startswith("["):
            try:
                parsed_json = json.loads(text)
                if isinstance(parsed_json, dict):
                    raw_list = parsed_json.get("papers") or parsed_json.get("results") or []
                    papers = [self._normalize_json_paper(p) for p in raw_list[:cap] if isinstance(p, dict)]
                    total_found = int(parsed_json.get("total_found") or len(papers))
                elif isinstance(parsed_json, list):
                    papers = [self._normalize_json_paper(p) for p in parsed_json[:cap] if isinstance(p, dict)]
                    total_found = len(papers)
            except Exception:
                papers, meta = parse_consensus_markdown_papers(text, limit=cap)
                total_found = meta["total_found"]
        else:
            papers, meta = parse_consensus_markdown_papers(text, limit=cap)
            total_found = meta["total_found"]

        design_counts: Dict[str, int] = {}
        q1_count = 0
        peer_reviewed_count = 0
        total_citations = 0
        for p in papers:
            st_type = str(p.get("study_type") or "unspecified")
            design_counts[st_type] = design_counts.get(st_type, 0) + 1
            if p.get("sjr_quartile") == "Q1":
                q1_count += 1
            if not p.get("is_preprint", False):
                peer_reviewed_count += 1
            total_citations += int(p.get("citation_count") or 0)

        top_summary = (
            f"Retrieved {len(papers)} papers (total matched: {total_found}); "
            f"{peer_reviewed_count} peer-reviewed, {q1_count} SJR Q1, {total_citations} combined citations."
            if papers
            else f"No papers returned for query {q_clean!r}."
        )
        aggregate_meter = {
            "paper_count": len(papers),
            "total_found": total_found,
            "peer_reviewed_count": peer_reviewed_count,
            "q1_journal_count": q1_count,
            "total_citations": total_citations,
            "study_designs": design_counts,
            "summary": top_summary,
        }

        return self._sanitize(
            {
                "ok": True,
                "connector": "consensus",
                "transport": raw_res.get("transport"),
                "query": q_clean,
                "total_found": total_found,
                "count": len(papers),
                "consensus_meter": aggregate_meter,
                "summary": top_summary,
                "papers": papers,
                "results": papers,
            }
        )

    def get_full_text(
        self,
        paper_id: str,
        cursor: str | None = None,
    ) -> Dict[str, Any]:
        """Read full open-access text for a paper ID or DOI via Consensus MCP."""
        pid = (paper_id or "").strip()
        if not pid and not cursor:
            return self._sanitize(
                {
                    "ok": False,
                    "connector": "consensus",
                    "paper_id": paper_id,
                    "error_code": "invalid_paper_id",
                    "error": "paper_id or cursor must be provided",
                }
            )

        if cursor:
            args: Dict[str, Any] = {"cursor": cursor}
        elif pid.startswith("10.") or "doi.org/" in pid.lower():
            args = {"dois": [pid]}
        else:
            args = {"paper_ids": [pid]}

        raw_res = self._call_tool("get_full_text", args)
        if not raw_res.get("ok"):
            return self._sanitize(
                {
                    "ok": False,
                    "connector": "consensus",
                    "paper_id": pid,
                    "transport": raw_res.get("transport"),
                    "status_code": raw_res.get("status_code"),
                    "error_code": raw_res.get("error_code") or "full_text_failed",
                    "error": raw_res.get("error"),
                }
            )

        text = str(raw_res.get("text") or "")
        m_cursor = re.search(r'Continue:\s*get_full_text\(cursor="([^"]+)"\)', text)
        next_cursor = m_cursor.group(1) if m_cursor else None
        blocked = bool(
            re.search(r"\b(?:not open access|blocked|retracted)\b", text[:400], re.IGNORECASE)
            and len(text) < 800
        )

        return self._sanitize(
            {
                "ok": True,
                "connector": "consensus",
                "transport": raw_res.get("transport"),
                "paper_id": pid,
                "blocked": blocked,
                "next_cursor": next_cursor,
                "text": text,
            }
        )

    def find_threads(
        self,
        query: str = "",
        limit: int = 20,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """List or search existing Consensus research threads (read-only)."""
        q_clean = (query or "").strip()
        args: Dict[str, Any] = {
            "limit": max(1, min(100, int(limit))),
            "offset": max(0, int(offset)),
        }
        if q_clean:
            args["query"] = q_clean

        raw_res = self._call_tool("find_threads", args)
        if not raw_res.get("ok"):
            return self._sanitize(
                {
                    "ok": False,
                    "connector": "consensus",
                    "query": q_clean,
                    "count": 0,
                    "threads": [],
                    "transport": raw_res.get("transport"),
                    "status_code": raw_res.get("status_code"),
                    "error_code": raw_res.get("error_code") or "find_threads_failed",
                    "error": raw_res.get("error"),
                }
            )

        text = str(raw_res.get("text") or "").strip()
        threads: List[Dict[str, Any]] = []
        if text:
            try:
                parsed = json.loads(text)
                if isinstance(parsed, dict) and isinstance(parsed.get("threads"), list):
                    threads = [t for t in parsed["threads"] if isinstance(t, dict)]
                elif isinstance(parsed, list):
                    threads = [t for t in parsed if isinstance(t, dict)]
            except Exception:
                threads = [{"raw_text": text}]

        return self._sanitize(
            {
                "ok": True,
                "connector": "consensus",
                "transport": raw_res.get("transport"),
                "query": q_clean,
                "count": len(threads),
                "threads": threads,
            }
        )

    def get_thread(
        self,
        thread_id: str,
        interaction_id: str | None = None,
        include_trace: bool = False,
    ) -> Dict[str, Any]:
        """Read a Consensus research thread and its cited synthesis interactions."""
        tid = (thread_id or "").strip()
        if not tid:
            return self._sanitize(
                {
                    "ok": False,
                    "connector": "consensus",
                    "thread_id": thread_id,
                    "error_code": "invalid_thread_id",
                    "error": "thread_id must be non-empty",
                }
            )

        args: Dict[str, Any] = {
            "thread_id": tid,
            "include_trace": bool(include_trace),
        }
        if interaction_id:
            args["interaction_id"] = interaction_id

        raw_res = self._call_tool("get_thread", args)
        if not raw_res.get("ok"):
            return self._sanitize(
                {
                    "ok": False,
                    "connector": "consensus",
                    "thread_id": tid,
                    "transport": raw_res.get("transport"),
                    "status_code": raw_res.get("status_code"),
                    "error_code": raw_res.get("error_code") or "get_thread_failed",
                    "error": raw_res.get("error"),
                }
            )

        text = str(raw_res.get("text") or "").strip()
        thread_obj: Dict[str, Any] = {}
        if text:
            try:
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    thread_obj = parsed
            except Exception:
                thread_obj = {"thread_id": tid, "document": text}

        return self._sanitize(
            {
                "ok": True,
                "connector": "consensus",
                "transport": raw_res.get("transport"),
                "thread_id": str(thread_obj.get("thread_id") or tid),
                "title": thread_obj.get("title"),
                "status": thread_obj.get("status"),
                "url": thread_obj.get("url"),
                "interactions": thread_obj.get("interactions") or [],
                "thread": thread_obj,
            }
        )

    def sync_to_jakebrain(
        self,
        state: Any,
        query: str,
        limit: int = 5,
    ) -> Dict[str, Any]:
        """Ingest peer-reviewed Consensus papers into JakeBrainState (semantic + episodic)."""
        cap = max(1, int(limit))
        search_res = self.search(query=query, limit=cap)
        if not search_res.get("ok"):
            return self._sanitize(
                {
                    "ok": False,
                    "connector": "consensus",
                    "query": query,
                    "ingested_count": 0,
                    "entities_upserted": 0,
                    "episodes_recorded": 0,
                    "entity_ids": [],
                    "episode_ids": [],
                    "error_code": search_res.get("error_code") or "search_failed",
                    "error": search_res.get("error"),
                }
            )

        papers = [p for p in (search_res.get("papers") or []) if not p.get("is_preprint", False)]
        entity_ids: List[int] = []
        episode_ids: List[int] = []
        skipped_duplicate_episodes = 0

        for paper in papers[:cap]:
            key_id = str(paper.get("doi") or paper.get("paper_id") or _sha256_short(str(paper.get("title") or "")))
            provenance_uri = f"consensus.app:{key_id}"
            title = str(paper.get("title") or "(untitled)")
            year = paper.get("year")
            authors = list(paper.get("authors") or [])
            citation_count = int(paper.get("citation_count") or 0)
            url = str(paper.get("url") or "")
            summary = _compact_snippet(str(paper.get("summary") or title), 400)

            attrs = {
                "paper_id": paper.get("paper_id"),
                "title": title,
                "authors": authors,
                "year": year,
                "doi": paper.get("doi"),
                "citation_count": citation_count,
                "journal": paper.get("journal"),
                "sjr_quartile": paper.get("sjr_quartile"),
                "study_type": paper.get("study_type"),
                "consensus_meter": paper.get("consensus_meter"),
                "summary": summary,
                "url": url,
                "query": query,
                "provenance": provenance_uri,
            }
            ent = state.upsert_entity(
                entity_type="consensus_paper",
                name=f"consensus:{key_id}",
                attributes=attrs,
                source=provenance_uri,
                confidence=0.95,
            )
            entity_ids.append(int(ent["id"]))

            if ent.get("action") == "unchanged" and _episode_exists(state, "consensus.paper_ingest", key_id):
                skipped_duplicate_episodes += 1
                continue

            tags = ["consensus", "peer_reviewed"]
            if paper.get("study_type"):
                tags.append(str(paper["study_type"]))
            if paper.get("sjr_quartile"):
                tags.append(str(paper["sjr_quartile"]))

            ep = state.record_episode(
                actor="ConsensusConnector",
                category="consensus.paper_ingest",
                summary=f"Synced Consensus paper: {title} ({year or 'n.d.'})",
                payload={
                    "paper_id": paper.get("paper_id"),
                    "doi": paper.get("doi"),
                    "title": title,
                    "authors": authors,
                    "year": year,
                    "citation_count": citation_count,
                    "url": url,
                    "query": query,
                    "provenance": provenance_uri,
                    "entity_id": int(ent["id"]),
                },
                outcome_score=1.0,
                tags=tags,
            )
            episode_ids.append(int(ep["id"]))

        return self._sanitize(
            {
                "ok": True,
                "connector": "consensus",
                "query": query,
                "provenance": "consensus.app",
                "ingested_count": len(entity_ids),
                "entities_upserted": len(entity_ids),
                "episodes_recorded": len(episode_ids),
                "episodes_skipped_duplicate": skipped_duplicate_episodes,
                "entity_ids": entity_ids,
                "episode_ids": episode_ids,
            }
        )


__all__ = [
    "RecallConnector",
    "ConsensusConnector",
    "parse_consensus_markdown_papers",
]
