"""Reproducible, hand-authored synthetic regression set (not an independent benchmark)."""
import json
from pathlib import Path
from .retrieval import Index
ROOT=Path(__file__).resolve().parents[1]
def evaluate():
    ix=Index(ROOT/"data/knowledge.json")
    cases=json.loads((ROOT/"data/evaluation.json").read_text())
    rows=[]
    for c in cases:
        r=ix.search(c["query"],c["device"])
        ids=[d["id"] for d in r["citations"]]
        passed=r["status"]==c["expected_status"] and (c["expected_id"]==ids[0] if ids else c["expected_id"] is None)
        rows.append({"query":c["query"],"expected":c["expected_status"],"expected_id":c["expected_id"],"actual":r["status"],"top_id":ids[0] if ids else None,"passed":passed})
    return {"corpus_version":ix.version,"cases":len(rows),"passed":sum(x["passed"] for x in rows),"failures":[x for x in rows if not x["passed"]],"results":rows}
if __name__=="__main__":
    r=evaluate()
    print(json.dumps(r,indent=2))
    raise SystemExit(0 if r["cases"]==r["passed"] else 1)
