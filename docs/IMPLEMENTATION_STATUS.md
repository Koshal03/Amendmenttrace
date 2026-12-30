# Implementation status and honest limitations

## Implemented in this local MVP
- FastAPI health, upload, list, inspect, delete, search, compare, resolve, calculate and optional AI extraction endpoints.
- SQLite document/page metadata persistence.
- PDF native text extraction and optional Tesseract OCR attempt for sparse pages.
- DOCX paragraph/table extraction and XLSX cell extraction.
- Deterministic clause text diff and date-aware clause resolver.
- Decimal-based covenant calculators and missing-input abstention.
- Streamlit dashboard for uploads, document inspection, evidence search, calculations, clause comparison and waiver date checks.
- 48 synthetic benchmark task shells and starter grading functions.
- Unit tests for calculations, resolver, storage, clause comparison and waiver date status.

## Not implemented / not validated
- Autonomous agent orchestration and provider-specific advanced tool planning. A basic optional OpenAI-compatible extraction adapter exists, but requires a user-supplied API key/model and has not been benchmarked.
- Robust layout/table reconstruction and scanned-document OCR quality assurance.
- Clause/financial field extraction from arbitrary agreements.
- Legal determination of amendment precedence, waiver scope or covenant definitions.
- Persistent amendment/waiver CRUD UI and full historical covenant reporting.
- Expert-reviewed ground truth for the 48 tasks.
- Production authentication, encryption/key management, tenant isolation and audit-grade immutable logs.
- PostgreSQL/pgvector, cloud deployment and production monitoring.
- Financial-domain expert validation and any research performance results.

## Safety
Use synthetic or authorized documents only. Do not upload confidential borrower documents to an unapproved environment. All calculations require agreement-specific definitions and qualified review.

## Benchmark v1 (benchmark/bench.py)
48 synthetic tasks (6 families x 8) with documents, hidden key, grader, runner; rules and naive baselines.
Run: `python -m amendmenttrace.benchmark.bench --agent rules|naive|llm --split dev|test` (PYTHONPATH=src).
Limits: short templated documents, one covenant type (net leverage); splits share templates; dev and test regenerate from a public seed; no expert review; no LLM results yet. tasks_v0.1.json is the old placeholder file.
