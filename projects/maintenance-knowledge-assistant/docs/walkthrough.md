# Interview and study walkthrough (90–120 minutes)

1. **10 min – Run the app:** Install the dependencies, run the build, start the FastAPI server. Send the six UI examples. Open API docs and verify the corresponding JSON responses.
2. **25 min – Retrieval:** Read app/retrieval.py. Explain token normalization, term frequency, document frequency, length normalization and why lexical score is not confidence. Add two genuinely new fictional questions not copied from the original documents and predict the result before running them.
3. **20 min – Reliability:** Inspect the Pydantic schema and SQL tables. Trigger HTTP 422 using an invalid device; try unknown feedback IDs; submit feedback twice for one event. Explain idempotency and why raw question text is not stored.
4. **20 min – Frontend:** Trace form submit in web/main.jsx into web/client.mjs. Explain how AbortController and a sequence guard keep stale responses from overwriting newer results. Add a useful error message or accessibility improvement and test it.
5. **20 min – Evaluation:** Run python -m app.evaluate and the API + JavaScript tests. Change an expected ID in the evaluation file locally and observe the failing gate; undo the deliberate mistake. Add 10 additional unseen questions and measure errors honestly; do not report the built-in regression set as general accuracy.
6. **15 min – Interview:** Explain the architecture, trade-off between lexical retrieval and semantic embeddings, why this is not a generative RAG app, how a real LLM integration would need citation checks, privacy, safety reviews and independent evals, and what you personally changed.

Suggested extension: add a new synthetic document type with versioning and evaluate whether it causes false positive retrieval on unrelated queries. Add one API test and one UI test for the new outcome. Keep all documents fictional and avoid physical repair instructions.
