#!/usr/bin/env python3
"""agentsroom-ctl v2 — governed AgentsRoom MCP control adapter (AR-RIG-20261116-01).

Canonical unit for the RIG capability registry; installed copy lives at
/Users/rig128gb/.rig/bin/agentsroom-ctl. Stdlib only.

Repairs over the previous wrapper (all four confirmed defects):
  1. `status` validates project identity via `projects_list` + the local status
     API's id->path mapping (`projects_get_current` no longer exists on the server).
  2. Semantic refusals are classified `refused` even when the MCP result carries no
     `isError` flag; `ok` is true only for a validated success payload.
  3. Responses are parsed from BOTH formats the server emits: plain JSON bodies and
     text/event-stream `data:` events (matched by JSON-RPC request id).
  4. Request timeouts are tool-aware (native approval window = 210s for
     agents_spawn/agents_resume/teams_run); a timeout yields state `timeout_unknown`
     and is NEVER auto-retried — non-idempotent calls need explicit reconciliation.

States: ok | refused | invalid_response | transport_error | timeout_unknown.
Exit codes: 0 ok, 1 refused, 2 usage/invalid input, 3 project validation failure
(project_mismatch | project_invalid | path_unverifiable), 4 ownership refusal,
5 transport_error, 6 timeout_unknown.
"""

import argparse
import json
import os
import re
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request

VERSION = "2.0.0"
DEFAULT_READ_TIMEOUT = 45
NATIVE_APPROVAL_TIMEOUT = 210  # seconds; agents_spawn/agents_resume/teams_run window
NATIVE_APPROVAL_TOOLS = {"agents_spawn", "agents_resume", "teams_run"}

EXIT_OK = 0
EXIT_REFUSED = 1
EXIT_USAGE = 2
EXIT_PROJECT = 3
EXIT_OWNERSHIP = 4
EXIT_TRANSPORT = 5
EXIT_TIMEOUT_UNKNOWN = 6

STATE_EXIT = {
    "ok": EXIT_OK,
    "refused": EXIT_REFUSED,
    "invalid_response": EXIT_REFUSED,
    "transport_error": EXIT_TRANSPORT,
    "timeout_unknown": EXIT_TIMEOUT_UNKNOWN,
}

REFUSAL_RE = re.compile(
    r"refused\b|Unknown tool:|does not exist|cannot tell which runs are yours|declined|"
    r"access denied|permission denied|unauthori[sz]ed|forbidden|not authenticated",
    re.IGNORECASE,
)
OWNERSHIP_RE = re.compile(r"cannot tell which runs are yours|without AGENTSROOM_AGENT_ID", re.IGNORECASE)


def redact(text, secrets):
    """Scrub credential values from anything echoed to a caller."""
    out = str(text)
    variants = {value for secret in secrets if secret for value in (
        secret, json.dumps(secret)[1:-1], json.dumps(secret, ensure_ascii=False)[1:-1])}
    for secret in sorted(variants, key=len, reverse=True):
        out = out.replace(secret, "[REDACTED]")
    return out


def redact_output(value, secrets):
    if isinstance(value, str):
        return redact(value, secrets)
    if isinstance(value, dict):
        return {redact(str(k), secrets): redact_output(v, secrets) for k, v in value.items()}
    if isinstance(value, list):
        return [redact_output(v, secrets) for v in value]
    return value


def envelope(state, ok=None, data=None, text=None, error=None, tool=None, calls=None):
    env = {"ok": (state == "ok") if ok is None else ok, "state": state}
    if data is not None:
        env["data"] = data
    if text is not None:
        env["text"] = text
    if error is not None:
        env["error"] = error
    if tool is not None:
        env["tool"] = tool
    if calls is not None:
        env["requests"] = calls
    return env


def parse_mcp_body(body, content_type, request_id):
    """Return the JSON-RPC response dict whose id matches the request, else None.

    Both formats (plain JSON body and text/event-stream `data:` events) require a
    matching JSON-RPC response id — an unrelated notification or a last event
    without the request id is NEVER taken as the response (that maps to
    invalid_response upstream).
    """
    def decode(payload):
        try:
            obj = json.loads(payload)
        except ValueError:
            return None
        if (isinstance(obj, dict) and obj.get("jsonrpc") == "2.0"
                and type(request_id) in (int, str)
                and type(obj.get("id")) is type(request_id)
                and obj["id"] == request_id
                and (("result" in obj) != ("error" in obj))):
            return obj
        return None

    body = body.strip("\ufeff\r\n ")
    if not body:
        return None
    if "text/event-stream" not in content_type and not body.startswith("data:") and "\ndata:" not in "\n" + body:
        return decode(body)
    data_lines = []
    for line in body.splitlines() + [""]:
        if not line:
            obj = decode("\n".join(data_lines)) if data_lines else None
            if obj is not None:
                return obj
            data_lines = []
            continue
        if line.startswith("data:"):
            payload = line[5:]
            data_lines.append(payload[1:] if payload.startswith(" ") else payload)
    return None


