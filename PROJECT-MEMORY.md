# OpsRAG — PROJECT-MEMORY.md

> Canonical context file for the OpsRAG project. Read this first in any new session
> to restore full context without re-explaining. Keep this file updated as decisions change.

---

## 1. What this project is

**OpsRAG — Incident Resolution Assistant.**

A production-grade Retrieval-Augmented Generation (RAG) system that helps on-call
engineers find battle-tested solutions to DevOps/infrastructure problems by retrieving
the most relevant Q&A from a large Stack Overflow corpus and generating a grounded answer.

**Problem statement (for README / LinkedIn):**
On-call engineers lose 40–60 minutes per incident searching Stack Overflow, Confluence,
and runbooks. OpsRAG retrieves the most relevant, community-validated solution in under
2 seconds using hybrid retrieval over a large corpus of real DevOps Q&A.

**Why this project exists:** portfolio piece targeting ML Engineer roles at MNCs.
Pairs with the existing Visual Defect Detection (computer vision) project to show
two different ML paradigms — CV + NLP/RAG.

---

## 2. Locked decisions (do not re-litigate without reason)

| Item | Decision | Reasoning |
|---|---|---|
| Approach | RAG, NOT fine-tuning | The model already knows DevOps; the gap is retrieval, not knowledge |
| Domain | DevOps / infrastructure | Universally understood, matches ML Engineer JD, no domain expertise needed |
| Data source | Stack Exchange Data Explorer (SEDE) | Zero setup, free, exports clean CSV, ~50K row cap suits the plan |
| Data scale | Start 50K subset, scale to ~500K later | 16GB RAM can't hold full dump; prove pipeline first. Tag breadth (below) gets reopened at the 500K rescale, not before — decide with real volume data, not in advance |
| Tags in scope | kubernetes, docker, linux, nginx (4 tags, narrowed from an earlier 7) | Re-examined 2026-07-20 — narrowed to one coherent container/orchestration failure domain instead of 7 unrelated tools. With only a 50K raw cap (thinner still after quality filters), splitting across postgresql/redis/aws-service topics that share almost no vocabulary would dilute retrieval-quality comparisons (dense vs BM25 vs hybrid only look meaningful when near-matches genuinely compete). Cloud-agnostic on purpose — k8s/docker skills transfer across AWS/Azure/GCP shops, so the demo isn't betting on one target company profile. Interview framing: "scoped deliberately to the highest-velocity failure domain in modern infra so retrieval depth (hybrid + rerank + RAGAS eval) could be pushed further, rather than spread thin." CI/CD, monitoring, and IaC breadth deferred to a documented v2 decision (see TODO.md), not folded in now |
| LLM | Qwen2.5-1.5B, run LOCALLY on CPU | Strong instruction-following for size; HF API as backup only (rate limits) |
| Vector store | ChromaDB | Local, free, simple |
| Embeddings | sentence-transformers/all-MiniLM-L6-v2 | Free, fast, runs locally |
| Sparse retrieval | BM25 (rank_bm25) | Keyword matching complements dense retrieval |
| Reranker | cross-encoder/ms-marco-MiniLM-L-6-v2 | Re-scores top-20 → returns top-5 |
| Corpus unit | One question (title+body) + its single best answer | Accepted answer, else highest-scored answer above threshold |
| Evaluation | RAGAS on ~100 manual test queries | Faithfulness, answer relevancy, hit rate |
| Backend | FastAPI | Production-standard API layer |
| Frontend | Streamlit | Fast to build, good enough for demo |
| Logging | SQLite | Logs query, retrieved chunks, latency |
| Deployment | HuggingFace Spaces | Free, gives a live public URL |
| Timeline | 5 weeks, ~2 hrs/day | Realistic alongside full-time Cognizant job |
| Branding | NEVER use "Claude" — use "AI assistant" or "agent" | Standing personal rule across all projects |

**Out of scope (hard line):** authentication, agents, fine-tuning, multiple LLMs,
fancy frontend, recency/version-based filtering (requires domain judgment — cut).

---

## 3. Quality filtering — the core engineering insight

In RAG, retrieval quality is capped by corpus quality. Stack Overflow is noisy
(duplicate questions, outdated/wrong answers, varying quality), so filtering happens
BEFORE indexing. All filters are signal-based (numbers/flags) — NO domain knowledge required.

Filters applied:
- Question score >= 5
- Answer score >= 3
- Keep answer if it is the accepted answer OR its score >= 10
- Drop closed/deleted/duplicate questions
- Trust community voting (score + acceptance) as the quality signal, not personal judgment

Defensible interview answer to "you don't know K8s, how do you ensure quality?":
"I rely on community voting signals — score and acceptance — rather than my own domain
judgment, which is more scalable and less biased."

---

## 4. Architecture (data flow)

OFFLINE (build once):
  Stack Overflow data (SEDE export, ~50K Q&A)
    -> Parser + quality filter (one best answer per question)
    -> Build two indexes: ChromaDB vectors + BM25

ONLINE (per query):
  User question (FastAPI + Streamlit)
    -> Hybrid retrieval (dense + BM25, top-20, from both indexes)
    -> Cross-encoder reranker (re-scores, keeps top-5)
    -> Qwen2.5-1.5B (local CPU, answers from context only)
    -> Grounded answer returned to user
    -> SQLite query log (query, chunks, latency)

