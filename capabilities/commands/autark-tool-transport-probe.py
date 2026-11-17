#!/usr/bin/env python3
"""Synthetic-only Autark Chat Completions tool-stream compatibility diagnostic."""

import argparse
import datetime
import hashlib
import json
import math
import re
import signal
import struct
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from contextlib import contextmanager
from pathlib import Path

SYNTHETIC_TOOL = "app__synthetic-memory__memory_search_knowledge"
SYNTHETIC_WRAPPER = "tools__call"
SYNTHETIC_QUERY = "AR_RIG_SYNTHETIC_QUERY_001"
EXPECTED_ARGS = {"query": SYNTHETIC_QUERY, "limit": 3}
DIRECT_SCHEMA = {"additionalProperties": False, "properties": {
    "limit": {"maximum": 10, "minimum": 1, "type": "integer"},
    "query": {"maxLength": 2000, "minLength": 1, "type": "string"}},
    "required": ["query"], "type": "object"}
WRAPPER_SCHEMA = {"type": "object", "properties": {
    "name": {"type": "string", "minLength": 1, "maxLength": 120}, "args": {"type": "object"},
    "company": {"type": "string", "minLength": 1, "maxLength": 120,
                "description": "Another company on this PC (companies.list)."}}, "required": ["name"], "additionalProperties": False}
APP = Path("/Applications/Autark.app/Contents/Resources/app.asar")
MIRROR = Path.home() / ".rig/autark-model-mirror"
ROUTES = {"aside-chatgpt-pool": "openai-codex/gpt-6.1-sol",
          "aside-mimo": "mimo-v2.6-pro"}


