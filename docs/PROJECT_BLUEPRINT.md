# Parenting AI Assistant 2.0

This repository has been upgraded from a single-file RAG demo into a portfolio-grade AI engineering platform skeleton aligned to GenAI, backend, MLOps, and AI infrastructure internship expectations.

## Production Architecture

### High-level design

```mermaid
flowchart LR
    User["Parent / Admin User"] --> UI["Streamlit or Web Client"]
    UI --> Nginx["Nginx Reverse Proxy + TLS"]
    Nginx --> Flask["Flask API Service"]
    Flask --> Auth["JWT + RBAC + Rate Limiting"]
    Flask --> Orchestrator["Agent Orchestrator"]
    Orchestrator --> Rewrite["Query Rewriter Agent"]
    Orchestrator --> Retrieve["Retrieval Agent"]
    Orchestrator --> Generate["Response Generator Agent"]
    Orchestrator --> Verify["Answer Verification Agent"]
    Orchestrator --> Safety["Safety Agent"]
    Retrieve --> Vector["FAISS / Qdrant Vector Store"]
    Retrieve --> Hybrid["Lexical + Semantic Hybrid Search"]
    Vector --> Docs["Chunked Parenting Documents"]
    Flask --> DB["MySQL / SQLite Repository"]
    Flask --> Metrics["Prometheus Metrics Endpoint"]
    Metrics --> Grafana["Grafana Dashboard"]
    Docs --> S3["S3 Versioned Raw + Processed Data"]
    DB --> RDS["AWS RDS MySQL"]
```

### Request sequence

```mermaid
sequenceDiagram
    participant U as User
    participant API as Flask API
    participant A as Agent Orchestrator
    participant R as Retrieval Pipeline
    participant L as Groq / Llama 3
    participant DB as MySQL

    U->>API: POST /ask
    API->>API: JWT validation + rate limit + prompt-injection guard
    API->>A: run(query)
    A->>A: rewrite query
    A->>R: hybrid retrieve + rerank
    R-->>A: grounded chunks
    A->>L: generate grounded answer
    L-->>A: draft answer
    A->>A: verify faithfulness + safety
    A-->>API: answer + citations + trace
    API->>DB: store query, metrics, feedback hooks
    API-->>U: response JSON
```

### Deployment diagram

```mermaid
flowchart TB
    Internet["Internet"] --> ALB["AWS EC2 + Nginx"]
    ALB --> API["Docker: Flask API"]
    API --> Qdrant["Docker or Managed Qdrant"]
    API --> RDS["AWS RDS MySQL"]
    API --> S3["AWS S3 data lake"]
    API --> CW["CloudWatch Logs / Alarms"]
    Prom["Prometheus"] --> API
    Graf["Grafana"] --> Prom
```

### Database schema diagram

```mermaid
erDiagram
    USERS ||--o{ CONVERSATIONS : owns
    USERS ||--o{ QUERIES : submits
    CONVERSATIONS ||--o{ QUERIES : contains
    QUERIES ||--o{ FEEDBACK : receives
    QUERIES ||--o{ METRICS : records

    USERS {
      string id PK
      string email
      string name
      string role
      string password_hash
      datetime created_at
    }
    CONVERSATIONS {
      string id PK
      string user_id FK
      string title
      datetime created_at
    }
    QUERIES {
      string id PK
      string conversation_id FK
      string user_id FK
      text query_text
      text rewritten_query
      text answer_text
      json citations_json
      json verification_json
      datetime created_at
    }
    FEEDBACK {
      string id PK
      string query_id FK
      int rating
      text comment
      datetime created_at
    }
    METRICS {
      string id PK
      string query_id FK
      string metric_name
      json metric_value_json
      datetime created_at
    }
```

## What Changed

### Before
- Single `app.py` endpoint with inline Groq call.
- Flat FAISS lookup with no auth, safety, or observability.
- No separation of API, retrieval, data, evaluation, persistence, or deployment concerns.
- MySQL logging was hard-coded and not portable.

