# OpsRAG — TODO tracker

> Living checklist. Solo project, 5 weeks, ~2 hrs/day. Update as you go.
> Rule: if a task feels like team-scale infrastructure (CI/CD gates, microservices,
> multiple vector DBs, custom model training), it is OUT. Solo = clean code + one good
> README + real metrics + live demo.

---

## Week 1 — Data + parsing  [IN PROGRESS]

- [x] Decide data source (SEDE) and write SEDE query
- [x] Run SEDE query, download CSV (~50,100 rows, 110MB)
- [ ] Inspect data quality issues (HTML tags, hex dumps, multi-row fragments) <- NEXT
- [ ] Write parser: load CSV with pandas (handle newlines-in-fields)
- [ ] Strip HTML tags from question/answer bodies
- [ ] Filter out broken/huge code-dump answers
- [ ] Collapse to one-best-answer-per-question
- [ ] Report TRUE clean row count (after parsing, not raw CSV rows)
- [ ] Save cleaned dataset (parquet or clean CSV)
- [ ] git init + .gitignore (exclude data/) + first commits

## Week 2 — Embeddings + dense retrieval

- [ ] Concept: embeddings + why dense retrieval works
- [ ] Chunking decision (question+answer as one unit) + comparison
- [ ] Generate embeddings (sentence-transformers/all-MiniLM-L6-v2)
- [ ] Load into ChromaDB
- [ ] Basic dense retrieval working end-to-end (query -> top-k)

## Week 3 — Hybrid + reranker + eval

- [ ] Concept: BM25 + why sparse complements dense
- [ ] Add BM25 (rank_bm25)
- [ ] Combine into hybrid retrieval (top-20)
- [ ] Concept: cross-encoders vs bi-encoders
- [ ] Add cross-encoder reranker (-> top-5)
- [ ] Write ~100 manual test queries
- [ ] RAGAS eval setup (faithfulness, answer relevancy, hit rate)
- [ ] Benchmark: dense-only vs hybrid vs hybrid+reranker (record numbers)

## Week 4 — Serving + deployment

- [ ] Wire Qwen2.5-1.5B locally on CPU (HF API as backup)
- [ ] FastAPI backend
- [ ] Streamlit frontend
- [ ] SQLite logging (query, retrieved chunks, latency)
- [ ] Deploy to HuggingFace Spaces (live URL)

## Week 5 — Polish + portfolio

- [ ] README with architecture diagram + decisions + metrics
- [ ] Capture final metrics table (Hit Rate@5, faithfulness, relevancy, p50/p95 latency, corpus size)
- [ ] LinkedIn post with real numbers
- [ ] Final commit cleanup + repo structure check

---

## Scope guardrails (DO NOT add)

- No authentication / user accounts
- No agents / multi-agent
- No fine-tuning
- No multiple LLMs
- No recency/version filtering (needs domain judgment — cut)
- No Kubernetes/Docker deployment infra
- No multiple vector DBs
- No message queues / Celery / Redis-as-broker
- No custom embedding model training

---

## Open issues / notes

- [DATA] Some answers contain raw HTML + binary hex dumps (e.g. ELF dump around
  raw-row 669-684) that split one record across many CSV rows. Parser must handle
  newlines-in-fields and strip/filter these. True clean count TBD after parsing.
- Raw CSV is 110MB / ~50,100 rows. Do NOT commit to git.