def classify_rpc_response(resp, tool):
    """Map a tools/call JSON-RPC response to a structured envelope."""
    if resp is None:
        return envelope("invalid_response", error="unparseable_or_empty_response", tool=tool)
    if "error" in resp:
        error = resp["error"]
        msg = str(error.get("message", error) if isinstance(error, dict) else error)
        state = "refused" if REFUSAL_RE.search(msg) else "invalid_response"
        return envelope(state, error=msg, tool=tool)
    result = resp.get("result")
    if not isinstance(result, dict):
        return envelope("invalid_response", error="result_not_object", tool=tool)
    if result.get("isError") is True:
        return envelope("refused", text=_result_text(result), tool=tool)
    text = _result_text(result)
    parsed = parse_result_json(text)
    data = result.get("structuredContent", parsed if parsed is not None else result)
    for payload in (result, parsed, data):
        if isinstance(payload, dict) and (payload.get("ok") is False
                or payload.get("success") is False or payload.get("error")
                or payload.get("state") in ("refused", "invalid_response", "transport_error", "timeout_unknown")):
            return envelope("refused", data=payload, text=text or None, tool=tool)
    if text and parsed is None and REFUSAL_RE.search(text):
        return envelope("refused", text=text, tool=tool)
    list_key = {"projects_list": "projects", "teams_list": "teams",
                "backlog_list": "tasks", "agents_list_live": "members"}.get(tool)
    if not list_key or not isinstance(data, dict) or not isinstance(data.get(list_key), list):
        return envelope("invalid_response", error="unusable_tool_payload", text=text or None, tool=tool)
    return envelope("ok", data=data, text=text or None, tool=tool)


def _result_text(result):
    content = result.get("content")
    if isinstance(content, list):
        parts = [c["text"] for c in content if isinstance(c, dict)
                 and c.get("type") == "text" and isinstance(c.get("text"), str)]
        return "\n".join(p for p in parts if p)
    return ""


def parse_result_json(result_text):
    """Best-effort parse of a tool result's text payload into structured data."""
    if not result_text:
        return None
    try:
        return json.loads(result_text)
    except ValueError:
        return None


