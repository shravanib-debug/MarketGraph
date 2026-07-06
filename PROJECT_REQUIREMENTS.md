# PROJECT_REQUIREMENTS.md — MarketGraph

## 1. Functional requirements

The system MUST be able to:

**Ingestion**
- FR-1: Pull 10-K, 10-Q, 8-K, and Form 4 filings for a configurable list of tickers from SEC EDGAR.
- FR-2: Pull earnings call transcripts for the same company universe.
- FR-3: Poll a news API on a configurable interval and retrieve new articles mentioning tracked companies.
- FR-4: Deduplicate documents already ingested (by accession number / article ID / content hash).

**Extraction**
- FR-5: Extract a typed set of entities (Company, Person, Product, RiskFactor, Event) and relationships (SUPPLIES_TO, COMPETES_WITH, BOARD_MEMBER_OF, SUBSIDIARY_OF, EXPOSED_TO_RISK, PARTNERS_WITH, MENTIONED_IN) from each document chunk.
- FR-6: Validate extracted output against a schema before writing to the graph; reject/flag malformed extractions rather than silently corrupting the graph.
- FR-7: Attribute every extracted fact back to its source document and a specific text span, for citation purposes.

**Graph & retrieval**
- FR-8: Upsert extracted entities/relationships into Neo4j without creating duplicate nodes for the same real-world entity (basic entity resolution — at minimum, exact + fuzzy name matching).
- FR-9: Maintain a vector index of document chunks for narrow factual retrieval.
- FR-10: Periodically run community detection over the graph and generate an LLM summary per community.
- FR-11: Given a natural-language question, classify it (local / global / multi-hop) and route to the matching retrieval strategy.
- FR-12: For multi-hop questions, execute a graph traversal of configurable depth (default depth 2-3) and return the path(s) used.
- FR-13: Synthesize a final answer that cites specific source documents and includes the evidence subgraph (node/edge list) used to produce it.

**Signal layer**
- FR-14: On each polling cycle, extract entities/relationships from new articles and diff them against the existing graph.
- FR-15: When a new edge is detected that did not exist before, identify all graph nodes within N hops of that edge.
- FR-16: Generate a ranked alert (by estimated materiality) describing the new relationship and the companies affected.
- FR-17: Deliver alerts to at least one channel (dashboard feed and/or Slack webhook).

**Interface**
- FR-18: Provide a query interface (UI and/or API) where a user can ask a question and see the answer, citations, and evidence subgraph.
- FR-19: Provide a view of the live alert feed.
- FR-20: Provide an admin/manual trigger to re-run ingestion for a specific company or document.

## 2. Non-functional requirements

**Performance**
- NFR-1: A single query (local search) should return in under ~5 seconds end-to-end on a local dev machine.
- NFR-2: Multi-hop/global queries may take longer (target under ~20 seconds) but must show a loading state, not silently hang.

**Scalability**
- NFR-3: The ingestion pipeline must process documents in batches, not one-by-one with blocking I/O, so the company universe can grow from 18 to 100+ without a rewrite.
- NFR-4: Graph writes should be idempotent (safe to re-run ingestion without creating duplicates).

**Reliability**
- NFR-5: A failure extracting one document must not crash the whole ingestion run — log and continue.
- NFR-6: The signal poller must recover gracefully from a missed cycle (e.g. API outage) without losing track of "last successfully processed" state.

**Latency**
- NFR-7: News-to-alert latency should be bounded by the polling interval plus processing time; this should be explicitly documented (this project does not claim true real-time/streaming).

**Security**
- NFR-8: API keys and credentials must never be committed to source control (`.env` in `.gitignore`, `.env.example` checked in).
- NFR-9: Any LLM call that processes external/untrusted text (news articles) must not allow that text to be interpreted as instructions to the system (basic prompt-injection hygiene — e.g. clearly delimiting untrusted content, not granting the extraction step any tool-execution capability).
- NFR-10: If exposed beyond localhost, the API must have basic rate limiting and auth (even a simple API key check is acceptable for a portfolio project).

**Maintainability**
- NFR-11: Extraction prompts, schema definitions, and retrieval strategies must live in dedicated, documented modules — not inlined ad hoc throughout the codebase.
- NFR-12: Configuration (company universe, polling interval, model choice) must be externalized, not hardcoded.

**Observability**
- NFR-13: Every pipeline stage (ingest, extract, load, retrieve, alert) must emit structured logs with enough context to trace a single document or query through the system.
- NFR-14: Track and expose basic metrics: documents ingested, extraction failures, graph node/edge counts, query latency, alerts generated.

**Testing**
- NFR-15: Unit tests for the extraction schema validator, the graph loader's deduplication logic, and the query router's classification logic.
- NFR-16: At least one integration test that runs a small fixture document through the full ingest → graph → query pipeline.

**Deployment**
- NFR-17: The full stack must be runnable locally with a single `docker-compose up`.
- NFR-18: A documented (even if not executed) path to cloud deployment should exist (see `SYSTEM_DESIGN.md`).

**Cost considerations**
- NFR-19: Extraction is the dominant cost driver (one LLM call per chunk). The design must support batching and/or caching to avoid re-extracting unchanged documents.
- NFR-20: Document an estimated cost-per-document and total project cost in `SYSTEM_DESIGN.md` so the trade-off is explicit, not hidden.

## 3. User stories

- **As a financial analyst**, I want to ask "which companies have indirect exposure to TSMC's Taiwan capacity" and get an answer with the actual supplier chain shown, so I don't have to manually cross-reference a dozen filings.
- **As an analyst**, I want a quarterly summary of the dominant risk themes across my tracked companies, so I can prepare a sector briefing without reading every 10-K myself.
- **As an investor**, I want to be alerted when a new, previously-unseen relationship appears between companies I track (e.g. a new supply deal), so I can evaluate exposure before it's widely priced in.
- **As an investor**, I want every alert to explain *why* it was generated (the evidence subgraph), so I don't have to blindly trust a black-box signal.
- **As a researcher**, I want to trace the causal chain of statements/risk factors that explain a stock's move after an earnings call, so I can validate or challenge the market's reaction.
- **As a researcher**, I want to compare GraphRAG's answers against a vector-only RAG baseline on the same questions, so I can quantify when the graph actually helps.
- **As a developer extending this system**, I want a clearly documented schema and modular retrieval strategies, so I can add a new entity type or a new search strategy without touching unrelated code.
- **As a developer**, I want ingestion to be idempotent and resumable, so I can re-run it after a crash without duplicating graph data or re-paying for extraction.
