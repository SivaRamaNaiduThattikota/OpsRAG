# OpsRAG — TODO tracker

> Living checklist. Solo project, 5 weeks, ~2 hrs/day. Update as you go.
> Rule: if a task feels like team-scale infrastructure (CI/CD gates, microservices,
> multiple vector DBs, custom model training), it is OUT. Solo = clean code + one good
> README + real metrics + live demo.

---

## Week 1 — Data + parsing  [COMPLETE ✓]

- [x] Decide data source (SEDE) and write SEDE query
- [x] Narrow tag scope to kubernetes/docker/linux/nginx (4 tags, cloud-agnostic, dropped aws/postgresql/redis) — 2026-07-20, see PROJECT-MEMORY.md §2
- [x] Re-run SEDE query with the narrowed 4-tag filter, download CSV to this machine's `data/raw/` — 49,261 rows / 34,091 unique questions (linux 25670, docker 16365, k8s 5230, nginx 4046; 0 rows missing all 4 tags)
- [x] Inspect data quality issues (HTML tags, hex dumps, multi-row fragments) — confirmed present (newline-split records, ELF/hex dumps)
- [x] Install `lxml` + `pyarrow` on this machine; pin all deps in `requirements.txt`
- [x] Write parser: load CSV with pandas (handle newlines-in-fields)
- [x] Strip HTML tags from question/answer bodies
- [x] Filter out broken/huge code-dump answers (dropped 142 by length filter)
- [x] Collapse to one-best-answer-per-question
- [x] Report TRUE clean row count (after parsing, not raw CSV rows) — **34,003** (accepted≠top-voted on 2,721 / ~8%)
- [x] Save cleaned dataset -> `data/clean/opsrag_clean.parquet`
- [x] git repo + .gitignore (exclude data/) + commits — committed & pushed to GitHub (Week 1 closed)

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
- Raw CSV target ~50K rows (narrowed 4-tag query) / do NOT commit to git. Old
  110MB/50,100-row pull lived on the work laptop under the pre-narrowing 7-tag
  query — treat as superseded, not a starting point.
- [DECISION POINT — v2, do not decide yet] At the 500K rescale, reopen tag breadth
  (CI/CD, monitoring, IaC, other datastores) using real per-tag volume data from the
  50K run, not guesswork. See PROJECT-MEMORY.md §2.