class Adapter:
    def __init__(self, mcp_url, token, local_api_url, project_id, project_path, local_api_token=""):
        self.base_url = mcp_url.split("?")[0].rstrip("/")
        self.token = token
        self.local_api_url = local_api_url.rstrip("/")
        self.local_api_token = local_api_token
        self.project_id = project_id
        self.project_path = project_path
        self.session_id = None
        self.request_log = []  # (method, tool name) for drift assertions
        self._next_id = 0

    # -- transport ---------------------------------------------------------
    def _headers(self, with_session=True):
        headers = {
            "Authorization": "Bearer " + self.token,
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if with_session and self.session_id:
            headers["Mcp-Session-Id"] = self.session_id
        return headers

    def _url(self):
        q = urllib.parse.urlencode({
            "AR_PROJECT_ID": self.project_id,
            "AR_PROJECT_PATH": self.project_path,
        })
        return self.base_url + "?" + q

    def _post_rpc(self, method, params, timeout, expect_session=False):
        self._next_id += 1
        rid = self._next_id
        body = json.dumps({"jsonrpc": "2.0", "id": rid, "method": method, "params": params}).encode()
        req = urllib.request.Request(self._url(), data=body, headers=self._headers())
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if expect_session:
                    sid = resp.headers.get("Mcp-Session-Id") or resp.headers.get("mcp-session-id")
                    if sid:
                        self.session_id = sid
                raw = resp.read().decode("utf-8", "replace")
                ctype = resp.headers.get("Content-Type", "")
        except socket.timeout as exc:
            return envelope("timeout_unknown", error=redact(f"timeout after {timeout}s: {exc}", [self.token]), tool=method)
        except urllib.error.HTTPError as exc:
            return envelope("transport_error", error=redact(f"HTTP {exc.code}: {exc.reason}", [self.token]), tool=method)
        except (urllib.error.URLError, OSError) as exc:
            reason = getattr(exc, "reason", exc)
            if isinstance(reason, (socket.timeout, TimeoutError)):
                return envelope("timeout_unknown", error=redact(f"timeout after {timeout}s", [self.token]), tool=method)
            return envelope("transport_error", error=redact(f"{type(exc).__name__}: {reason}", [self.token]), tool=method)
        resp_obj = parse_mcp_body(raw, ctype, rid)
        return resp_obj

    def initialize(self):
        self.request_log.append(("initialize", None))
        out = self._post_rpc(
            "initialize",
            {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "agentsroom-ctl", "version": VERSION}},
            timeout=15,
            expect_session=True,
        )
        if isinstance(out, dict) and "state" in out:
            return out
        if isinstance(out, dict) and "error" in out:
            return classify_rpc_response(out, "initialize")
        if isinstance(out, dict) and isinstance(out.get("result"), dict):
            return out
        return envelope("invalid_response", error="initialize_unparseable")

    def call_tool(self, tool, arguments=None):
        """One tools/call with tool-aware budget; classifies every outcome."""
        timeout = NATIVE_APPROVAL_TIMEOUT if tool in NATIVE_APPROVAL_TOOLS else DEFAULT_READ_TIMEOUT
        init = self.initialize()
        if isinstance(init, dict) and init.get("state"):
            init["tool"] = tool
            return init
        self.request_log.append(("tools/call", tool))
        raw = self._post_rpc("tools/call", {"name": tool, "arguments": arguments or {}}, timeout=timeout)
        if isinstance(raw, dict) and raw.get("state") in ("transport_error", "timeout_unknown"):
            raw["tool"] = tool
            return raw
        return classify_rpc_response(raw if isinstance(raw, dict) else None, tool)

    def local_projects(self):
        """Authoritative local id->path map from the desktop's status API."""
        self.request_log.append(("GET", "/v1/projects"))
        if not self.local_api_token:
            return envelope("transport_error", error="no local status API credential configured")
        req = urllib.request.Request(self.local_api_url + "/v1/projects",
                                     headers={"Authorization": "Bearer " + self.local_api_token})
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8", "replace"))
                if not isinstance(data, dict) or not isinstance(data.get("projects"), list):
                    return envelope("invalid_response", error="local_projects_not_list")
                return envelope("ok", data=data)
        except socket.timeout:
            return envelope("timeout_unknown", error="local status API timeout")
        except (urllib.error.URLError, OSError, ValueError) as exc:
            return envelope("transport_error", error=redact(f"local status API: {exc}", [self.token, self.local_api_token]))


def _resolve_targets(args):
    project_id = args.project_id or os.environ.get("AR_PROJECT_ID", "")
    project_path = args.project_path or os.environ.get("AR_PROJECT_PATH", "")
    return project_id, project_path


def validate_project(adapter, project_id, project_path):
    """Validate the id+path pair against native truth. Returns (envelope|None, exit_code).

    None envelope + EXIT_OK means validated; the caller builds its own receipt.
    Never falls back to any default project.
    """
    mcp = adapter.call_tool("projects_list", {})
    if mcp["state"] != "ok":
        mcp["reason"] = "projects_list_unavailable"
        return mcp, STATE_EXIT[mcp["state"]]
    data = parse_result_json(mcp.get("text"))
    if data is None:
        data = mcp.get("data", {}).get("structuredContent", mcp.get("data", {}))
    entries = []
    if isinstance(data, dict):
        entries = data.get("projects") or []
    match = next((p for p in entries if isinstance(p, dict) and p.get("id") == project_id), None)
    if match is None:
        return envelope("refused", error=f"project_invalid: no project with id {project_id!r} in projects_list", tool="projects_list"), EXIT_PROJECT
    local = adapter.local_projects()
    if local["state"] != "ok":
        local["reason"] = "path_unverifiable"
        return local, EXIT_PROJECT
    recorded = next((p.get("path") for p in (local["data"] or {}).get("projects", [])
                     if isinstance(p, dict) and p.get("id") == project_id), None)
    if not isinstance(recorded, str) or not recorded:
        return envelope("refused", error=f"path_unverifiable: no local path record for {project_id}", tool="/v1/projects"), EXIT_PROJECT
    if os.path.realpath(project_path) != os.path.realpath(recorded):
        return envelope("refused", error=f"project_mismatch: id {project_id} is bound to {recorded}, not {project_path}", tool="/v1/projects"), EXIT_PROJECT
    adapter.validated_project = match
    return None, EXIT_OK


