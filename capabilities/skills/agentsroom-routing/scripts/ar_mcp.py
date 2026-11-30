"""MCP streamable-HTTP client for the AgentsRoom app server (loopback only).

Errors: Unreachable (transport/config), Refused (401/403), EmptySurface (tools/list==0).
Sends POST only to /mcp/app?AR_PROJECT_ID=..&AR_PROJECT_PATH=.. ; one tool call per public call."""
import json, os, urllib.request, urllib.error, urllib.parse

class Unreachable(Exception): pass
class Refused(Exception): pass
class EmptySurface(Exception): pass

INIT = {"jsonrpc":"2.0","id":1,"method":"initialize","params":
        {"protocolVersion":"2024-11-05","capabilities":{},
         "clientInfo":{"name":"ar-dispatch","version":"1"}}}
NOTIF = {"jsonrpc":"2.0","method":"notifications/initialized","params":{}}

def _url(port, project_id, project_path):
    q = urllib.parse.urlencode({"AR_PROJECT_ID": project_id,
                                "AR_PROJECT_PATH": project_path})
    return f"http://127.0.0.1:{port}/mcp/app?{q}"

class McpClient:
    def __init__(self, port, token_file, timeout=20, urlopen=None):
        self.port = port
        self.token_file = os.path.expanduser(token_file)
        self.timeout = timeout
        self.urlopen = urlopen or urllib.request.urlopen
    def _token(self):
        try:
            t = open(self.token_file).read().strip()
        except OSError:
            raise Unreachable("token-file-unreadable")
        if not t:
            raise Unreachable("token-file-empty")
        return t
    def _post(self, url, payload, sid=None):
        h = {"Content-Type": "application/json",
             "Accept": "application/json, text/event-stream",
             "Authorization": "Bearer " + self._token()}
        if sid:
            h["Mcp-Session-Id"] = sid
        req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=h)
        try:
            r = self.urlopen(req, timeout=self.timeout)
            hdrs = {k.lower(): v for k, v in r.headers.items()}
            body = r.read().decode()
            ct = hdrs.get("content-type", "")
            if "event-stream" in ct or body.lstrip()[:5] in ("event","data:"):
                datas=[l[5:].strip() for l in body.splitlines() if l.startswith("data:")]
                if datas:
                    body = max(datas, key=len)
            return hdrs, body
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise Refused("http-" + str(e.code))
            raise Unreachable("http-" + str(e.code))
        except (Unreachable, Refused, EmptySurface):
            raise
        except Exception as e:
            raise Unreachable(repr(e)[:120])
    def call_tool(self, tool, arguments, project_id, project_path):
        url = _url(self.port, project_id, project_path)
        init = {"jsonrpc":"2.0","id":1,"method":"initialize","params":
                {"protocolVersion":"2024-11-05","capabilities":{},
                 "clientInfo":{"name":"ar-dispatch","version":"1"}}}
        hdr, _ = self._post(url, init)
        sid = hdr.get("mcp-session-id")
        self._post(url, {"jsonrpc":"2.0","method":"notifications/initialized","params":{}}, sid)
        _, body = self._post(url, {"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}, sid)
        names = [t["name"] for t in json.loads(body)["result"]["tools"]]
        if not names:
            raise EmptySurface("no-tools-for-project")
        if tool not in names:
            raise EmptySurface("verb-missing:" + tool)
        _, body = self._post(url, {"jsonrpc":"2.0","id":3,"method":"tools/call","params":
                                   {"name":tool,"arguments":arguments}}, sid)
        j = json.loads(body)
        if "error" in j:
            raise Refused(str(j["error"].get("message"))[:120])
        return j["result"]

    def list_tools(self, project_id, project_path):
        url=_url(self.port, project_id, project_path)
        hdr,_=self._post(url, INIT); sid=hdr.get("mcp-session-id")
        self._post(url, NOTIF, sid)
        _,body=self._post(url, {"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}, sid)
        return json.loads(body)["result"]["tools"]
