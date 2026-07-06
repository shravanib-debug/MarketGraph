# LEARNING.md — MarketGraph

This is the "don't just copy-paste, understand it" companion to the roadmap. For each concept below: what it is, why this project needs it, and what to actually go read/watch to understand it properly — not just well enough to make the code run.

---

## 1. RAG fundamentals (if you need a refresher)

**What it is:** Retrieval-Augmented Generation — instead of relying purely on what an LLM memorized during training, you retrieve relevant external documents at query time and feed them into the prompt as context.

**Why this project needs it:** Everything here is RAG; the graph is an upgrade to the *retrieval* half, not a replacement for the pattern.

**Go deep on:**
- The original RAG paper (Lewis et al., 2020) for the core idea
- Why naive top-k vector retrieval breaks down on multi-hop and aggregate questions — this is the gap GraphRAG fills

## 2. Embeddings and vector similarity search

**What it is:** Turning text into fixed-length numeric vectors such that semantically similar text ends up close together in vector space, then using nearest-neighbor search to find relevant chunks.

**Why this project needs it:** Powers local/narrow-fact search (Phase 4).

**Go deep on:**
- How embedding models are trained (contrastive learning, roughly: pull similar pairs together, push dissimilar pairs apart)
- Approximate nearest neighbor algorithms (HNSW specifically, since Qdrant uses it) — understand why exact nearest-neighbor doesn't scale and what HNSW trades off to get speed
- Chunking strategy trade-offs: fixed-size vs. recursive vs. semantic chunking, and why chunk boundaries can silently break retrieval quality

## 3. Knowledge graphs and property graph modeling

**What it is:** A graph database stores data as nodes (entities) and edges (relationships), both of which can carry arbitrary properties — closer to how you'd draw the problem on a whiteboard than a relational schema would be.

**Why this project needs it:** It's the entire point — multi-hop reasoning over real relationships.

**Go deep on:**
- Property graph model vs. RDF/triple stores (Neo4j is property-graph; know the distinction exists even though you're using Neo4j)
- Cypher query language: `MATCH`, `MERGE`, variable-length path patterns (`-[:SUPPLIES_TO*1..3]->`)
- Why `MERGE` with the right key is what makes graph writes idempotent — this trips up almost everyone the first time

## 4. Named entity recognition & relation extraction (via LLMs)

**What it is:** Identifying entities (people, companies, products) and the relationships between them in unstructured text. Classically a dedicated NLP task (spaCy, BERT-based NER models); this project does it via LLM prompting instead.

**Why this project needs it:** This is how raw filing/news text becomes graph triples.

**Go deep on:**
- Why structured/JSON-mode LLM output is harder to get reliably right than it looks (the model can still hallucinate a perfectly well-formatted but wrong answer)
- Few-shot prompting for extraction tasks — how examples in the prompt change extraction consistency
- The general concept of "schema-constrained generation" (some providers support true grammar-constrained decoding; understand the difference between that and "ask nicely and validate after")

## 5. Community detection (Leiden algorithm)

**What it is:** An algorithm that partitions a graph into densely-connected clusters ("communities") that are more connected internally than to the rest of the graph.

**Why this project needs it:** Powers "global search" — answering broad thematic questions by summarizing communities instead of searching the whole graph chunk by chunk.

**Go deep on:**
- Modularity as the optimization objective most community detection algorithms (including Louvain and Leiden) are trying to maximize
- Why Leiden was created as a fix to known issues in Louvain (specifically: Louvain can produce internally disconnected communities; Leiden guarantees connected communities and converges to better partitions)
- Resolution parameter — how it controls the size/number of communities you get, since the "right" granularity is a tuning choice, not a fixed truth

## 6. The GraphRAG pattern specifically

**What it is:** The general approach (popularized by Microsoft's GraphRAG paper) of building a knowledge graph from a corpus, detecting communities, summarizing them hierarchically, and answering queries via either local graph-grounded search or global map-reduce over community summaries.

**Why this project needs it:** It's the architecture this whole project implements a simplified version of.

**Go deep on:**
- Microsoft's GraphRAG paper and repo — read the actual local-search vs. global-search algorithm descriptions, not just summaries of them
- Where this project's version simplifies the original (flat instead of multi-level community hierarchy, smaller corpus, simpler entity resolution) — being able to articulate this in an interview is itself a signal of understanding

## 7. Agentic patterns / tool-use / orchestration

**What it is:** Giving an LLM a defined, limited decision space (e.g. "choose strategy A, B, or C") and letting it use that decision to drive control flow, rather than hardcoding a single fixed pipeline.

**Why this project needs it:** The query router (Phase 5) is exactly this — classify-then-dispatch.

**Go deep on:**
- Function calling / tool use as implemented by your LLM provider's API — read the actual API docs, not just a tutorial
- Why constraining the decision space (three named strategies, not "do whatever you think is best") makes agentic behavior debuggable
- The difference between "agentic" and "just an if/else with extra steps" — and why, for a router like this, a constrained decision is often *better* engineering, not a cop-out

## 8. RAG/LLM evaluation methodology

**What it is:** Measuring whether a RAG system's retrieval is relevant and whether its generated answers are correct and faithful to the retrieved evidence — separately, because a system can retrieve well and still generate badly, or vice versa.

**Why this project needs it:** Without it, "GraphRAG is better" is just an opinion. Phase 8 turns it into a number.

**Go deep on:**
- The retrieval-vs-generation split in RAG evaluation (precision/recall on retrieved sources vs. correctness/faithfulness of the final answer)
- "LLM-as-judge" evaluation — how it works, and its documented biases (e.g. verbosity bias, position bias) so you don't overclaim what your eval numbers mean
- RAGAS (or an equivalent framework) — even if you build your own simpler harness, understand what a standardized framework measures and why

## 9. Systems/infra concepts touched by this project

**What it is:** The "boring but load-bearing" half of the project — idempotency, scheduling, observability, containerization.

**Why this project needs it:** This is what separates "I called an LLM API" from "I built a system," and it's most of what a tech-lead interview will actually probe.

**Go deep on:**
- Idempotency in data pipelines — why "safe to re-run" has to be designed in, not bolted on
- Structured logging vs. print statements — what makes a log line actually useful when debugging a failure six steps into a pipeline
- The basics of what "observability" means beyond logging (metrics, and at a stretch, tracing) — you don't need a full OpenTelemetry setup for this project, but you should know what one would add
- Docker Compose fundamentals — service dependencies, healthchecks, volumes — enough to explain why your `docker-compose.yml` is structured the way it is, not just that it works

## 10. Reading list summary (priority order if time is tight)

1. Microsoft's GraphRAG paper (the single highest-leverage read for this whole project)
2. Neo4j's Cypher manual sections on `MERGE` and variable-length paths
3. Your LLM provider's structured-output/tool-use documentation
4. A primer on the Leiden algorithm (even a good blog post is fine — you need the intuition, not the proof)
5. A RAG evaluation overview (RAGAS docs are a reasonable starting point)
