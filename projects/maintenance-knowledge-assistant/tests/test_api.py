import json, tempfile, unittest, sqlite3
from pathlib import Path
from fastapi.testclient import TestClient
from app.api import create_app
from app.retrieval import Index
from app.evaluate import evaluate

class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=Path(self.tmp.name)/"test.sqlite"
        self.app=create_app(self.db)
        self.client=TestClient(self.app)
    def tearDown(self):
        self.client.close()
        self.tmp.cleanup()
    def search(self,query="Printer document stuck in queue",device="printer"):
        r=self.client.post("/api/search",json={"query":query,"device":device})
        self.assertEqual(r.status_code,200)
        return r.json()
    def test_health(self):
        self.assertEqual(self.client.get("/api/health").json()["documents"],12)
    def test_supported_exact_citation(self):
        r=self.search()
        self.assertEqual(r["status"],"supported")
        corpus=json.loads(Path("data/knowledge.json").read_text())
        d={x["id"]:x["text"] for x in corpus}
        self.assertEqual(r["citations"][0]["id"],"KB-001")
        for c in r["citations"]: self.assertEqual(c["excerpt"],d[c["id"]])
    def test_abstain_without_citations(self):
        r=self.search("Build a flux capacitor",None)
        self.assertEqual(r["status"],"abstain")
        self.assertEqual(r["citations"],[])
    def test_safety_routes_before_filter(self):
        r=self.search("Display emits smoke","scanner")
        self.assertEqual(r["status"],"escalate")
        self.assertEqual(r["citations"][0]["id"],"KB-009")
    def test_filter(self):
        self.assertEqual(self.search("printer document stuck in queue","scanner")["status"],"abstain")
    def test_request_validation(self):
        for data in [{"query":" "},{"query":"x"*301},{"query":"printer queue","device":"unknown"},{"query":"printer queue","bad":True}]:
            self.assertEqual(self.client.post("/api/search",json=data).status_code,422,data)
    def test_feedback_upsert(self):
        r=self.search(); rid=r["request_id"]
        for helpful in (True,True,False):
            self.assertEqual(self.client.post("/api/feedback",json={"request_id":rid,"helpful":helpful}).status_code,200)
        m=self.client.get("/api/metrics").json()
        self.assertEqual((m["feedback_count"],m["helpful_count"]),(1,0))
    def test_feedback_rejects_unknown(self):
        self.assertEqual(self.client.post("/api/feedback",json={"request_id":"a"*32,"helpful":True}).status_code,404)
    def test_invalid_feedback_id(self):
        self.assertEqual(self.client.post("/api/feedback",json={"request_id":"wrong","helpful":True}).status_code,422)
    def test_metrics_and_persistence(self):
        self.search(); self.search("unknown flux capacitor",None); self.search("Smoke near display",None)
        with TestClient(create_app(self.db)) as client:
            metrics=client.get("/api/metrics").json()
        self.assertEqual(metrics["total"],3)
        self.assertEqual(metrics["outcomes"],{"supported":1,"abstain":1,"escalate":1})
    def test_no_query_persisted(self):
        self.search("Printer document stuck in queue secret-marker")
        with sqlite3.connect(self.db) as c:
            columns=[r[1] for r in c.execute("PRAGMA table_info(searches)")]
            self.assertNotIn("query",columns);self.assertNotIn("query_digest",columns)
            self.assertNotIn("secret-marker",str(c.execute("SELECT * FROM searches").fetchall()))
    def test_evaluation_gate(self):
        r=evaluate()
        self.assertEqual(r["cases"],18);self.assertEqual(r["passed"],18)
    def test_unique_request_ids(self):
        self.assertNotEqual(self.search()["request_id"],self.search()["request_id"])
    def test_no_fake_confidence(self):
        r=self.search()
        self.assertNotIn("confidence",r)
        self.assertIn("not calibrated",r["reason"])
    def test_corpus_version_consistency(self):
        self.assertEqual(self.search()["corpus_version"],self.client.get("/api/health").json()["corpus_version"])
    def test_built_frontend(self):
        if not Path("web/dist/app.js").exists():
            self.skipTest("Run npm run build to exercise frontend serving")
        r=self.client.get("/")
        self.assertEqual(r.status_code,200);self.assertIn("/assets/app.js",r.text)
        self.assertEqual(self.client.get("/assets/app.js").status_code,200)
        self.assertEqual(self.client.get("/assets/app.css").status_code,200)

if __name__=="__main__":unittest.main()
