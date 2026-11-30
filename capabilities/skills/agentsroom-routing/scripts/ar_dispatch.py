#!/usr/bin/env python3
"""ar-dispatch: file AgentsRoom backlog tickets for RIG coding/heavy-build jobs.
Exit codes: 0 ok · 1 usage · 2 unreachable/config · 3 refused/surface-empty · 4 not-found."""
import argparse, hashlib, json, os, sys, time, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ar_mcp

TYPES = {"feature","bug","refactor","chore","docs","style","perf","test","security"}
TRAILER = "[agentsroom-routing] filed via ar-dispatch from {src}; not Mike approval; outward actions stay Gate-D."

def home(): return os.environ.get("AR_ROUTING_HOME", "/Users/rig128gb/.rig/agentsroom-routing")
def emit(obj, code):
    obj["ok"] = code == 0
    if code: obj.setdefault("ticket_ref", None)
    print(json.dumps(obj, separators=(",", ":")))
    _receipt(obj, code); sys.exit(code)
def _receipt(obj, code):
    try:
        os.makedirs(os.path.join(home(), "state"), exist_ok=True)
        with open(os.path.join(home(), "state", "receipts.jsonl"), "a") as f:
            f.write(json.dumps({"ts": int(time.time()), "source": obj.get("source"),
                                "project_key": obj.get("project_key"),
                                "ticket_ref": obj.get("ticket_ref"),
                                "title_hash": obj.get("title_hash"), "exit_code": code}) + "\n")
    except OSError:
        pass

def _read_api_get(path):
    f = os.environ.get("AR_API_PORT_FILE", "~/.agentsroom/local-api.json")
    try:
        d = json.load(open(os.path.expanduser(f)))
        req = urllib.request.Request(d["url"].rstrip("/") + path,
                                     headers={"Authorization": "Bearer " + d["token"]})
        return json.loads(urllib.request.urlopen(req, timeout=8).read().decode())
    except Exception:
        return None

def cmd_route(a):
    th = hashlib.sha256(a.title.encode()).hexdigest()[:12]
    base = {"source": a.source, "title_hash": th}
    try:
        routes = json.load(open(os.path.join(home(), "routes.json")))
    except Exception:
        emit(dict(base, error_code="config-unreadable", message="routes.json"), 2)
    row = {r["source"]: r for r in routes["routes"]}.get(a.source)
    if not row or a.project_key and a.project_key not in routes["mappings"]:
        emit(dict(base, error_code="unknown-source", message=a.source), 4)
    key = a.project_key or row["default_project_key"]
    mapping = routes["mappings"][key]
    live = _read_api_get("/v1/projects")
    if live is None:
        emit(dict(base, project_key=key, error_code="unreachable-read-api", message="GET /v1/projects"), 2)
    proj = next((p for p in live["projects"] if p["path"] == mapping["project_path"]), None)
    if not proj:
        emit(dict(base, project_key=key, error_code="project-not-mapped", message=mapping["project_path"]), 4)
    try:
        body = open(os.path.expanduser(a.detail_file)).read()
    except OSError:
        emit(dict(base, project_key=key, error_code="usage", message="detail-file"), 1)
    desc = body.rstrip("\n") + "\n\n" + TRAILER.format(src=a.source)
    args = {"title": a.title, "description": desc, "ticketType": a.type,
            "tags": ["agentsroom-routing", "source:" + a.source], "author": "ar-dispatch"}
    try:
        tok_port = None
        sf = os.environ.get("MCP_STATE_FILE", "~/.agentsroom/mcp-host/state.json")
        port = int(os.environ.get("AR_MCP_PORT") or json.load(open(os.path.expanduser(sf)))["port"])
        cli = ar_mcp.McpClient(port, os.environ.get("AR_TOKEN_FILE", "~/.agentsroom/mcp-host/machine-session"))
        res = cli.call_tool("backlog_create", args, proj["id"], mapping["project_path"])
    except (ar_mcp.Unreachable,) as e:
        emit(dict(base, project_key=key, error_code="unreachable", message=str(e)[:140]), 2)
    except (ar_mcp.Refused, ar_mcp.EmptySurface) as e:
        emit(dict(base, project_key=key, error_code="refused", message=str(e)[:140]), 3)
    ref = None
    try:
        payload = json.loads(res["content"][0]["text"])
        ref = payload.get("ref") or payload.get("id")
    except Exception:
        ref = json.dumps(res)[:80]
    emit(dict(base, project_key=key, ticket_ref=ref), 0)

def cmd_status(_a):
    out = []
    p = os.path.join(home(), "state", "receipts.jsonl")
    try:
        out = [json.loads(l) for l in open(p)][-20:]
    except OSError:
        pass
    info = {"receipts": out}
    v = _read_api_get("/v1")
    if v: info["agentsroom"] = {"app_version": v.get("appVersion")}
    print(json.dumps(info)); sys.exit(0)

def main(argv=None):
    ap = argparse.ArgumentParser(prog="ar_dispatch.py", exit_on_error=False)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("route")
    r.add_argument("--source", required=True)
    r.add_argument("--title", required=True)
    r.add_argument("--detail-file", required=True, dest="detail_file")
    r.add_argument("--repo", default="")
    r.add_argument("--project-key", dest="project_key", default="")
    r.add_argument("--type", default="feature")
    sub.add_parser("status")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        print(json.dumps({"ok": False, "error_code": "usage"})); sys.exit(1)
    except Exception:
        print(json.dumps({"ok": False, "error_code": "usage"})); sys.exit(1)
    if a.cmd == "route" and a.type not in TYPES:
        print(json.dumps({"ok": False, "error_code": "usage", "message": "bad --type"})); sys.exit(1)
    if a.cmd == "route":
        # pre-resolve title hash context even on early emits
        a.title_hash = None
        return cmd_route(a)
    return cmd_status(a)

if __name__ == "__main__":
    main(sys.argv[1:])