SEPARATE (not in live path):
  RAGAS evaluation on ~100 manual test queries
    -> faithfulness, answer relevancy, hit rate
    -> proves hybrid + reranker beats dense-only

---

## 5. The SEDE query (Week 1 data pull)

Run at data.stackexchange.com against the Stack Overflow database, download CSV.

```sql
SELECT TOP 50000
    q.Id AS QuestionId, q.Title AS QuestionTitle, q.Body AS QuestionBody,
    q.Tags AS Tags, q.Score AS QuestionScore, q.ViewCount AS QuestionViews,
    a.Id AS AnswerId, a.Body AS AnswerBody, a.Score AS AnswerScore,
    CASE WHEN q.AcceptedAnswerId = a.Id THEN 1 ELSE 0 END AS IsAccepted
FROM Posts q
INNER JOIN Posts a ON a.ParentId = q.Id
WHERE q.PostTypeId = 1 AND a.PostTypeId = 2
  AND q.Score >= 5 AND a.Score >= 3
  AND q.ClosedDate IS NULL
  AND (q.Tags LIKE '%<kubernetes>%' OR q.Tags LIKE '%<docker>%'
    OR q.Tags LIKE '%<linux>%' OR q.Tags LIKE '%<nginx>%')
  AND (q.AcceptedAnswerId = a.Id OR a.Score >= 10)
ORDER BY q.Score DESC;
```

Note: returns multiple rows per question if several answers qualify. Collapse to
one-best-answer-per-question in the Python parsing step (clearer + testable there).

---

## 6. Folder structure

```
OpsRAG/
├── data/
│   ├── raw/
│   │   └── stackoverflow_devops.csv     # gitignored (large + reproducible)
│   └── clean/
│       └── opsrag_clean.parquet         # gitignored; 34,003 records
├── src/
│   ├── fetch_data.sql                   # the SEDE query (reproducibility path)
│   └── parse_data.py                    # clean/filter/dedupe -> parquet
├── notebooks/
├── requirements.txt
├── PROJECT-MEMORY.md
├── README.md
└── .gitignore        # contains: data/   (never commit raw data — large + reproducible)
```

Git: init Day 1, incremental commits with meaningful messages.

---

## 7. Five-week plan

| Week | Deliverable |
|---|---|
| 1 | Data collection + parsing pipeline. ~50K Q&A cleaned and chunked |
| 2 | Embeddings + ChromaDB + basic dense retrieval end-to-end |
| 3 | BM25 + hybrid + cross-encoder reranker. RAGAS eval setup + benchmarking |
| 4 | FastAPI + Streamlit + HF Spaces deployment + SQLite logging |
| 5 | README, architecture diagram, LinkedIn post with real metrics |

---

## 8. Metrics to capture (these go on the resume)

- Retrieval Hit Rate @5: dense-only vs hybrid (expect hybrid wins)
- Answer Faithfulness (RAGAS)
- Answer Relevancy (RAGAS)
- Latency: p50, p95
- Corpus size: number of documents indexed
- Chunking comparison results

---

## 9. Teaching contract

Concept-first before building each component. SRN understands WHY each piece exists
(why hybrid over dense-only, why cross-encoders for reranking, why chunk size matters)
— not just how to call the library. Every interview-probe question must have a real answer.

---

## 10. Status log

- [DECIDED] All architecture + stack decisions locked.
- [DONE] Week 1 tag scope narrowed 7 → 4 (kubernetes/docker/linux/nginx), 2026-07-20.
- [DONE] Week 1 data pipeline (2026-07-21, this machine): re-pulled 4-tag CSV = 49,261 rows / 34,091 unique Q; parser produced **34,003 clean records** -> `data/clean/opsrag_clean.parquet`. Accepted≠top-voted on 2,721 (~8%). Deps pinned in `requirements.txt` (lxml, pyarrow added). Old 50,100-row/7-tag work-laptop pull superseded.
- [DECIDED 2026-07-21] Keep 34,003 — do NOT raise `TOP` to chase 50K. Verified the query does NOT hit the 50K cap: min QuestionScore in the pull is 5 (= the `q.Score>=5` filter floor, 4,665 rows sit there), so 49,261 is the ENTIRE filtered universe. Raising `TOP 50000`→`70000` returns the identical rows (and SEDE caps exports at 50K anyway). The only ways to get more are (a) lower quality thresholds — rejected, poisons the corpus and contradicts the "quality-capped retrieval" thesis, or (b) broaden tags — that's the v2/500K decision, not now. 34K high-signal docs is the right corpus for the demo.
- [DONE] Week 1 closed: committed + pushed to GitHub (data stays local, encrypted build log deployed).
- [DONE 2026-07-21] Week 1 polish: parser now keeps `AnswerId` + `QuestionTitle` (clean parquet = QuestionId, AnswerId, QuestionTitle, q_text, a_text, Tags, QuestionScore, AnswerScore, IsAccepted, a_len) so RAG can cite `stackoverflow.com/a/{AnswerId}`; added `src/fetch_data.sql`; fixed notebook's hard-coded absolute path to relative. NOTE: scrubbing the old work-machine path from git history (force-push) is a separate step — confirm before rewriting public history.
- [NEXT] Week 2 — embeddings (all-MiniLM-L6-v2) + ChromaDB + first dense retrieval, concept-first.
