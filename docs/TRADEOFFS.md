# DubLoop — Engineering Trade-Offs & Limitations

- **Deterministic Evaluator vs Live NLI/LLM Judge**: Chosen so CI and offline reviewers get reproducible, zero-cost verification without API keys. Trade-off: nuanced paraphrases can trigger `insufficient_evidence` (conservative false hold rather than false support).
- **TF-IDF Cosine vs Sentence-Transformers**: `scikit-learn` TF-IDF cosine runs in milliseconds with zero GPU/heavy PyTorch weights. `sentence-transformers` + `pgvector` remain an optional `[ml]` extra when higher semantic recall is needed.
- **Modular Monolith + Celery vs Microservices**: Simplifies local development, atomic DB transactions, and single-image deploys while still isolating async AI/ingestion workloads onto dedicated worker queues.
- **Local Thread Fallback vs Mandatory Redis**: Docker Compose wires real Redis + Celery worker + Celery Beat. For Windows/local demos without Redis, `TASK_EXECUTION_MODE=local` runs background threads and reports `redis: degraded (in-memory-fallback)` honestly rather than faking healthy status.
- **Heuristic Difficulty**: Lexical/distractor scores are explicitly flagged heuristic until calibrated against real player accuracy curves.
