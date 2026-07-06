# ROADMAP.md — MarketGraph

Target: a working, demoable system in 10-14 focused days. Phases are sequential but Phase 4 (graph layer) and Phase 2 (extraction) will iterate on each other — expect to revisit extraction prompts after seeing what the graph actually looks like.

Each phase lists what "done" means concretely, so you can't accidentally skip the hard part and move on.

---

## Phase 0 — Environment & data access setup

**Goal:** Prove you can pull real data and call your LLM provider before writing any pipeline code.

**Deliverables:**
- Working `.env` with all API keys
- A throwaway script that fetches one company's 10-K from EDGAR and prints the text
- A throwaway script that sends one chunk of that text to your LLM and prints a raw extraction
- Docker Compose file that brings up empty Neo4j + Qdrant + Redis

**Learning objectives:**
- SEC EDGAR's submissions API and rate limits
- Reading raw filing HTML/XBRL well enough to extract clean text
- Your LLM provider's API basics (structured/JSON output mode)

**Estimated time:** 0.5 day

**Prerequisites:** None

**Dependencies:** None — this unblocks everything else

**Expected output:** Two working scripts and a running `docker-compose up`

**Definition of done:** You can run one command and see real filing text and a real LLM response in your terminal, with all infra containers healthy.

**Risks:**
- EDGAR's HTML is messy (tables, inline XBRL tags) — text extraction quality affects everything downstream.
- Underestimating how much filing text is noise (legal boilerplate, table of contents).

**Common mistakes:**
- Hardcoding a single ticker/CIK instead of building the lookup from the start.
- Skipping rate-limit handling because "it's just a prototype" — you will get throttled later and have to retrofit it.

**Stretch goals:** Add a basic HTML-to-clean-text comparison between two extraction libraries (e.g. `BeautifulSoup` vs `trafilatura`) and pick the better one deliberately.

---

## Phase 1 — Ingestion pipeline

**Goal:** Reliably pull and store raw documents (filings, transcripts, news) for the full company universe.

**Deliverables:**
- `ingestion/edgar_client.py` — fetch 10-K/10-Q/8-K/Form 4 by ticker, with pagination and rate limiting
- `ingestion/transcript_client.py` — fetch earnings transcripts
- `ingestion/news_client.py` — fetch + poll recent news
- `ingestion/chunker.py` — split documents into chunks with section metadata preserved
- A `documents` table/store (even just structured JSON files or a lightweight SQLite table) tracking what's been ingested, with content hashes for dedup

**Learning objectives:**
- Designing idempotent ingestion (safe to re-run)
- Chunking strategy trade-offs (fixed-size vs. section-aware vs. semantic chunking)
- Basic ETL hygiene: separating "fetch raw" from "process" so a parsing bug doesn't force you to re-download everything

**Estimated time:** 1.5-2 days

**Prerequisites:** Phase 0 complete

**Dependencies:** None beyond Phase 0

**Expected output:** A local store of raw + chunked documents for all 18 companies, re-runnable without duplication

**Definition of done:** Running the ingestion script twice in a row produces zero duplicate documents, and you can point to a specific chunk and trace it back to a specific filing/article.

**Risks:**
- News API free-tier limits may force smaller batches or longer polling intervals than planned — design for this now, don't discover it later.
- Transcript availability varies in completeness; have a fallback (e.g. 8-K earnings press releases) for any company with gaps.

**Common mistakes:**
- Re-fetching everything on every run because dedup logic was an afterthought.
- Chunking purely by character count, losing the "this came from the Risk Factors section" metadata that later makes extraction much more accurate.

**Stretch goals:** Add a CLI flag to ingest a single company/document for fast iteration during extraction development.

---

## Phase 2 — Entity & relation extraction

**Goal:** Turn unstructured chunks into structured, schema-validated triples.

**Deliverables:**
- `extraction/schema.py` — typed Pydantic models for every node and edge type
- `extraction/prompts/` — extraction prompt template(s), with few-shot examples
- `extraction/extractor.py` — calls the LLM, parses/validates JSON output, retries on malformed output
- A small "golden set" of 10-15 chunks you've manually annotated with the entities/relations they *should* produce

**Learning objectives:**
- Structured output / JSON-mode prompting and its failure modes
- Designing a graph schema before you have a graph (this matters more than people expect)
- Why LLM extraction needs validation, retries, and a human-reviewed golden set — not just "looks right"

**Estimated time:** 2 days

