import json, os, subprocess, sys, tempfile, unittest
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.join(HERE,"..")
def run(args, env_extra=None):
    e=dict(os.environ); e.update(env_extra or {})
    p=subprocess.run([sys.executable, os.path.join(ROOT,"scripts","ar_dispatch.py")]+args,capture_output=True,text=True,env=e)
    return p.returncode, p.stdout
class T(unittest.TestCase):
    def test_usage_bad_flag_exit1(self):
        rc,out=run(["route"]) 
        self.assertEqual(rc,1); self.assertIn("\"usage\"",out)
    def test_unknown_source_exit4(self):
        h=tempfile.mkdtemp(); os.mkdir(h+"/state")
        open(h+"/routes.json","w").write(json.dumps({"routes":[{"source":"autark","default_project_key":"k"}],"mappings":{"k":{"key":"k","project_name":"x","project_path":"/tmp"}}}))
        d=h+"/d.txt"; open(d,"w").write("body")
        rc,out=run(["route","--source","nope","--title","t","--detail-file",d],{"AR_ROUTING_HOME":h})
        self.assertEqual(rc,4)
    def test_unreachable_token_exit2(self):
        h=tempfile.mkdtemp(); os.mkdir(h+"/state")
        open(h+"/routes.json","w").write(json.dumps({"routes":[{"source":"autark","default_project_key":"k"}],"mappings":{"k":{"key":"k","project_name":"x","project_path":"/tmp"}}}))
        d=h+"/d.txt"; open(d,"w").write("body")
        # read API reachable only when local app up; force unreachable via bad port file:
        pf=h+"/apifile.json"; open(pf,"w").write(json.dumps({"url":"http://127.0.0.1:1","token":"x"}))
        rc,out=run(["route","--source","autark","--title","t","--detail-file",d],{"AR_ROUTING_HOME":h,"AR_API_PORT_FILE":pf})
        self.assertEqual(rc,2); self.assertIn("\"ok\":false",out)
        recs=[json.loads(l) for l in open(h+"/state/receipts.jsonl")]
        self.assertEqual(recs[-1]["exit_code"],2)
    def test_status_always_zero(self):
        h=tempfile.mkdtemp()
        rc,out=run(["status"],{"AR_ROUTING_HOME":h})
        self.assertEqual(rc,0); self.assertIn("receipts",out)
if __name__=="__main__": unittest.main()