### After
- Package-based service architecture under `parenting_ai/`.
- Agentic workflow: rewrite, retrieve, generate, verify, safety.
- JWT-style bearer auth, RBAC, request throttling, prompt-injection guardrails.
- Repository layer with portable SQLite dev mode and MySQL production schema.
- Evaluation hooks for faithfulness, context relevance, latency, and feedback.
- Monitoring endpoint compatible with Prometheus and Grafana.
- Docker Compose topology for API, MySQL, Prometheus, Grafana, and Nginx.
- Fine-tuning dataset exporter for JSONL instruction data.

## Production Folder Structure

```text
parenting-ai-assistant/
+-- app.py
+-- Dockerfile
+-- docker-compose.yml
+-- parenting_ai/
¦   +-- api/
¦   +-- agents/
¦   +-- auth/
¦   +-- data/
¦   +-- evaluation/
¦   +-- generation/
¦   +-- monitoring/
¦   +-- repositories/
¦   +-- retrieval/
¦   +-- security/
¦   +-- services/
¦   +-- vectorstores/
¦   +-- app.py
¦   +-- config.py
¦   +-- extensions.py
+-- scripts/
+-- sql/
+-- docs/
+-- tests/
```

## API Design

### `POST /signup`
Request:
```json
{"name":"Aditi","email":"aditi@example.com","password":"StrongPass123"}
```

### `POST /login`
Response:
```json
{"access_token":"...","token_type":"bearer","user":{"role":"admin"}}
```

### `POST /ask`
Headers:
```text
Authorization: Bearer <token>
```
Request:
```json
{"query":"How much should a 3 month old sleep?"}
```
Response fields:
- `answer`
- `citations`
- `retrieved_documents`
- `agent_trace`
- `latency_ms`

### `POST /feedback`
Request:
```json
{"query_id":"uuid","rating":5,"comment":"Helpful and grounded"}
```

### `GET /health`
- Liveness and document-count signal.

### `GET /metrics`
- JSON summary by default.
- Prometheus plaintext when `?format=prometheus` is used.

### `GET /admin`
- Admin-only operational counts.

## Agentic AI Workflow

1. Query Rewriter Agent normalizes ambiguous user text and appends controlled expansion terms.
2. Retrieval Agent performs hybrid search using semantic FAISS similarity plus lexical overlap and reranks the top chunks.
3. Response Generator Agent calls Groq Llama 3 when enabled, otherwise uses a deterministic fallback summary for local demos.
4. Answer Verification Agent estimates grounding and hallucination risk from context overlap.
5. Safety Agent blocks prompt injection patterns and marks answers that require a medical disclaimer.

## Vector DB Recommendation

### Current code path
- Local development uses FAISS because it is lightweight and fast for a single-node demo.

### Production recommendation
- Replace FAISS with Qdrant for Parentune-style production deployment.

### Why Qdrant over FAISS
- Qdrant provides persistence, metadata filtering, horizontal scaling, REST/gRPC APIs, and operational visibility.
- FAISS is excellent for local prototypes and offline indexing but weak for distributed production workloads.
- Chroma is easier for small teams, but Qdrant is usually stronger for observability, filtering, and service deployment.

## Data Pipeline Design

### Collection
- Supported raw inputs: PDF, DOCX, TXT, CSV, expert parenting articles, community FAQs, pediatric care handbooks.
- Store raw versions in S3 with dataset version tags like `v2026_06_20`.

### Cleaning
- Remove boilerplate, duplicate headers, broken OCR fragments, tracking links, and HTML residue.
- Normalize whitespace, unicode, section headings, and bullet continuity.

### Chunking
- Use semantic chunking with 300-600 tokens and 10-15% overlap.
- Preserve metadata: `source`, `title`, `author`, `topic`, `age_group`, `review_status`, `version`.

### Embeddings
- Baseline: `all-MiniLM-L6-v2`.
- Upgrade path: `bge-small-en-v1.5` or `multilingual-e5-base` if multilingual support matters.

### Indexing and versioning
- Maintain `document_version`, `embedding_version`, `chunking_version`, and `index_version`.
- Rebuild indexes on each approved corpus release and log retrieval benchmark deltas.

## Fine-Tuning Readiness

### Dataset schema
```json
{"instruction":"Answer the parenting question using grounded evidence.","context":"...","response":"...","metadata":{"topic":"sleep"}}
```

### Exporter
- Implemented in `scripts/export_finetuning_dataset.py`.
- Output: `data/finetuning_dataset.jsonl` and `data/document_manifest.csv`.

