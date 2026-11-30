import json, os, unittest
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),".."))
SOURCES=["autark","hermes","paperclip"]
class T(unittest.TestCase):
    def setUp(self):
        self.r=json.load(open(os.path.join(ROOT,"routes.json")))
    def test_schema_and_counts(self):
        assert isinstance(self.r["routes"],list) and len(self.r["routes"])==3
        got=sorted(r["source"] for r in self.r["routes"]); self.assertEqual(got,SOURCES)
        keys={r["default_project_key"] for r in self.r["routes"]}
        self.assertTrue(keys <= set(self.r["mappings"]))
    def test_paths_exist_locally(self):
        for m in self.r["mappings"].values():
            p=m["project_path"]; self.assertTrue(p.startswith("/"),p)
            self.assertTrue(os.path.isdir(p),p+" missing on disk")
    def test_golden_projects_snapshot_matches_mappings(self):
        g=json.load(open(os.path.join(ROOT,"tests","golden_projects.json")))
        live={pr["path"] for pr in g["projects"]}
        for m in self.r["mappings"].values():
            self.assertIn(m["project_path"], live)
            named=[pr for pr in g["projects"] if pr["path"]==m["project_path"]]
            self.assertEqual(named[0]["name"], m["project_name"])
    def test_gitignore_state_only(self):
        lines=[l.strip() for l in open(os.path.join(ROOT,".gitignore")) if l.strip()] if os.path.exists(os.path.join(ROOT,".gitignore")) else []
        self.assertEqual(lines, ["state/"])
