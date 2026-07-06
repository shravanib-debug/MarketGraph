# MarketGraph — Knowledge-Graph-Powered Trading Intelligence System

> A GraphRAG platform that builds a live knowledge graph of a sector (companies, executives, products, risk factors, supply-chain relationships) from SEC filings, earnings calls, and news — then answers multi-hop research questions and generates real-time exposure alerts that plain vector-based RAG structurally cannot produce.

---

## 1. Project overview

MarketGraph ingests public financial disclosures (10-K, 10-Q, 8-K, Form 4) and news for a set of ~18 large-cap technology / AI-infrastructure companies, extracts entities and relationships with an LLM, and stores them in a knowledge graph (Neo4j). On top of that graph it runs:

- **Community detection + hierarchical summarization** — so it can answer broad "what are the dominant risk themes this quarter" questions (this is what Microsoft's GraphRAG paper calls "global search").
- **An agentic query router** — decides per-question whether to do a narrow vector lookup, a graph traversal, or a global community-summary lookup, then synthesizes a cited answer plus the reasoning subgraph it used as evidence.
- **A real-time signal layer** — polls fresh news, diffs newly-extracted relationships against the existing graph, and when a *new* edge appears (e.g. a previously unseen supply deal), walks outward to find every company affected and emits a ranked alert.

The point of building this is to deeply understand the full stack behind production RAG systems: ingestion pipelines, LLM-based information extraction, graph databases, vector databases, agent orchestration, and evaluation — not just to call a vector-search API and call it a day.

## 2. Motivation

Plain vector RAG answers "what does the 10-K say about X" reasonably well. It cannot answer:

- "Which companies have *indirect* exposure to TSMC's Taiwan capacity, even if they never mention TSMC?" — requires walking supplier-of-supplier edges.
- "Show every executive who sits on the board of two or more companies in this set." — a pure graph query; there is no text chunk that contains this answer.
- "Summarize the dominant supply-chain risk themes across all 18 companies this quarter." — requires reasoning across the *whole* corpus, not the top-k most similar chunks.

GraphRAG exists because real enterprise knowledge is relational, not just textual. This project is the smallest version of that problem that's still genuinely hard: real public data, real multi-hop questions, real infrastructure trade-offs.

## 3. Features

- [ ] Automated ingestion of SEC EDGAR filings (10-K / 10-Q / 8-K / Form 4) for a configurable company universe
- [ ] LLM-based entity & relationship extraction with a typed schema (see `system_design.md`)
- [ ] Knowledge graph construction and incremental updates in Neo4j
- [ ] Vector index of document chunks for narrow factual lookup (Qdrant)
- [ ] Leiden community detection + LLM-generated community summaries (global search index)
- [ ] Agentic query router: local search / global search / multi-hop graph traversal
- [ ] Answer synthesis with inline citations and a returned "evidence subgraph"
- [ ] Real-time(ish) news polling, new-relationship detection, multi-hop impact propagation, ranked alerts
- [ ] Minimal web UI: ask questions, view the evidence subgraph, view the live alert feed
- [ ] Evaluation harness comparing GraphRAG vs. vector-only RAG on a hand-built question set
- [ ] Structured logging, basic observability, dockerized local deployment

## 4. High-level architecture

```
                         ┌──────────────────────────┐
                         │   SEC EDGAR / Earnings /  │
                         │      News sources         │
                         └─────────────┬─────────────┘
                                       │
                                       ▼
                     ┌─────────────────────────────────┐
                     │   Ingestion & Extraction Layer   │
                     │  (chunking, LLM entity/relation   │
                     │         extraction)               │
                     └────────────────┬────────────────┘
                                      │
                  ┌───────────────────┼───────────────────┐
                  ▼                                       ▼
       ┌─────────────────────┐                 ┌─────────────────────┐
       │   Knowledge Graph    │                 │   Vector Index       │
       │      (Neo4j)          │                 │      (Qdrant)        │
       └──────────┬───────────┘                 └──────────┬───────────┘
                  │                                         │
                  ▼                                         │
       ┌─────────────────────┐                              │
       │  Community Detection  │                            │
       │  + Summaries (Leiden)  │                           │
       └──────────┬───────────┘                             │
                  │                                         │
                  └───────────────────┬─────────────────────┘
                                      ▼
                     ┌─────────────────────────────────┐
                     │      Agentic Query Router         │
                     │  local search · global search ·    │
                     │        multi-hop traversal          │
                     └────────────────┬────────────────┘
                                      ▼
                     ┌─────────────────────────────────┐
                     │  Answer + citations + subgraph     │
                     └─────────────────────────────────┘

   (parallel, always-on loop)
                     ┌─────────────────────────────────┐
                     │  News poller (every 15-30 min)    │
                     └────────────────┬────────────────┘
                                      ▼
                     ┌─────────────────────────────────┐
                     │ Extraction → diff vs. graph        │
                     └────────────────┬────────────────┘
                                      ▼
                     ┌─────────────────────────────────┐
                     │ Multi-hop impact propagation       │
                     └────────────────┬────────────────┘
                                      ▼
                     ┌─────────────────────────────────┐
                     │   Ranked alert → dashboard/Slack   │
                     └─────────────────────────────────┘
```

## 5. Folder structure

```
marketgraph/
├── docs/
│   ├── README.md
│   ├── PROJECT_REQUIREMENTS.md
│   ├── ROADMAP.md
│   ├── LEARNING.md
│   └── SYSTEM_DESIGN.md
├── ingestion/
│   ├── edgar_client.py          # SEC EDGAR fetch + rate limiting
│   ├── news_client.py           # News API polling
│   ├── transcript_client.py     # Earnings call transcripts
│   └── chunker.py               # Document chunking
├── extraction/
│   ├── prompts/                 # Extraction prompt templates
│   ├── extractor.py             # LLM entity/relation extraction
│   └── schema.py                # Typed node/edge schema
├── graph/
│   ├── neo4j_client.py
│   ├── loader.py                # Triples -> Neo4j
│   ├── community_detection.py   # Hierarchical Leiden via graspologic
│   └── summarizer.py            # Community -> LLM summary
├── retrieval/
│   ├── vector_index.py          # Qdrant client
│   ├── local_search.py
│   ├── global_search.py
│   ├── multihop_search.py
│   └── router.py                # Agentic decision logic
├── signals/
│   ├── poller.py                # Scheduled news polling
│   ├── diff_engine.py           # New-edge detection
│   ├── propagation.py           # Multi-hop impact walk
│   └── alerting.py              # Slack/dashboard delivery
├── api/
│   ├── main.py                  # FastAPI app
│   └── routes/
├── ui/
│   └── (Streamlit or React app)
├── eval/
│   ├── question_set.yaml
│   ├── run_eval.py
│   └── metrics.py
├── tests/
├── docker-compose.yml
├── .env.example
└── requirements.txt
```

## 6. Screenshots / placeholders

> _Add screenshots here once the UI exists. Suggested shots for the resume / portfolio page:_
> - `docs/img/query-ui.png` — question box + answer + cited sources
> - `docs/img/subgraph-view.png` — evidence subgraph rendered for a multi-hop answer
> - `docs/img/alert-feed.png` — live alert dashboard
> - `docs/img/graph-overview.png` — full sector knowledge graph visualization

## 7. Complete tech stack

| Layer | Choice | Why |
|---|---|---|
| Language | Python 3.11+ | Ecosystem maturity for NLP/graph tooling |
| LLM | Claude or GPT-4-class model via API | Configurable via `LLM_PROVIDER` env var |
| Graph database | Neo4j (Community, Docker) | Industry-standard, great Cypher tooling, free |
| Vector database | Qdrant | Lightweight, dockerized, production-realistic |
| Community detection | `graspologic` | Provides hierarchical Leiden natively, as used by Microsoft's GraphRAG |
| Backend API | FastAPI | Async-friendly, typed, fast to build |
| Scheduling | APScheduler (MVP) → Celery + Redis (stretch) | Start simple, show you know the upgrade path |
| Frontend | Streamlit (MVP) → Next.js/React (stretch) | Ship fast first, polish later |
| Logging | `loguru` | Structured logs with minimal boilerplate |
| Testing | `pytest` | Standard |
| Containerization | Docker + docker-compose | One-command local spin-up |
| CI | GitHub Actions | Lint + test on push |
| Eval | Custom harness (+ optional RAGAS) | See `eval/` |

## 8. Data flow

1. **Ingest** — pull filings/transcripts/news for the company universe.
2. **Chunk** — split documents into LLM-context-sized passages, preserving section headers (e.g. "Risk Factors") as metadata.
3. **Extract** — LLM call per chunk returns typed entities and relationships (JSON, schema-validated).
4. **Load** — upsert nodes/edges into Neo4j; embed chunks into Qdrant.
5. **Summarize** — periodically re-run Leiden community detection over the graph, regenerate community summaries.
6. **Query** — user question → router picks a search strategy → evidence gathered → LLM synthesizes a cited answer.
7. **Monitor** — news poller repeats steps 2-4 on new articles only, diffs against the existing graph, and on a new edge, propagates impact and raises an alert.

## 9. Setup instructions

### Installation

```bash
git clone <your-repo-url>
cd marketgraph
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in API keys
docker-compose up -d   # starts Neo4j + Qdrant + Redis
```

### Running locally

```bash
# 1. Run the initial ingestion + graph build (one-time, ~30-60 min depending on company count)
python -m ingestion.run_full_ingest

# 2. Start the API
uvicorn api.main:app --reload

# 3. Start the signal poller (separate process)
python -m signals.poller

# 4. Start the UI
streamlit run ui/app.py
```

### Environment variables

```
# .env.example
LLM_PROVIDER=anthropic              # or openai
ANTHROPIC_API_KEY=
OPENAI_API_KEY=

NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=

QDRANT_URL=http://localhost:6333

NEWS_API_PROVIDER=marketaux         # or alphavantage
NEWS_API_KEY=

POLL_INTERVAL_MINUTES=20
COMPANY_UNIVERSE_FILE=config/companies.yaml

LOG_LEVEL=INFO
```

## 10. Future improvements

- Swap polling for a true streaming ingestion (Kafka/webhooks) once a paid news API is in budget
- Add temporal versioning to the graph (track how a risk-factor cluster evolves quarter over quarter)
- Multi-tenant support (separate graphs per sector/portfolio)
- Fine-tune a smaller, cheaper extraction model instead of calling a large LLM for every chunk
- Add a backtesting module: did graph-detected signals historically precede price moves?
- Proper auth, rate limiting, and multi-user support on the API

## 11. Resume-worthy highlights

Use these as a starting point for resume bullets once the project is built — fill in your actual numbers from the eval harness:

- Built an end-to-end GraphRAG system ingesting SEC filings, earnings transcripts, and news into a Neo4j knowledge graph, enabling multi-hop queries (e.g. transitive supply-chain exposure) that vector-only RAG cannot answer.
- Implemented an agentic retrieval router that dynamically selects between local vector search, global community-summary search, and graph traversal based on query intent, improving answer relevance by **X%** over a vector-only baseline (see `eval/`).
- Designed a real-time signal-detection pipeline that diffs incoming news against an existing knowledge graph and propagates multi-hop impact across **18** tracked companies, generating ranked exposure alerts.
- Ran a structured evaluation comparing GraphRAG vs. vector-RAG across **N** hand-labeled multi-hop questions, demonstrating a **X%** improvement in [faithfulness / answer correctness / citation accuracy].
