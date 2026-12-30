# AmendmentTrace
Benchmark prototype: can an AI agent apply the right version of a credit covenant and show evidence?

**Run (Windows):** double-click `RUN_DASHBOARD.bat` (needs Python 3.11+).

**Command line:** `pip install -e ".[dev]"`, then `pytest -q` and
`python -m amendmenttrace.benchmark.bench --agent naive --split test`

**AI model:** set `LLM_BASE_URL` (Ollama: `http://localhost:11434/v1`) and `LLM_MODEL`, then use `--agent llm`.

| Solver (test split, 18 cases) | Fully correct |
|---|---|
| Naive baseline | 39% |
| Rules reference (written for these templates, not AI) | 100% |

**Limitations:** short templated synthetic documents, one covenant type, public seed, no expert review, no AI model results yet.
