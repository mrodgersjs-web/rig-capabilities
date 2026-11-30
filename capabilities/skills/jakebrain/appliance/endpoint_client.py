#!/usr/bin/env python3
"""JakeBrain v30 Failover Client SDK & CLI (`appliance/endpoint_client.py`).

Automatic failover order:
  1. JAKEBRAIN_ENDPOINT_URL env var (if set)
  2. Dedicated Primary Appliance on rig48gb LAN:       http://192.168.68.62:18890
  3. rig48gb Tailscale:                                http://100.76.209.22:18890
  4. Hot-Standby on rig36gb:                           http://192.168.68.52:18890
  5. Local Cockpit fallback:                           http://127.0.0.1:18890
  6. Direct in-process JakeBrainRuntime / BrainOrgansEngine fallback (if no server listens)

Python 3.9+ stdlib only.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

THIS_FILE = Path(__file__).resolve()
APPLIANCE_DIR = THIS_FILE.parent
SKILL_ROOT = APPLIANCE_DIR.parent

if str(SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT))

DEFAULT_ENDPOINTS: List[str] = [
    "http://192.168.68.62:18890",   # rig48gb LAN primary
    "http://100.76.209.22:18890",   # rig48gb Tailscale
    "http://192.168.68.52:18890",   # rig36gb hot-standby
    "http://127.0.0.1:18890",       # local cockpit fallback
]


def resolve_endpoint_cascade(explicit_endpoints: Optional[List[str]] = None) -> List[str]:
    """Return ordered, deduplicated candidate base URLs."""
    raw: List[str] = []
    if explicit_endpoints is not None:
        raw.extend(explicit_endpoints)
    else:
        env_url = os.environ.get("JAKEBRAIN_ENDPOINT_URL", "").strip()
        if env_url:
            raw.append(env_url)
        raw.extend(DEFAULT_ENDPOINTS)

    seen = set()
    ordered: List[str] = []
    for url in raw:
        cleaned = str(url).strip().rstrip("/")
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            ordered.append(cleaned)
    return ordered


class JakeBrainClient:
    """HTTP client with automatic multi-node failover + in-process fallback."""

    def __init__(
        self,
        endpoints: Optional[List[str]] = None,
        api_key: Optional[str] = None,
        timeout: float = 15.0,
        connect_timeout: float = 1.5,
        allow_inprocess_fallback: bool = True,
        data_dir: Optional[str | Path] = None,
    ) -> None:
        self.endpoints = resolve_endpoint_cascade(endpoints)
        self.api_key = api_key if api_key is not None else os.environ.get("JAKEBRAIN_API_KEY", "").strip()
        self.timeout = float(timeout)
        self.connect_timeout = float(connect_timeout)
        self.allow_inprocess_fallback = bool(allow_inprocess_fallback)
        self.data_dir = data_dir

        self.active_endpoint: Optional[str] = None
        self.last_endpoint_used: Optional[str] = None
        self.failover_trace: List[Dict[str, Any]] = []
        self._inprocess_runtime: Any = None

    def _headers(self) -> Dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "jakebrain-endpoint-client/30.1.0",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _ordered_candidates(self) -> List[str]:
        if self.active_endpoint and self.active_endpoint in self.endpoints:
            rest = [ep for ep in self.endpoints if ep != self.active_endpoint]
            return [self.active_endpoint] + rest
        return list(self.endpoints)

    def _http_call(
        self,
        base_url: str,
        method: str,
        path: str,
        payload: Optional[Dict[str, Any]] = None,
        timeout: Optional[float] = None,
    ) -> Dict[str, Any]:
        url = f"{base_url}{path}"
        data_bytes: Optional[bytes] = None
        if payload is not None:
            data_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(url, data=data_bytes, headers=self._headers(), method=method.upper())
        eff_timeout = timeout if timeout is not None else self.timeout
        with urllib.request.urlopen(req, timeout=eff_timeout) as resp:
            raw = resp.read().decode("utf-8")
            parsed = json.loads(raw) if raw.strip() else {}
            if not isinstance(parsed, dict):
                parsed = {"result": parsed}
            return parsed

    def _get_inprocess_runtime(self) -> Any:
        if self._inprocess_runtime is None:
            from appliance.jakebrain_server import JakeBrainRuntime  # type: ignore

            self._inprocess_runtime = JakeBrainRuntime(
                data_dir=self.data_dir,
                enable_background_pulse=False,
            )
        return self._inprocess_runtime

    def _call_inprocess(self, method: str, path: str, payload: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        rt = self._get_inprocess_runtime()
        body = payload or {}
        if method == "GET" and path == "/v1/models":
            res = rt.get_models()
        elif method == "GET" and path == "/v1/brain/health":
            res = rt.get_health()
        elif method == "GET" and path == "/v1/brain/organs":
            res = rt.get_organs()
        elif method == "POST" and path == "/v1/chat/completions":
            res, _ = rt.run_chat_completions(body)
        elif method == "POST" and path == "/v1/embeddings":
            res = rt.run_embeddings(body)
        elif method == "POST" and path == "/v1/brain/decide":
            res, _ = rt.run_decide(body)
        elif method == "POST" and path == "/v1/brain/exemplars/search":
            res = rt.run_exemplars_search(body)
        elif method == "POST" and path == "/v1/brain/exemplars/add":
            res = rt.run_exemplars_add(body)
        elif method == "POST" and path == "/v1/brain/exemplars/batch":
            if hasattr(rt, "run_exemplars_batch"):
                res = rt.run_exemplars_batch(body)
            else:
                items = body.get("items") or []
                inserted = 0
                errors = 0
                for item in items:
                    try:
                        rt.run_exemplars_add(item)
                        inserted += 1
                    except Exception:
                        errors += 1
                res = {"ok": errors == 0, "inserted": inserted, "skipped_duplicates": 0, "errors": errors}
        elif method == "POST" and path == "/v1/brain/council":
            if hasattr(rt, "run_council"):
                res = rt.run_council(body)
            else:
                res, _ = rt.run_decide({"question": body.get("question", ""), "level": "L4"})
        elif method == "GET" and path == "/v1/brain/cluster":
            if hasattr(rt, "get_cluster"):
                res = rt.get_cluster()
            else:
                res = {"ok": True, "mode": "in-process", "health": rt.get_health()}
        elif method == "POST" and path == "/v1/brain/ingest":
            res = rt.run_ingest(body)
        elif method == "POST" and path == "/v1/brain/pulse":
            res = rt.run_pulse(duties=body.get("duties"), options=body.get("options"))
        elif method == "POST" and path == "/v1/brain/qnap-sync":
            res = rt.run_qnap_sync(body)
        else:
            raise ValueError(f"Unsupported in-process path: {method} {path}")

        self.last_endpoint_used = "in-process"
        if isinstance(res, dict):
            out = dict(res)
            out["_client_meta"] = {
                "endpoint": "in-process",
                "failover_used": True,
                "failover_trace": list(self.failover_trace),
            }
            return out
        return {"result": res, "_client_meta": {"endpoint": "in-process", "failover_used": True}}

    def request(
        self,
        method: str,
        path: str,
        payload: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        self.failover_trace = []
        candidates = self._ordered_candidates()
        last_error: Optional[Exception] = None

        for idx, base_url in enumerate(candidates):
            t0 = time.monotonic()
            # Use shorter timeout when probing failover nodes before active_endpoint is locked
            per_call_timeout = self.timeout if base_url == self.active_endpoint else min(self.timeout, max(self.connect_timeout, 2.0))
            if path in (
                "/v1/chat/completions",
                "/v1/brain/decide",
                "/v1/brain/council",
                "/v1/brain/exemplars/batch",
                "/v1/brain/pulse",
                "/v1/brain/qnap-sync",
            ):
                per_call_timeout = self.timeout
            try:
                res = self._http_call(base_url, method, path, payload=payload, timeout=per_call_timeout)
                latency_ms = round((time.monotonic() - t0) * 1000.0, 2)
                self.failover_trace.append(
                    {"endpoint": base_url, "ok": True, "latency_ms": latency_ms, "error": None}
                )
                self.active_endpoint = base_url
                self.last_endpoint_used = base_url
                if isinstance(res, dict):
                    out = dict(res)
                    out["_client_meta"] = {
                        "endpoint": base_url,
                        "failover_used": idx > 0,
                        "failover_trace": list(self.failover_trace),
                    }
                    return out
                return res
            except urllib.error.HTTPError as exc:
                latency_ms = round((time.monotonic() - t0) * 1000.0, 2)
                body_err = ""
                try:
                    body_err = exc.read().decode("utf-8", errors="ignore")
                except Exception:
                    pass
                # 4xx client/auth errors should not silently cascade unless 404/408/429
                self.failover_trace.append(
                    {
                        "endpoint": base_url,
                        "ok": False,
                        "http_status": int(exc.code),
                        "latency_ms": latency_ms,
                        "error": f"HTTP {exc.code}: {body_err[:200]}",
                    }
                )
                if 400 <= int(exc.code) < 500 and int(exc.code) not in (408, 429):
                    raise RuntimeError(f"JakeBrain HTTP {exc.code} at {base_url}{path}: {body_err}") from exc
                last_error = exc
                if self.active_endpoint == base_url:
                    self.active_endpoint = None
            except Exception as exc:
                latency_ms = round((time.monotonic() - t0) * 1000.0, 2)
                self.failover_trace.append(
                    {"endpoint": base_url, "ok": False, "latency_ms": latency_ms, "error": str(exc)}
                )
                last_error = exc
                if self.active_endpoint == base_url:
                    self.active_endpoint = None

        if self.allow_inprocess_fallback:
            t0 = time.monotonic()
            res = self._call_inprocess(method, path, payload)
            self.failover_trace.append(
                {
                    "endpoint": "in-process",
                    "ok": True,
                    "latency_ms": round((time.monotonic() - t0) * 1000.0, 2),
                    "error": None,
                }
            )
            if isinstance(res, dict) and "_client_meta" in res:
                res["_client_meta"]["failover_trace"] = list(self.failover_trace)
            return res

        raise ConnectionError(
            f"All JakeBrain endpoints failed ({len(candidates)} tried). Last error: {last_error}"
        )

    # ------------------------------------------------------------------
    # High-Level API Methods
    # ------------------------------------------------------------------

    def models(self) -> Dict[str, Any]:
        return self.request("GET", "/v1/models")

    def health(self) -> Dict[str, Any]:
        return self.request("GET", "/v1/brain/health")

    def organs(self) -> Dict[str, Any]:
        return self.request("GET", "/v1/brain/organs")

    def chat(
        self,
        messages: List[Dict[str, Any]],
        model: str = "jakebrain-v30-auto",
        max_tokens: int = 1024,
        temperature: float = 0.2,
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "model": model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": False,
        }
        if context:
            payload["context"] = context
        return self.request("POST", "/v1/chat/completions", payload)

    def ask(
        self,
        prompt: str,
        model: str = "jakebrain-v30-auto",
        max_tokens: int = 1024,
        temperature: float = 0.2,
        system: Optional[str] = None,
    ) -> Dict[str, Any]:
        messages: List[Dict[str, Any]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        return self.chat(messages, model=model, max_tokens=max_tokens, temperature=temperature)

    def embeddings(self, input_text: str | List[str], model: str = "text-embedding-nomic-embed-text-v1.5") -> Dict[str, Any]:
        return self.request("POST", "/v1/embeddings", {"input": input_text, "model": model})

    def decide(
        self,
        question: str,
        options: Optional[List[str]] = None,
        level: str = "auto",
        domain: Optional[str] = None,
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "question": question,
            "options": options or [],
            "level": level,
        }
        if domain:
            payload["domain"] = domain
        return self.request("POST", "/v1/brain/decide", payload)

    def search_exemplars(
        self,
        query: str,
        domain: Optional[str] = None,
        top_k: int = 4,
    ) -> Dict[str, Any]:
        return self.request(
            "POST",
            "/v1/brain/exemplars/search",
            {"query": query, "domain": domain, "top_k": int(top_k)},
        )

    def add_exemplar(
        self,
        domain: str,
        situation: str,
        reasoning_level: str,
        gold_response: str,
        anti_pattern: str = "",
        outcome_score: float = 0.95,
        citations: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        return self.request(
            "POST",
            "/v1/brain/exemplars/add",
            {
                "domain": domain,
                "situation": situation,
                "reasoning_level": reasoning_level,
                "gold_response": gold_response,
                "anti_pattern": anti_pattern,
                "outcome_score": outcome_score,
                "citations": citations,
            },
        )

    def ingest(self, url_or_text: str, source_type: str = "auto") -> Dict[str, Any]:
        return self.request(
            "POST",
            "/v1/brain/ingest",
            {"url_or_text": url_or_text, "source_type": source_type},
        )

    def pulse(
        self,
        duties: Optional[List[str]] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        return self.request("POST", "/v1/brain/pulse", {"duties": duties, "options": options or {}})

    def qnap_sync(self, allow_ssh: bool = False) -> Dict[str, Any]:
        return self.request("POST", "/v1/brain/qnap-sync", {"allow_ssh": bool(allow_ssh)})

    def council(
        self,
        question: str,
        *,
        seats: Optional[List[str]] = None,
        mode: str = "full",
        allow_live_llm: bool = True,
        record_exemplar: bool = False,
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "question": question,
            "mode": mode,
            "allow_live_llm": bool(allow_live_llm),
            "record_exemplar": bool(record_exemplar),
        }
        if seats is not None:
            payload["seats"] = list(seats)
        return self.request("POST", "/v1/brain/council", payload)

    def cluster(self) -> Dict[str, Any]:
        return self.request("GET", "/v1/brain/cluster")

    def exemplars_batch(
        self,
        items: List[Dict[str, Any]],
        *,
        embed: bool = True,
    ) -> Dict[str, Any]:
        return self.request(
            "POST",
            "/v1/brain/exemplars/batch",
            {"items": list(items), "embed": bool(embed)},
        )


def _build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")
    common.add_argument("--endpoint", default=None, help="Explicit endpoint URL (prepended to cascade)")
    common.add_argument("--timeout", type=float, default=15.0, help="HTTP request timeout in seconds")
    common.add_argument(
        "--no-inprocess",
        action="store_true",
        help="Disable direct in-process fallback when all HTTP endpoints are unreachable",
    )

    parser = argparse.ArgumentParser(
        prog="endpoint_client.py",
        description="JakeBrain v30 Appliance Failover CLI",
        parents=[common],
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("health", parents=[common], help="Check live hardware and cognitive health")
    sub.add_parser("organs", parents=[common], help="Inspect 12 organs, 5 reasoning levels, and 12 duties")

    p_ask = sub.add_parser("ask", parents=[common], help="Ask JakeBrain via /v1/chat/completions")
    p_ask.add_argument("prompt", help="Prompt text")
    p_ask.add_argument("--model", default="jakebrain-v30-auto", help="Model ID (default: jakebrain-v30-auto)")
    p_ask.add_argument("--max-tokens", type=int, default=1024)
    p_ask.add_argument("--temperature", type=float, default=0.2)

    p_dec = sub.add_parser("decide", parents=[common], help="Structured decision via /v1/brain/decide")
    p_dec.add_argument("question", help="Decision question")
    p_dec.add_argument("--options", default="", help="Comma-separated options")
    p_dec.add_argument("--level", default="auto", help="auto|L0|L1|L2|L3|L4")
    p_dec.add_argument("--domain", default=None, help="Optional domain tag")

    p_ing = sub.add_parser("ingest", parents=[common], help="Ingest URL or text via /v1/brain/ingest")
    p_ing.add_argument("url_or_text", help="URL or raw text to ingest")
    p_ing.add_argument("--source-type", default="auto", help="auto|url|rss|html|text")

    p_pul = sub.add_parser("pulse", parents=[common], help="Trigger autonomic duties via /v1/brain/pulse")
    p_pul.add_argument("--duties", default="", help="Comma-separated subset of duty IDs (default: all 12)")

    p_ex = sub.add_parser("exemplars", parents=[common], help="Search Exemplar Cortex")
    p_ex.add_argument("query", help="Search query")
    p_ex.add_argument("--domain", default=None)
    p_ex.add_argument("--top-k", type=int, default=4)

    p_qnap = sub.add_parser("qnap-sync", parents=[common], help="Trigger QNAP cold vault snapshot sync")
    p_qnap.add_argument("--allow-ssh", action="store_true", help="Allow SSH rsync to QNAP (default: false)")

    p_coun = sub.add_parser("council", parents=[common], help="Run multi-seat Council deliberation via /v1/brain/council")
    p_coun.add_argument("question", help="Deliberation question")
    p_coun.add_argument("--seats", default="", help="Optional comma-separated seat IDs")
    p_coun.add_argument("--mode", default="full", help="full|fast|roast|hybrid")
    p_coun.add_argument("--no-live-llm", action="store_true", help="Disable live LLM seat calls")
    p_coun.add_argument("--record-exemplar", action="store_true", help="Record council verdict as exemplar")

    sub.add_parser("cluster", parents=[common], help="Inspect multi-node cluster status via /v1/brain/cluster")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    endpoints: Optional[List[str]] = None
    if args.endpoint:
        endpoints = [args.endpoint] + resolve_endpoint_cascade()

    client = JakeBrainClient(
        endpoints=endpoints,
        timeout=args.timeout,
        allow_inprocess_fallback=not args.no_inprocess,
    )

    try:
        if args.command == "health":
            res = client.health()
        elif args.command == "organs":
            res = client.organs()
        elif args.command == "ask":
            res = client.ask(
                args.prompt,
                model=args.model,
                max_tokens=args.max_tokens,
                temperature=args.temperature,
            )
        elif args.command == "decide":
            opts = [o.strip() for o in args.options.split(",") if o.strip()] if args.options else []
            res = client.decide(args.question, options=opts, level=args.level, domain=args.domain)
        elif args.command == "ingest":
            res = client.ingest(args.url_or_text, source_type=args.source_type)
        elif args.command == "pulse":
            duties = [d.strip() for d in args.duties.split(",") if d.strip()] if args.duties else None
            res = client.pulse(duties=duties)
        elif args.command == "exemplars":
            res = client.search_exemplars(args.query, domain=args.domain, top_k=args.top_k)
        elif args.command == "qnap-sync":
            res = client.qnap_sync(allow_ssh=args.allow_ssh)
        elif args.command == "council":
            seat_list = [s.strip() for s in args.seats.split(",") if s.strip()] if args.seats else None
            res = client.council(
                args.question,
                seats=seat_list,
                mode=args.mode,
                allow_live_llm=not args.no_live_llm,
                record_exemplar=bool(args.record_exemplar),
            )
        elif args.command == "cluster":
            res = client.cluster()
        else:
            parser.error(f"Unknown command: {args.command}")
            return 2
    except Exception as exc:
        err = {"ok": False, "error": str(exc), "failover_trace": client.failover_trace}
        print(json.dumps(err, indent=2), file=sys.stderr)
        return 1

    if args.as_json:
        print(json.dumps(res, indent=2, ensure_ascii=False, default=str))
    else:
        ep = client.last_endpoint_used or "unknown"
        if args.command == "ask":
            choices = res.get("choices") or []
            content = choices[0]["message"]["content"] if choices else json.dumps(res)
            meta = res.get("jakebrain_meta") or {}
            print(f"[{ep} | {meta.get('reasoning_level', '?')} | {meta.get('latency_ms', '?')}ms]\n{content}")
        elif args.command == "decide":
            print(
                f"[{ep} | {res.get('reasoning_level', '?')} | {res.get('latency_ms', '?')}ms]\n"
                f"Recommendation: {res.get('recommendation', '')}\n"
                f"Dissent: {res.get('dissent', '')}"
            )
        else:
            print(json.dumps(res, indent=2, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