@contextmanager
def isolated_candidate(path, payload, route_id):
    program = r"""const fs=require('fs'),http=require('http'),vm=require('vm'),{Readable}=require('stream');
const input=JSON.parse(fs.readFileSync(0,'utf8'));
const actual=JSON.parse(fs.readFileSync(input.config,'utf8'));
const route=actual.routes[input.route];
if(!['127.0.0.1','localhost'].includes(new URL(route.baseUrl).hostname))throw Error('Non-loopback upstream refused');
const config={port:0,routes:{[input.route]:route}};let server;
const sandbox={__dirname:'/synthetic-only',Buffer,URL,AbortSignal,fetch:async(url,options)=>{
 const forwarded=JSON.parse(options.body),fn=forwarded.tools?.[0]?.function;
 process.stdout.write(JSON.stringify({synthetic_forwarded_tool:fn?.name==='tools__call'?'tools__call':'OTHER_SYNTHETIC',strict_present:Object.hasOwn(fn||{},'strict'),strict:fn?.strict??null,parameters_unchanged:JSON.stringify(fn?.parameters)===JSON.stringify(input.payload.tools[0].function.parameters)})+'\n');
 return fetch(url,options);
},console:{log:()=>{}},require:name=>{
 if(name==='fs')return{existsSync:()=>true,readFileSync:path=>path.endsWith('/routes.json')?JSON.stringify(config):'AR_SYNTHETIC_INBOUND',writeFileSync:()=>{throw Error('Unexpected write')}};
 if(name==='http')return{createServer:handler=>(server=http.createServer(async(req,res)=>{
  try{const chunks=[];for await(const chunk of req)chunks.push(chunk);const body=Buffer.concat(chunks);
   if(req.url!=='/'+input.route+'/v1/chat/completions'||JSON.stringify(JSON.parse(body))!==JSON.stringify(input.payload)){res.writeHead(403);res.end();return;}
   const replay=Readable.from([body]);replay.headers=req.headers;replay.method=req.method;replay.url=req.url;await handler(replay,res);
  }catch{if(!res.headersSent)res.writeHead(400);res.end();}
 }))};return require(name);
}};
vm.runInNewContext(fs.readFileSync(input.source,'utf8'),sandbox);
server.once('listening',()=>process.stdout.write(JSON.stringify({port:server.address().port})+'\n'));
process.on('SIGTERM',()=>{server.closeAllConnections();server.close(()=>process.exit(0));});"""
    child = subprocess.Popen(["node", "-e", program], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    state = {"pid": child.pid, "synthetic_only_guard": True, "cleaned": False}
    try:
        child.stdin.write(json.dumps({"config": str(MIRROR / "routes.json"),
            "source": str(path), "payload": payload, "route": route_id}))
        child.stdin.close()
        port = json.loads(child.stdout.readline())["port"]
        state["port"] = port
        yield ("http://127.0.0.1:" + str(port) + "/" + route_id + "/v1/chat/completions", state)
    finally:
        child.terminate()
        try:
            child.wait(timeout=4)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait(timeout=4)
        state["cleaned"] = child.poll() is not None
        state["forwarding"] = [json.loads(line) for line in child.stdout.read().splitlines() if line.strip()]
        child.stdout.close()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def installed_parser():
    with APP.open("rb") as stream:
        header = stream.read(16)
        header_size = struct.unpack_from("<I", header, 4)[0]
        json_size = struct.unpack_from("<I", header, 12)[0]
        entry = json.loads(stream.read(json_size))["files"]["app"]["files"]["runtime.mjs"]
        stream.seek(8 + header_size + int(entry["offset"]))
        raw = stream.read(entry["size"])
    source = raw.decode()
    parser = "function ir(t){try{return JSON.parse(t)}catch{return}}"
    if parser not in source:
        raise ValueError("installed_parser_changed")
    return parser, {"path": str(APP) + "!app/runtime.mjs", "sha256": sha(raw),
                    "parser": parser, "offset": source.index(parser)}


def fixture_parse(parser, arguments):
    program = """const fs=require('fs'),vm=require('vm');
const input=JSON.parse(fs.readFileSync(0,'utf8'));
const parse=vm.runInNewContext('('+input.parser+')');
process.stdout.write(JSON.stringify(input.arguments.map(value=>{
  const parsed=parse(value);
  return {defined:parsed!==undefined,value:parsed===undefined?null:parsed};
})));"""
    result = subprocess.run(["node", "-e", program], input=json.dumps({
        "parser": parser, "arguments": arguments}), text=True, capture_output=True, timeout=10)
    if result.returncode:
        raise ValueError("parser_fixture_execution_failed")
    return json.loads(result.stdout)


def safe_synthetic_arguments(raw):
    allowed = {"query", "limit", "name", "args", "company", SYNTHETIC_TOOL, SYNTHETIC_QUERY}
    strings = re.findall(r'"(?:[^"\\]|\\.)*"', raw)
    try:
        if any(json.loads(token) not in allowed for token in strings):
            return False
    except ValueError:
        return False
    remainder = re.sub(r'"(?:[^"\\]|\\.)*"', "", raw)
    return re.fullmatch(r'[\s{}\[\]:,0-9]*', remainder) is not None


def assemble_events(events):
    """Apply the inspected compatible engine's first-choice, per-index append rule."""
    calls = {}
    fragments = []
    finish = None
    for event_index, event in enumerate(events):
        if not isinstance(event, dict):
            continue
        choices = event.get("choices", [])
        if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
            continue
        choice = choices[0]
        if isinstance(choice.get("finish_reason"), str):
            finish = choice["finish_reason"]
        content = choice.get("delta", {})
        deltas = content.get("tool_calls", []) if isinstance(content, dict) else []
        for delta in deltas if isinstance(deltas, list) else []:
            if not isinstance(delta, dict):
                continue
            value = delta.get("index")
            index = value if type(value) in (int, float) and math.isfinite(value) else len(calls)
            call = calls.setdefault(index, {"name": "", "arguments": ""})
            function = delta.get("function", {})
            function = function if isinstance(function, dict) else {}
            name = function.get("name")
            if isinstance(name, str):
                call["name"] += name
            fragment = function.get("arguments", "")
            fragment = fragment if isinstance(fragment, str) else ""
            call["arguments"] += fragment
            choice_index = choice.get("index")
            fragments.append({"event_index": event_index, "choice_index": choice_index if type(choice_index) in (int, float) and math.isfinite(choice_index) else None,
                              "tool_index": index, "function_name": name if isinstance(name, str) else "",
                              "arguments": fragment})
    return calls, fragments, finish


def summarize(events, parser, kind, terminal=None):
    calls, fragments, finish = assemble_events(events)
    captures = []
    for index, call in calls.items():
        raw = call["arguments"]
        safe = safe_synthetic_arguments(raw)
        parsed = {"executed": True, **fixture_parse(parser, [raw])[0]} if safe else {"executed": False, "defined": None, "value": None}
        value = parsed["value"]
        query_args = value.get("args") if kind != "direct" and isinstance(value, dict) else value
        expected_name = SYNTHETIC_TOOL if kind == "direct" else SYNTHETIC_WRAPPER
        captures.append({"tool_index": index,
            "name": call["name"] if re.fullmatch("(?:" + SYNTHETIC_TOOL + "|" + SYNTHETIC_WRAPPER + ")+", call["name"]) else "UNEXPECTED_NAME_OMITTED",
            "argument_bytes": len(raw.encode()), "arguments_sha256": sha(raw.encode()),
            "synthetic_only": safe, "assembled_arguments": raw if safe else None,
            "fragments": [{**f, "arguments": f["arguments"] if safe else None,
                           "function_name": f["function_name"] if f["function_name"] in SYNTHETIC_TOOL or f["function_name"] in SYNTHETIC_WRAPPER else "UNEXPECTED_NAME_OMITTED"}
                          for f in fragments if f["tool_index"] == index],
            "installed_parser": parsed, "expected_query_args": query_args == EXPECTED_ARGS,
            "expected_function_name": call["name"] == expected_name})
    terminal = terminal or {}
    complete = finish == "tool_calls" and (terminal.get("saw_done") or terminal.get("http_eof"))
    model_error = any(isinstance(event, dict) and isinstance(event.get("error"), dict) for event in events)
    passed = bool(complete and not model_error and len(captures) == 1 and captures[0]["expected_query_args"] and captures[0]["expected_function_name"])
    return {"event_count": len(events), "finish_reason": finish, "calls": captures,
            "terminal": terminal, "model_error": model_error, "tool_arguments_pass": passed, "truncated": finish == "length",
            "fixture_scope": "Actual installed ir executes. Aggregation is a Python replay of inspected native string-only/index/name-append rules, not execution of the whole native method."}


def request_payload(model, kind, max_tokens=512):
    direct = kind == "direct"
    name = SYNTHETIC_TOOL if direct else SYNTHETIC_WRAPPER
    args = EXPECTED_ARGS if direct else {"name": SYNTHETIC_TOOL, "args": EXPECTED_ARGS}
    function = {"name": name, "description": "Synthetic offline memory tool. Do not invent results.",
                "parameters": DIRECT_SCHEMA if direct else WRAPPER_SCHEMA}
    if kind == "wrapper_non_strict":
        function["strict"] = False
    return {"model": model, "stream": True, "stream_options": {"include_usage": True},
            "max_tokens": max_tokens, "messages": [
                {"role": "system", "content": "Synthetic tool transport test. Call the offered function once. No other actions."},
                {"role": "user", "content": "Call " + name + " with exactly " + json.dumps(args)}],
            "tools": [{"type": "function", "function": function}]}


def collect_events(response, terminal=None):
    terminal = terminal if terminal is not None else {}
    events, lines = [], []
    for raw in response:
        line = raw.decode("utf-8").rstrip("\r\n")
        if line.startswith("data:"):
            lines.append(line[5:].lstrip(" "))
        elif not line and lines:
            body = "\n".join(lines)
            lines = []
            if body == "[DONE]":
                terminal["saw_done"] = True
            else:
                events.append(json.loads(body))
    terminal["http_eof"] = True
    if lines and "\n".join(lines) != "[DONE]":
        events.append(json.loads("\n".join(lines)))
    return events


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--route", choices=list(ROUTES), default="aside-chatgpt-pool")
    args.add_argument("--kind", choices=["direct", "wrapper", "wrapper_non_strict"], required=True)
    args.add_argument("--upstream", action="store_true")
    args.add_argument("--candidate", type=Path)
    args.add_argument("--max-tokens", type=int, choices=[512, 2048], default=2048)
    args.add_argument("--output", type=Path, required=True)
    options = args.parse_args()
    parser, binding = installed_parser()
    config = json.loads((MIRROR / "routes.json").read_text())
    route = config["routes"][options.route]
    model = ROUTES[options.route]
    if model not in [item["id"] for item in route["models"]]:
        raise ValueError("model_not_allowlisted")
    headers = {"Content-Type": "application/json"}
    if options.upstream:
        base = route["baseUrl"].rstrip("/")
        headers.update(route.get("headers", {}))
        if route.get("apiKey"):
            headers["Authorization"] = "Bearer " + route["apiKey"]
            headers["x-api-key"] = route["apiKey"]
        url = base + ("/chat/completions" if base.endswith("/v1") else "/v1/chat/completions")
    else:
        url = "http://127.0.0.1:" + str(config["port"]) + "/" + options.route + "/v1/chat/completions"
        headers["Authorization"] = "Bearer " + (MIRROR / "token").read_text().strip()
    if urllib.parse.urlparse(url).hostname not in ("127.0.0.1", "localhost"):
        raise ValueError("synthetic_probe_requires_loopback")
    payload = request_payload(model, options.kind, options.max_tokens)
    proof = {"schema": "rig.autark-synthetic-tool-stream.v1", "started_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
             "route": options.route, "model": model, "path": "upstream" if options.upstream else "mirror",
             "kind": options.kind, "synthetic_tool": SYNTHETIC_TOOL, "synthetic_query": SYNTHETIC_QUERY,
             "offered_function": payload["tools"][0]["function"], "installed_source": binding,
             "mirror_source_sha256": sha((MIRROR / "server.cjs").read_bytes()),
             "diagnostic_source_sha256": sha(Path(__file__).read_bytes()),
             "request_limit": {"max_tokens": options.max_tokens, "socket_timeout_seconds": 90},
             "qualification": "A bounded max_tokens remains a confounder for unfinished wrapper output; length termination is inconclusive. This does not prove a universal defect or production argument stripping. Synthetic target names/prompts differ from native private context.",
             "privacy": "Only synthetic tool names/arguments and chunk indices retained. No prompts, headers, credentials, content deltas or other sessions retained."}
    previous_alarm = signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError()))
    signal.alarm(95)
    try:
        def capture(target, capture_headers):
            request = urllib.request.Request(target, data=json.dumps(payload).encode(), headers=capture_headers)
            with urllib.request.urlopen(request, timeout=90) as response:
                proof["http_status"] = response.status
                terminal = {}
                proof.update(summarize(collect_events(response, terminal), parser, options.kind, terminal))
        if options.candidate:
            if options.upstream or options.route != "aside-chatgpt-pool":
                raise ValueError("candidate_scope_refused")
            proof["path"] = "isolated_candidate_to_real_upstream"
            proof["candidate_sha256"] = sha(options.candidate.read_bytes())
            with isolated_candidate(options.candidate, payload, options.route) as (target, state):
                proof["isolated_listener"] = state
                capture(target, {"Content-Type": "application/json", "Authorization": "Bearer AR_SYNTHETIC_INBOUND"})
        else:
            capture(url, headers)
    except urllib.error.HTTPError as error:
        proof.update({"http_status": error.code, "failure": "HTTPError", "tool_arguments_pass": False})
        error.close()
    except (OSError, ValueError) as error:
        proof.update({"failure": type(error).__name__, "tool_arguments_pass": False})
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous_alarm)
    proof["ended_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    options.output.write_text(json.dumps(proof, indent=2) + "\n")
    print(json.dumps({"output": str(options.output), "sha256": sha(options.output.read_bytes()),
                      "kind": options.kind, "pass": proof["tool_arguments_pass"],
                      "http_status": proof.get("http_status"), "failure": proof.get("failure")}))
    return 0 if proof["tool_arguments_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
