from __future__ import annotations
from pathlib import Path
from contextlib import contextmanager
import sqlite3
import time
from uuid import uuid4
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from .retrieval import Index

ROOT = Path(__file__).resolve().parents[1]
Device = Literal["printer","display","scanner","tablet","general"]

class SearchRequest(BaseModel):
    model_config=ConfigDict(extra="forbid",str_strip_whitespace=True)
    query:str=Field(min_length=3,max_length=300)
    device:Device|None=None

class FeedbackRequest(BaseModel):
    model_config=ConfigDict(extra="forbid")
    request_id:str=Field(pattern=r"^[a-f0-9]{32}$")
    helpful:bool

def create_app(db_path: str|Path | None=None, corpus_path: str|Path=ROOT/"data/knowledge.json") -> FastAPI:
    index=Index(corpus_path)
    db=Path(db_path) if db_path else ROOT/"runtime"/"events.sqlite"
    db.parent.mkdir(exist_ok=True,parents=True)
    @contextmanager
    def connect():
        conn=sqlite3.connect(db,timeout=5)
        conn.row_factory=sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        try:
            with conn:
                yield conn
        finally:
            conn.close()
    with connect() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS searches (
          request_id TEXT PRIMARY KEY, corpus_version TEXT NOT NULL,
          status TEXT NOT NULL CHECK(status IN ('supported','abstain','escalate')),
          latency_ms REAL NOT NULL, created_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS feedback (
          request_id TEXT PRIMARY KEY REFERENCES searches(request_id),
          helpful INTEGER NOT NULL CHECK(helpful IN (0,1))
        );
        """)
    app=FastAPI(title="Maintenance Knowledge Assistant",version="0.1.0",description="Local synthetic support-corpus demonstration; no generative model.")
    @app.get("/api/health")
    def health():
        with connect() as conn: conn.execute("SELECT 1").fetchone()
        return {"status":"ok","corpus_version":index.version,"documents":len(index.docs)}
    @app.post("/api/search")
    def search(req:SearchRequest):
        if not req.query.strip(): raise HTTPException(422,"Empty query")
        start=time.perf_counter()
        response=index.search(req.query,req.device)
        elapsed=round((time.perf_counter()-start)*1000,3)
        request_id=uuid4().hex
        # Persist only result metadata; no raw query, digest, or feedback free text.
        with connect() as conn:
            conn.execute("INSERT INTO searches VALUES (?,?,?,?,?)",(request_id,index.version,response["status"],elapsed,int(time.time())))
        return {**response,"request_id":request_id,"corpus_version":index.version,"latency_ms":elapsed}
    @app.post("/api/feedback")
    def feedback(req:FeedbackRequest):
        with connect() as conn:
            if not conn.execute("SELECT 1 FROM searches WHERE request_id=?",(req.request_id,)).fetchone():
                raise HTTPException(404,"Unknown search request")
            conn.execute("INSERT INTO feedback VALUES (?,?) ON CONFLICT(request_id) DO UPDATE SET helpful=excluded.helpful",(req.request_id,int(req.helpful)))
        return {"saved":True,"request_id":req.request_id}
    @app.get("/api/metrics")
    def metrics():
        with connect() as conn:
            counts={r["status"]:r["n"] for r in conn.execute("SELECT status,COUNT(*) n FROM searches GROUP BY status")}
            row=conn.execute("SELECT COUNT(*) n,COALESCE(SUM(helpful),0) helpful FROM feedback").fetchone()
            ms=conn.execute("SELECT AVG(latency_ms) avg FROM searches").fetchone()["avg"]
        total=sum(counts.values())
        return {"total":total,"outcomes":{k:counts.get(k,0) for k in ("supported","abstain","escalate")},"feedback_count":row["n"],"helpful_count":row["helpful"],"mean_retrieval_ms":round(ms,3) if ms is not None else None,"corpus_version":index.version}
    if (ROOT/"web/dist").is_dir():
        app.mount("/assets",StaticFiles(directory=ROOT/"web/dist"),name="assets")
    @app.get("/",include_in_schema=False)
    def frontend():
        if not (ROOT/"web/dist/app.js").exists():
            raise HTTPException(503,"Frontend bundle missing; run npm install and npm run build.")
        return FileResponse(ROOT/"web/index.html")
    return app
