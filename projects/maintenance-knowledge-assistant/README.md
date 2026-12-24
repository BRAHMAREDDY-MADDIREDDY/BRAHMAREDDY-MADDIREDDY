# Maintenance Knowledge Assistant

A local, full-stack prototype for evidence-first technical support. It demonstrates how to turn a retrieval prototype into a tested, observable service: FastAPI contracts, a React UI, versioned reference corpus, abstention and escalation, feedback and SQLite telemetry. The fictional scenario uses ordinary office equipment (printer, display, inventory scanner, tablet). It is **not** a production or autonomous repair product.

## Architecture

```
React UI -> FastAPI /api/search -> lexical index + token normalization
                                    |-- supported: exact source passage(s)
                                    |-- abstain: no supported passage
                                    |-- escalate: designated synthetic safety record
                                    v
                           SQLite search outcome + timing
React feedback -> /api/feedback -> idempotent update by request ID
React metrics  -> /api/metrics  -> aggregated local telemetry
```

- **Traceability:** each search returns an immutable corpus SHA-derived identifier and evidence copied directly from a known document.
- **Reliability:** typed request validation, deterministic ranking, explicit unknown-result path, device filtering, restricted safety phrase routing, and idempotent feedback.
- **Data minimization:** no raw search text, hash, user identity or free-text feedback is persisted. The local demo stores request UUID, status, corpus version, latency and timestamp.
- **Evaluation:** a small hand-authored regression set of 18 fictional support questions; independent production accuracy/generalization is unmeasured.

## Run locally

Requires Python 3.12 and Node 22+ (tested with Python 3.12 and Node 24).
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
npm ci
npm run build
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000. API docs: http://127.0.0.1:8000/docs.

Use only fabricated questions. Example: “Printer document stuck in queue.” Compare it to “What is a quantum flux capacitor?” and “Printer emits smoke.” Search outcomes should be supported, abstain and escalate respectively.

## Verification

```bash
npm run build
npm test
python -m unittest discover -s tests -v
python -m app.evaluate
```

Tests validate API responses, exact citations, filters, invalid input, SQLite persistence, feedback upsert, frontend assets, metrics, client HTTP contracts and React component interactions in a simulated DOM. Browser-level E2E and real device integration are not verified. The per-request latency is local retrieval timing only, not a production benchmark.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /api/health | Corpus version, document count |
| POST | /api/search | Query (3–300 characters), optional device filter |
| POST | /api/feedback | Request ID and helpful/not-helpful boolean; repeat updates prior rating |
| GET | /api/metrics | Aggregate outcomes, feedback, average retrieval duration |

## Design limitations

The retriever uses BM25-like lexical scoring with a small explicit synonym map. It returns excerpts, not generated diagnoses. Scores are not calibrated probabilities. Fixed keyword escalation is not a comprehensive safety classifier; real deployment requires validated manuals, specialist review, adversarial evaluation, access control, monitoring, privacy/security design, and a safe escalation protocol. There is no LLM, embedding model, cloud deployment, equipment connection or real-world repair capability. Real maintenance advice must come from authorized documentation and qualified personnel.

See [learning walkthrough](docs/walkthrough.md) to reproduce and extend the project.

**Provenance:** This is an AI-assisted portfolio learning prototype built for study and demonstration, not previous employer work. The documents and evaluation cases are fictional. The learner should inspect, run and explain the code, make their own changes, and describe their actual contribution accurately.