### LoRA / QLoRA plan
- Base model candidates: Llama 3 8B Instruct, Mistral 7B Instruct, Phi-3 Medium.
- Use PEFT + bitsandbytes for QLoRA on a single GPU workflow.
- Keep a held-out evaluation set with safety and faithfulness checks before promotion.

### Training pipeline stages
1. Curate expert-reviewed responses.
2. Deduplicate near-identical samples.
3. Split train, validation, and safety stress-test sets.
4. Tune with LoRA adapters.
5. Evaluate against baseline RAG using factuality and latency tradeoffs.

## Evaluation Framework

### Offline metrics
- Recall@K
- Precision@K
- Faithfulness
- Context relevance
- Hallucination risk bucket
- End-to-end latency

### Online metrics
- Query success rate
- User feedback score
- Conversation completion rate
- Escalation rate for safety-sensitive answers

### Benchmark plan
- Build 100 curated parenting questions across sleep, feeding, tantrums, development, fever, and screen time.
- Label gold chunks and expected answer properties.
- Store benchmark runs by `experiment_id`.

## MLOps Design

### Experiment tracking
- Track prompt version, model version, embedding version, retrieval config, and benchmark scores.
- Recommended tooling: MLflow or Weights & Biases.

### Versioning
- Dataset: DVC or LakeFS.
- Model: MLflow Model Registry or Hugging Face private repo.
- Index: store snapshot metadata and build hashes in S3.

### CI/CD
- `pytest`
- lint and format checks
- build Docker image
- run smoke tests against `/health`
- deploy to staging EC2
- approval gate to production

### Monitoring and alerting
- Prometheus for metrics scraping.
- Grafana dashboards for latency, success rate, and feedback.
- CloudWatch alarms for 5xx spikes, CPU saturation, disk pressure, and container restarts.

## Security Design

- JWT bearer auth implemented in code.
- RBAC for `admin` vs `user`.
- Simple per-minute rate limiting implemented in-memory; move to Redis for production.
- Prompt injection detection blocks common override phrases.
- Add request schema validation, secrets rotation, TLS, and WAF rules in production.

## AWS Deployment Plan

1. EC2 hosts Dockerized Flask API, Prometheus, Grafana, and Nginx.
2. RDS MySQL stores users, queries, feedback, and metrics.
3. S3 stores raw documents, processed chunks, manifests, and evaluation datasets.
4. CloudWatch collects logs, alarms, and EC2/container health events.
5. ACM + Nginx terminate HTTPS.
6. Optional Qdrant can run on a dedicated EC2 instance or managed Kubernetes later.

## 7-Day Implementation Roadmap

### Day 1
- Refactor to package architecture.
- Add auth, repositories, and core API contracts.

### Day 2
- Implement agent orchestration, hybrid retrieval, citations, and reranking.

### Day 3
- Add data ingestion metadata extraction, dataset export, and corpus version manifest.

### Day 4
- Add evaluation benchmark harness, offline metrics, and feedback capture.

### Day 5
- Add Prometheus metrics, Grafana dashboards, structured logs, and alerting hooks.

### Day 6
- Harden deployment with Docker Compose, Nginx, EC2 topology, and MySQL migration scripts.

### Day 7
- Run benchmark comparisons, polish docs, prepare resume bullets, and rehearse interview demos.

## Resume Bullets

- Built a production-style parenting AI assistant using Flask, FAISS, Groq Llama 3, SQLite/MySQL, and Docker with an agentic RAG workflow for query rewriting, hybrid retrieval, grounded generation, and answer verification.
- Designed JWT-secured REST APIs with RBAC, prompt-injection guardrails, rate limiting, feedback capture, and admin observability endpoints to simulate a real AI platform backend.
- Implemented retrieval evaluation hooks for faithfulness, context relevance, latency, and user feedback, and prepared fine-tuning-ready JSONL datasets for future LoRA/QLoRA experiments.
- Created deployment-ready infrastructure artifacts for Nginx, Prometheus, Grafana, Docker Compose, and AWS EC2/RDS/S3 architecture to demonstrate production-readiness beyond model prototyping.

## Interview Questions and Answers