def cmd_status(args, out):
    project_id, project_path = _resolve_targets(args)
    if not project_id or not project_path:
        out(envelope("invalid_response", error="usage: --project-id and --project-path are both required (or AR_PROJECT_ID / AR_PROJECT_PATH); no default project exists"))
        return EXIT_USAGE
    adapter = Adapter(args.mcp_url, args.token, args.local_api_url, project_id, project_path,
                      getattr(args, "local_api_token", ""))
    failure, code = validate_project(adapter, project_id, project_path)
    if failure is not None:
        out(failure)
        return code
    match = adapter.validated_project
    out(envelope("ok", data={
        "project": {"id": project_id, "name": (match or {}).get("name"), "path": project_path},
        "identity_source": ["mcp:projects_list", "local_api:/v1/projects"],
    }, tool="projects_list"))
    return EXIT_OK


def cmd_passthrough(tool, args, out):
    project_id, project_path = _resolve_targets(args)
    adapter = Adapter(args.mcp_url, args.token, args.local_api_url, project_id, project_path,
                      getattr(args, "local_api_token", ""))
    if tool != "projects_list" or project_id or project_path:
        if not project_id or not project_path:
            out(envelope("invalid_response", error="usage: --project-id and --project-path are both required for project-scoped reads"))
            return EXIT_USAGE
        failure, code = validate_project(adapter, project_id, project_path)
        if failure is not None:
            out(failure)
            return code
    env = adapter.call_tool(tool, {})
    if env["state"] == "ok":
        parsed = parse_result_json(env.get("text"))
        if parsed is not None:
            env["data"] = parsed
    out(env)
    return STATE_EXIT[env["state"]]


def build_parser():
    parser = argparse.ArgumentParser(prog="agentsroom-ctl", description="Governed AgentsRoom MCP control adapter")
    parser.add_argument("command", choices=["status", "projects", "teams", "backlog", "live"])
    parser.add_argument("--project-id", default="")
    parser.add_argument("--project-path", default="")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--mcp-url", default="")
    parser.add_argument("--local-api-url", default="")
    parser.add_argument("--mcp-token", default="")
    return parser


def _default_mcp_url():
    try:
        cfg = json.load(open(os.path.expanduser("~/.agentsroom/assistant/.mcp.json")))
        return cfg["mcpServers"]["AgentsRoom-MCP"]["url"]
    except (OSError, KeyError, ValueError):
        return ""


def _default_local_api_url():
    return _default_local_api_config().get("url", "").rstrip("/")


def _default_local_api_config():
    try:
        with open(os.path.expanduser("~/.agentsroom/local-api.json")) as source:
            cfg = json.load(source)
        return {key: cfg.get(key, "") if isinstance(cfg.get(key), str) else ""
                for key in ("url", "token")}
    except (OSError, ValueError):
        return {}


def _resolve_token(flag_value):
    if flag_value:
        return flag_value
    env = os.environ.get("AGENTSROOM_MCP_SESSION", "")
    if env:
        return env
    try:
        return open(os.path.expanduser("~/.agentsroom/mcp-host/machine-session")).read().strip()
    except OSError:
        return ""


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    args.mcp_url = args.mcp_url or _default_mcp_url()
    local_config = _default_local_api_config()
    args.local_api_url = args.local_api_url or local_config.get("url", "").rstrip("/")
    args.local_api_token = local_config.get("token", "")
    args.token = _resolve_token(args.mcp_token)

    def out(env):
        env = redact_output(env, [args.token, args.mcp_token, args.local_api_token])
        if args.json:
            print(json.dumps(env, indent=2))
        else:
            print(json.dumps(env))

    if not args.mcp_url:
        out(envelope("transport_error", error="no MCP endpoint configured (~/.agentsroom/assistant/.mcp.json)"))
        return EXIT_TRANSPORT
    if not args.token:
        out(envelope("invalid_response", error="usage: no MCP credential (AGENTSROOM_MCP_SESSION or ~/.agentsroom/mcp-host/machine-session); token value never printed"))
        return EXIT_USAGE

    if args.command == "status":
        return cmd_status(args, out)
    tool = {"projects": "projects_list", "teams": "teams_list", "backlog": "backlog_list", "live": "agents_list_live"}[args.command]
    return cmd_passthrough(tool, args, out)


if __name__ == "__main__":
    sys.exit(main())
