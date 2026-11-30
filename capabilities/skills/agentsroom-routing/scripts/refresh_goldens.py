#!/usr/bin/env python3
"""Refresh captured goldens from live AgentsRoom endpoints (§13 regression guard)."""
import json, os, sys, urllib.request
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
sys.path.insert(0, HERE)
import ar_mcp

def main():
    d=json.load(open(os.path.expanduser("~/.agentsroom/local-api.json")))
    req=urllib.request.Request(d["url"].rstrip("/")+"/v1/projects",
                               headers={"Authorization":"Bearer "+d["token"]})
    live=json.loads(urllib.request.urlopen(req,timeout=8).read().decode())
    json.dump(live, open(os.path.join(ROOT,"tests","golden_projects.json"),"w"), indent=1)
    port=int(os.environ.get("AR_MCP_PORT") or json.load(open(os.path.expanduser(
        "~/.agentsroom/mcp-host/state.json")))["port"])
    routes=json.load(open(os.path.join(ROOT,"routes.json")))
    proj_path=list(routes["mappings"].values())[0]["project_path"]
    pid=None
    for p in live["projects"]:
        if p["path"]==proj_path: pid=p["id"]
    cli=ar_mcp.McpClient(port,"~/.agentsroom/mcp-host/machine-session")
    tools=cli.list_tools(pid, proj_path)
    json.dump({"result":{"tools":tools}}, open(os.path.join(ROOT,"tests","golden_tools_list.json"),"w"), indent=1)
    print("goldens refreshed:", len(tools), "tools")

if __name__=="__main__": main()
