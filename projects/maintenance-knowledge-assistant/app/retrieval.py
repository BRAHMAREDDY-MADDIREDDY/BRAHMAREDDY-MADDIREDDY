"""Deterministic lexical support retrieval, not generative AI."""
from __future__ import annotations
from collections import Counter
import hashlib, json, math, re, unicodedata
from pathlib import Path

STOP = set("a an and are as at be but by can check do does for from has have how i in is it its my of on or our please should that the their there they this to up use was what when where which who with you your".split())
ALIASES = {"stuck":"queue", "paused":"queue", "printing":"printer", "print":"printer", "screen":"display", "sound":"audio", "sync":"synchronization", "lag":"delay", "offline":"connectivity", "duplicate":"duplicate", "scanning":"scanner", "scanned":"scanner", "barcode":"barcode", "burnt":"burning"}
UNSAFE = re.compile(r"\b(smoke|burning|burnt|exposed wir(?:e|ing)|electric shock|leaking fluid|overheat(?:ing|ed)?|unusual heat|sparks?)\b", re.I)

def tokens(text: str) -> list[str]:
    text = unicodedata.normalize("NFKC", text).casefold()
    return [ALIASES.get(t,t) for t in re.findall(r"[a-z0-9]+", text) if t not in STOP]

class Index:
    def __init__(self, path: str | Path):
        raw = Path(path).read_bytes()
        self.version = hashlib.sha256(raw).hexdigest()[:12]
        self.docs = json.loads(raw)
        if not self.docs or len({d["id"] for d in self.docs}) != len(self.docs):
            raise ValueError("Duplicate or missing document identifiers")
        self.vectors = [Counter(tokens(d["title"]+" "+d["title"]+" "+d["text"])) for d in self.docs]
        df = Counter(t for v in self.vectors for t in v)
        self.idf = {t: math.log(1+(len(self.docs)-n+.5)/(n+.5)) for t,n in df.items()}
        self.average_length = sum(sum(v.values()) for v in self.vectors)/len(self.vectors)

    def search(self, query: str, device: str | None = None) -> dict:
        if UNSAFE.search(query):
            d = next(x for x in self.docs if x["id"]=="KB-009")
            return {"status":"escalate", "reason":"Potentially unsafe symptom. Refer to authorized support.", "citations":[citation(d, None)], "coverage":0.0}
        q = set(tokens(query))
        scored = []
        for d, v in zip(self.docs, self.vectors):
            if device and d["device"] not in (device,"general"):
                continue
            overlap = q & v.keys()
            length=sum(v.values())
            score = sum(self.idf[t]*v[t]*2.2/(v[t]+1.2*(.25+.75*length/self.average_length)) for t in overlap)
            coverage = len(overlap)/max(len(q),1)
            scored.append((score, coverage, len(overlap), d["id"], d))
        scored.sort(key=lambda t:(-t[0],-t[1],t[3]))
        if not scored or scored[0][2] < 2 or scored[0][1] < .40:
            return {"status":"abstain","reason":"No adequately supported answer in the fictional corpus. Ask authorized support or add a verified document.","citations":[],"coverage":round(scored[0][1],3) if scored else 0.0}
        top = scored[0]
        # Report only one exact passage, plus a second only if independently supported.
        qualifying = [x for x in scored if x[2]>=2 and x[1]>=.40 and x[0]>=top[0]*.80][:2]
        return {"status":"supported","reason":"Exact evidence excerpts; scores are lexical relevance, not calibrated confidence.","citations":[citation(x[4],round(x[0],3)) for x in qualifying],"coverage":round(top[1],3)}

def citation(doc: dict, score: float | None) -> dict:
    return {"id":doc["id"],"title":doc["title"],"excerpt":doc["text"],"score":score}