**Prerequisites:** Phase 1 complete (need real chunks to extract from)

**Dependencies:** Schema design here directly shapes the graph in Phase 3 — expect to revise it once

**Expected output:** A function that takes a chunk and returns a list of validated (entity, relation, entity) triples with source attribution

**Definition of done:** Running the extractor against your golden set produces correct triples for at least 80% of hand-checked cases, and malformed LLM output is caught and logged, never silently written downstream.

**Risks:**
- Schema too granular → graph becomes noisy and hard to query. Too coarse → loses the multi-hop value that's the whole point of the project.
- Entity resolution (is "Microsoft" the same node as "Microsoft Corporation" and "MSFT"?) is a real research problem — scope it down deliberately (exact match + simple alias table) rather than trying to solve it generally.

**Common mistakes:**
- Designing the schema in isolation instead of starting from the actual example queries you want to answer (work backward from "which companies have indirect exposure to X" to "I need supplier edges that compose transitively").
- Not keeping a golden set, so extraction quality regresses silently when you tweak the prompt.

**Stretch goals:** Add a second extraction pass specifically for Form 4 (structured already, less LLM-dependent) vs. free text, to show you understand when LLM extraction is and isn't the right tool.

---

## Phase 3 — Knowledge graph construction

**Goal:** Load triples into Neo4j with deduplication, and be able to query it with Cypher.

**Deliverables:**
- `graph/neo4j_client.py` — connection management
- `graph/loader.py` — upsert logic (MERGE, not CREATE, with alias-aware matching)
- A handful of example Cypher queries answering your target questions directly (sanity check before building the agent layer)
- Basic graph visualization (Neo4j Browser or Bloom is fine for dev)

**Learning objectives:**
- Property graph modeling and Cypher fundamentals (`MATCH`, `MERGE`, variable-length paths)
- Why `MERGE` + careful key selection is what makes ingestion idempotent at the graph level
- How to think in graph traversals instead of joins

**Estimated time:** 1.5 days

**Prerequisites:** Phase 2 producing validated triples

**Dependencies:** Schema from Phase 2

**Expected output:** A populated graph you can explore visually and query directly with Cypher

**Definition of done:** You can write a Cypher query that answers "show me every executive on 2+ boards in this set" directly against the graph, with correct results you've spot-checked manually.

**Risks:**
- Without careful `MERGE` keys, re-running ingestion creates duplicate nodes that quietly corrupt every downstream query.
- Variable-length path queries can get slow without indexes — add indexes on your key lookup properties (ticker, name) early.

**Common mistakes:**
- Treating the graph as a dumping ground for every extracted fact instead of designing for the queries you actually need.
- Forgetting to index lookup properties, then being confused why everything "got slow" once the graph grew.

**Stretch goals:** Add a lightweight admin query (`/graph/stats`) returning node/edge counts by type, useful for both debugging and your observability story later.

---

## Phase 4 — Vector index, community detection, and summarization

**Goal:** Build the "global search" layer — the part that makes broad, thematic questions answerable.

**Deliverables:**
- `retrieval/vector_index.py` — embed and store chunks in Qdrant
- `graph/community_detection.py` — run Leiden over the graph's projection, assign community IDs
- `graph/summarizer.py` — for each community, gather its nodes/edges and have the LLM write a summary
- Stored community summaries (in Neo4j as a node property, or a separate store)

