import io, json, os, sys, types, unittest, urllib.error
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import ar_mcp

class FakeResp:
    def __init__(self, body, sid=None, code=200):
        self._b=body.encode(); self.headers={"Content-Type":"application/json"}
        if sid: self.headers["Mcp-Session-Id"]=sid
    def read(self): return self._b
RESPONDER=None
def fake_urlopen(req, timeout=10):
    return RESPONDER(json.loads(req.data.decode()), req)

def make_responder(script):
    state={"n":[0]}
    def r(payload, req):
        m=payload.get("method")
        if m=="initialize": return FakeResp(json.dumps({"jsonrpc":"2.0","id":1,"result":
            {"protocolVersion":"2024-11-05","capabilities":{"tools":{}},"serverInfo":{"name":"x","version":"1"}}}), sid="sid-1")
        if m=="notifications/initialized": return FakeResp("{}")
        if m=="tools/list": return FakeResp(json.dumps({"jsonrpc":"2.0","id":2,"result":{"tools":[{"name":"backlog_create"},{"name":"agents_list"}]}}))
        if m=="tools/call":
            resp=script(payload)
            if isinstance(resp,tuple): return FakeResp(json.dumps({"jsonrpc":"2.0","id":3,"result":json.loads(resp[0])}))
            if isinstance(resp,str): return FakeResp(json.dumps({"jsonrpc":"2.0","id":3,"result":json.loads(resp)}))
            return resp
        return FakeResp("{}")
    return r
TOKEN=os.path.join(os.path.dirname(__file__),"fake.token")
open(TOKEN,"w").write("tok")

class T(unittest.TestCase):
    def setUp(self):
        global RESPONDER
        RESPONDER=None
    def tearDown(self):
        global RESPONDER
        RESPONDER=None
    def client(self):
        return ar_mcp.McpClient(63231, TOKEN, urlopen=lambda req,timeout=20: fake_urlopen(req))
    def test_success_and_single_verb(self):
        global RESPONDER
        seen=[]
        RESPONDER=make_responder(lambda p:(seen.append(p["params"]["name"]) or json.dumps({"content":[{"text":json.dumps({"ref":"blg-42"})}]})))
        res=self.client().call_tool("backlog_create",{"title":"t"},"p1","/tmp")
        self.assertEqual(seen,["backlog_create"])
        self.assertIn("blg-42", res["content"][0]["text"])
    def test_http401_refused(self):
        global RESPONDER
        def boom(payload,req):
            raise urllib.error.HTTPError(req.full_url,401,"no",io.StringIO(),io.BytesIO(b"{}"))
        RESPONDER=boom
        with self.assertRaises(ar_mcp.Refused): self.client().call_tool("backlog_create",{},"p","/x")
    def test_connection_error_unreachable(self):
        global RESPONDER
        def boom(payload,req): raise OSError("connection refused")
        RESPONDER=boom
        with self.assertRaises(ar_mcp.Unreachable): self.client().call_tool("backlog_create",{},"p","/x")
    def test_empty_surface(self):
        global RESPONDER
        def nl(payload,req):
            if payload.get("method")=="tools/list":
                return FakeResp(json.dumps({"jsonrpc":"2.0","id":2,"result":{"tools":[]}}))
            return make_responder(lambda p: "{}")(payload,req)
        RESPONDER=nl
        with self.assertRaises(ar_mcp.EmptySurface): self.client().call_tool("backlog_create",{},"p","/x")
    def test_token_missing_unreachable(self):
        c=ar_mcp.McpClient(1,"/nonexistent-token-file")
        with self.assertRaises(ar_mcp.Unreachable): c.call_tool("backlog_create",{},"p","/x")
    def test_client_module_never_opens_for_write(self):
        src=open(os.path.join(os.path.dirname(__file__),"..","scripts","ar_mcp.py")).read()
        self.assertNotIn(", \"w\"", src)
        self.assertNotIn("write_text", src)
if __name__=="__main__":
    unittest.main()