1. Q: Why use RAG for parenting assistance? A: Parenting advice must be grounded, updateable, and source-aware, so RAG reduces hallucinations and lets us refresh knowledge without retraining the LLM.
2. Q: Why add a query rewriter agent? A: Parents ask vague questions, so rewriting improves retrieval recall by making the query more explicit and retrieval-friendly.
3. Q: Why hybrid search instead of pure semantic search? A: Hybrid search combines semantic similarity with lexical precision, which improves exact-topic retrieval for short health and age-related questions.
4. Q: Why not use FAISS in production? A: FAISS is great locally but lacks first-class persistence, filtering, and service operations, so Qdrant is a better production vector database choice.
5. Q: How do you measure retrieval quality? A: I track Recall@K and Precision@K against labeled gold chunks and compare variants across embedding and reranking experiments.
6. Q: How do you detect hallucinations? A: I estimate answer-to-context overlap, add answer verification heuristics, and combine that with user feedback and benchmark reviews.
7. Q: Why store citations? A: Citations make the answer auditable and improve trust, debugging, and evaluator productivity.
8. Q: How would you support multi-turn chat? A: Store compact conversation memory, summarize older turns, and inject only the most relevant conversation state into the context window.
9. Q: How do you keep latency low? A: Smaller embedding models, top-K tuning, cached indexes, efficient reranking, and optionally async generation workers.
10. Q: What does the safety agent do? A: It blocks prompt-injection patterns and flags medically sensitive answers that need stronger disclaimers or escalation.
11. Q: Why keep SQLite in code if the target is MySQL? A: SQLite enables fast local demos and tests, while the schema and deployment artifacts show how the same design maps to MySQL in production.
12. Q: What is context relevance? A: It measures how aligned the retrieved chunks are to the rewritten question, which helps diagnose retrieval drift even when generation still sounds fluent.
13. Q: How would you version datasets? A: I would version raw inputs, cleaned corpora, chunk manifests, and embedding/index snapshots separately using DVC or S3 metadata.
14. Q: How do you prepare for fine-tuning? A: I export instruction, context, response triples in JSONL so we can train LoRA adapters after collecting expert-reviewed answers.
15. Q: What is the main difference between prompt engineering and fine-tuning here? A: Prompt engineering changes inference behavior immediately, while fine-tuning changes the model’s learned behavior and needs a governed dataset pipeline.
16. Q: Why do you need an admin endpoint? A: It gives operational visibility into dataset size, query traffic, and annotation progress, which is useful for internal reviewers and ops teams.
17. Q: How would you monitor failures? A: I’d alert on 5xx rates, timeout spikes, missing metrics scrapes, and sudden drops in retrieval success or feedback scores.
18. Q: What are the biggest security risks? A: Token abuse, prompt injection, data leakage through logs, missing TLS, and over-privileged admin routes.
19. Q: How would you productionize rate limiting? A: Move the counters to Redis so limits are consistent across replicas.
20. Q: Why is answer verification separate from generation? A: Separation lets us inspect and upgrade grounding checks independently instead of assuming the generator is always truthful.
21. Q: How would you evaluate a new embedding model? A: Run the same labeled benchmark and compare Recall@K, latency, and downstream answer faithfulness.
22. Q: Why is document metadata important? A: Metadata enables filtering by topic, age group, source authority, review status, and version, which improves both retrieval and governance.
23. Q: What would you show in a live demo? A: Signup, login, grounded answer with citations, metrics endpoint, feedback loop, and the fine-tuning JSONL exporter.
24. Q: How would you scale this system? A: Externalize vector DB, move auth and rate limits to shared infrastructure, add async workers, and separate online serving from offline indexing.
25. Q: What makes this project internship-to-PPO level? A: It demonstrates not just LLM usage but backend design, evaluation, monitoring, deployment, and responsible AI operations.

## Project Scoring

### Before upgrade: 4.5/10
- Strong starting point on RAG basics.
- Weak on API design, security, data ops, observability, and production architecture.
- Looked more like a tutorial than an internship platform project.

### After upgrade: 8.8/10
- Covers agentic AI, backend architecture, auth, evaluation, monitoring, deployment, data preparation, and interview-ready tradeoff explanations.
- Remaining gap to 10/10 is production hardening: managed vector DB, Redis rate limiting, async workers, real benchmark datasets, and cloud deployment execution evidence.