**Learning objectives:**
- Embeddings and vector similarity search basics
- Graph community detection (what Leiden actually does, why it's preferred over older methods like Louvain for this use case)
- Why "global search" in GraphRAG is fundamentally a map-reduce over community summaries, not a bigger top-k

**Estimated time:** 1.5-2 days

**Prerequisites:** Phase 3 (need a populated graph to detect communities in)

**Dependencies:** Graph structure quality directly determines community quality — if Phase 3's graph is thin, communities will be meaningless

**Expected output:** A vector index for local search, plus a hierarchy of community summaries for global search

**Definition of done:** You can manually inspect 3-4 communities and confirm they correspond to something a human would recognize as a real cluster (e.g. "AI chip supply chain companies"), not an arbitrary graph partition.

**Risks:**
- Small graphs (only 18 companies) may produce too few/too large communities to be interesting — you may need to lower the resolution parameter or accept a shallower hierarchy than the original GraphRAG paper uses.

**Common mistakes:**
- Re-embedding documents that haven't changed (wastes money — cache by content hash).
- Summarizing communities once and never refreshing them as the graph grows, leading to stale "global" answers.

**Stretch goals:** Build the hierarchical version (communities of communities) like the original Microsoft GraphRAG paper, not just one flat level.

---

## Phase 5 — Agentic query router and retrieval strategies

**Goal:** The core "intelligence" layer — given a question, pick the right strategy and produce a cited answer.

**Deliverables:**
- `retrieval/router.py` — classifies a question as local / global / multi-hop
- `retrieval/local_search.py`, `global_search.py`, `multihop_search.py` — one implementation per strategy
- Answer synthesis step that attaches citations and the evidence subgraph

**Learning objectives:**
- Agentic patterns: tool selection, structured decision-making, and why this is different from a fixed pipeline
- Designing prompts that force the model to ground its answer in retrieved evidence rather than its own prior knowledge
- The actual mechanics of multi-hop traversal as a retrieval strategy (not just "ask the graph database a deeper query," but how you turn a traversal into LLM-consumable context)

**Estimated time:** 2 days

**Prerequisites:** Phases 3 and 4 complete

**Dependencies:** All retrieval strategies depend on the graph and vector index being populated and reasonably correct

**Expected output:** A function `answer(question: str) -> AnswerWithEvidence` that works end-to-end for your three target question types

**Definition of done:** Each of your four example questions (from `README.md` motivation section) produces a correct, cited answer, and you can show *which* strategy the router picked for each and why.

**Risks:**
- Misclassification (router picks local search for a question that needed multi-hop) silently produces a confident but wrong/incomplete answer — add a fallback or confidence check.
- Without a token/cost budget on traversal depth, a multi-hop query can explode combinatorially on a denser graph.

**Common mistakes:**
- Letting the LLM "decide" everything with no constraints, producing inconsistent routing — give it a strict, small decision space.
- Forgetting to cap traversal depth/breadth, leading to slow or enormous evidence sets.

**Stretch goals:** Add a "router confidence" score and a fallback path that tries a second strategy if the first produces low-evidence results.

---

## Phase 6 — API and minimal UI

**Goal:** Make the system usable by someone other than you, from a terminal.

**Deliverables:**
- `api/main.py` — FastAPI app exposing `/query`, `/companies`, `/graph/subgraph`, `/health`
- A minimal Streamlit (or React) UI: question box, answer + citations, rendered evidence subgraph

**Learning objectives:**
- REST API design basics (status codes, request/response schemas, error handling)
- Rendering a graph in a UI (even a simple force-directed layout)

**Estimated time:** 1-1.5 days

**Prerequisites:** Phase 5 working as a callable function

**Dependencies:** None beyond Phase 5's `answer()` function

**Expected output:** A running local app you can demo by typing a question and seeing a real answer

**Definition of done:** Someone unfamiliar with the code can run `docker-compose up` + one UI command and ask a question successfully.

**Risks:**
- Underestimating how fiddly graph rendering libraries can be — budget time or fall back to a simple node/edge list view if a visual graph proves too time-consuming.

**Common mistakes:**
- Building the full React app before validating the underlying retrieval actually works — always demo via API/CLI first, UI second.

**Stretch goals:** Add a slider/toggle to force a specific retrieval strategy, useful for demoing the router's behavior to an interviewer.

---

## Phase 7 — Real-time signal/alert layer

**Goal:** The "trading" differentiator — detect new relationships and propagate impact.

**Deliverables:**
- `signals/poller.py` — scheduled news fetch (APScheduler)
- `signals/diff_engine.py` — compares newly-extracted triples against the existing graph, flags genuinely new edges
- `signals/propagation.py` — multi-hop walk from a new edge to find affected companies
- `signals/alerting.py` — formats and delivers a ranked alert (dashboard feed and/or Slack webhook)

**Learning objectives:**
- Scheduled job design (idempotency across runs, tracking "last processed" state)
- Designing a "diff" against a graph rather than a flat dataset
- Basic materiality ranking (even a simple heuristic — number of affected companies, hop distance — is fine; document it as a heuristic, not a model)

**Estimated time:** 1.5-2 days

**Prerequisites:** Phases 1-5 complete (reuses the same extraction and graph-query machinery)

**Dependencies:** Extraction quality and graph structure quality directly determine signal quality

**Expected output:** A running poller that, given a real news event affecting your tracked companies, produces a correct alert with the right affected-company list

**Definition of done:** You can manually inject a synthetic "new relationship" article and watch the system correctly detect it as new, propagate to the right neighbors, and generate an alert — end to end, automatically.

**Risks:**
- False positives from extraction noise (the LLM "discovers" a relationship that was actually already known but phrased differently) — needs alias-aware diffing, not exact string matching.
- Free-tier news API rate limits constrain how "real-time" this can honestly be — document the actual latency rather than overstating it.

**Common mistakes:**
- Treating every new mention as a new edge instead of checking if it's actually new information vs. a re-statement of something already in the graph.
- No backoff/retry handling for the scheduled job, so one bad cycle silently breaks all future cycles.

**Stretch goals:** Add a simple historical backtest: for past known events, would this pipeline have caught them, and how quickly?

---

## Phase 8 — Evaluation framework

**Goal:** Replace "it feels like it works" with actual numbers you can put on a resume.

**Deliverables:**
- `eval/question_set.yaml` — 20-30 hand-written questions spanning local/global/multi-hop, each with a reference answer or required facts
- `eval/run_eval.py` — runs both your GraphRAG system and a vector-only-RAG baseline (same LLM, no graph) against the question set
- `eval/metrics.py` — retrieval precision/recall against known-correct sources, plus answer correctness (LLM-as-judge or manual scoring), faithfulness (does the answer only assert what's in the evidence?)

**Learning objectives:**
- Why you need a baseline, not just a system, to claim an improvement
- RAG evaluation methodology: retrieval metrics vs. generation metrics vs. end-to-end correctness
- LLM-as-judge evaluation, and its known biases/limitations

**Estimated time:** 1.5 days

**Prerequisites:** A working GraphRAG system (Phase 6) and the ability to quickly build a vector-only baseline by disabling the graph path in the router

**Dependencies:** Question set quality determines whether your eval numbers mean anything — write these carefully, don't auto-generate them blindly

**Expected output:** A table comparing GraphRAG vs. vector-only RAG on your question set, by question type

**Definition of done:** You have specific numbers (not vibes) showing GraphRAG outperforms vector-only RAG specifically on multi-hop and global questions, and you understand and can explain any cases where it doesn't.

**Risks:**
- Cherry-picked question sets that only favor your system aren't credible — deliberately include some local/simple questions where you expect both approaches to tie.

**Common mistakes:**
- Skipping the baseline entirely and only reporting GraphRAG's raw performance — this is the single most common mistake that makes a resume claim unconvincing to a technical interviewer.

**Stretch goals:** Add RAGAS or a similar framework for standardized faithfulness/relevance scoring alongside your custom metrics.

---

## Phase 9 — Observability, testing, deployment, polish

**Goal:** Make it look and behave like production software, not a notebook.

**Deliverables:**
- Structured logging across every module (`loguru`)
- `tests/` with unit tests for schema validation, dedup logic, and router classification, plus one integration test
- `docker-compose.yml` finalized for one-command local startup
- README polish: screenshots, accurate setup instructions verified by a clean clone

**Learning objectives:**
- What "observability" actually means in a small system (structured logs + basic metrics, not necessarily a full Prometheus/Grafana stack)
- Writing tests for a system with LLM calls in it (mock the LLM client, test the logic around it)

**Estimated time:** 1.5 days

**Prerequisites:** All prior phases functionally complete

**Dependencies:** None new

**Expected output:** A repo a stranger could clone, configure, and run successfully on the first try

**Definition of done:** A clean `git clone` + documented setup steps results in a working system with no undocumented manual steps.

**Risks:** Polish phases tend to get cut short under time pressure — protect at least half a day for this, it's what an interviewer actually sees first.

**Common mistakes:** Writing tests that mock so much they don't test anything real; writing a README that describes the system you intended to build rather than the one you actually built.

**Stretch goals:** GitHub Actions CI running lint + tests on every push; a basic `/metrics` endpoint exposing counts for a future Grafana dashboard.

---

## Stretch goals (beyond the 1-2 week core)

- Cloud deployment (Fly.io / AWS ECS) with a live demo URL
- Swap APScheduler polling for a proper event-driven pipeline (webhooks where available, message queue for fan-out)
- Multi-tenant graphs (one per sector/portfolio)
- Fine-tune or distill a smaller extraction model to cut LLM cost
- Historical backtesting module connecting graph-detected signals to subsequent price movement
- Hierarchical (multi-level) community summaries, matching the full Microsoft GraphRAG design
