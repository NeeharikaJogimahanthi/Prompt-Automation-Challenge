# Prompt Automation Evaluation Suite

A modular, security-hardened Python and LangChain LCEL automation framework built for evaluating AI and quantum workflows across medium- and high-criticality domains. It combines strict Pydantic v2 schema contracts, Google Gemini integration (`langchain-google-genai`), Tenacity exponential-backoff retries, input/output security gates, execution telemetry, and automated Markdown/JSON reporting.

---

## Core Evaluation Tasks

1. **Task 1 — E-Commerce Automation (Medium Criticality):** Evaluates AI automation feasibility for medium-criticality retail operations, covering >=5 concrete use cases, >=5 categorized risks with mitigations, human approval gates, a grounded deployment example, and a practical recommendation.
2. **Task 2 — Medical Automation (High Criticality):** Evaluates safety in life-critical healthcare workflows. Enforces **exactly 5** advantages, **exactly 5** disadvantages, clinical safety risks, hallucination/bias analysis, PHI governance, and a Doctor-in-the-Loop architecture with verification gates, emergency escalation, and clinical validation—never positioning AI as an autonomous replacement for clinicians.
3. **Task 3 — Quantum Computing vs. AI Across Criticality Levels:** Compares classical computing, classical AI/ML, and quantum computing across qubit physics, canonical algorithms, hardware bottlenecks, criticality-tiered workloads, **exactly 5** comparison dimensions, hybrid limits, and why ordinary text processing and sorting stay on classical hardware.

---

## Project Layout

```text
prompt-automation-suite/
├── main.py                        # CLI runner (--all, --task, --mock, --check-model, --temperature, --workers)
├── requirements.txt               # Runtime and test dependencies
├── pyproject.toml                 # Package metadata and pytest configuration
├── .env.example                   # Environment and tuning parameters template
├── .gitignore                     # Secret, venv, cache exclusions
├── README.md                      # Architecture and usage guide
├── SUBMISSION_GUIDE.md            # Evaluator verification checklist
├── src/
│   ├── config.py                  # RuntimeConfig loader, retired-model guard, parameter parsing
│   ├── secrets.py                 # Pluggable credential backends (env, file, Vault, AWS)
│   ├── exceptions.py              # Typed PipelineError hierarchy with diagnostic metadata
│   ├── llm.py                     # Pooled ChatGoogleGenerativeAI client, error mapping, Tenacity backoff
│   ├── orchestrator.py            # Parallel/sequential runner, telemetry capture, report export
│   ├── schemas.py                 # Pydantic v2 output schemas and domain safety invariants
│   ├── security.py                # NFKC normalization, char limits, injection screening, secret redaction
│   ├── prompts/
│   │   ├── task1_prompt.py        # Cached 9-section prompt template for Task 1
│   │   ├── task2_prompt.py        # Cached 9-section prompt template for Task 2
│   │   └── task3_prompt.py        # Cached 9-section prompt template for Task 3
│   ├── chains/
│   │   ├── base.py                # Shared LCEL pipeline runner, TTL caching, stage profiling
│   │   ├── ecommerce.py           # Task 1 pipeline runner & offline mock builder
│   │   ├── medical.py             # Task 2 pipeline runner & offline mock builder
│   │   └── quantum.py             # Task 3 pipeline runner & offline mock builder
│   └── utils/
│       ├── cache.py               # Thread-safe LRU + TTL store (`TTLCacheStore`)
│       ├── logger.py              # Structured logger with `CredentialRedactionFilter`
│       ├── metrics.py             # Thread-safe `TelemetryTracker` and token parser
│       └── exporter.py            # Markdown & JSON artifact writers
├── tests/                         # Automated unit, security, performance, and CLI tests
├── reports/                       # Generated .md and .json artifacts
└── .github/workflows/tests.yml    # GitHub Actions CI workflow
```

---

## Setup & Environment

```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

Key runtime parameters (configurable in `.env` or environment variables):

- `GOOGLE_API_KEY` / `GEMINI_API_KEY` — Gemini API credentials (`env`, `file`, `vault`, or `aws` backends supported via `SECRET_BACKEND`).
- `GEMINI_MODEL` — Model identifier (default: `gemini-2.5-flash`; retired `gemini-pro` and `gemini-1.5-*` IDs are rejected).
- `GEMINI_TEMPERATURE` — Sampling temperature (default: `0.15`).
- `REQUEST_TIMEOUT_SECONDS` — API timeout in seconds (default: `45`).
- `MAX_RETRIES`, `RETRY_MIN_WAIT_SECONDS`, `RETRY_MAX_WAIT_SECONDS` — Tenacity retry tuning (defaults: `4`, `0.75`, `12.0`).
- `PARALLEL_EXECUTION`, `MAX_WORKERS` — Thread-pool concurrency settings (defaults: `true`, `4`).
- `ENABLE_RESPONSE_CACHE`, `CACHE_TTL_SECONDS` — In-memory TTL cache settings (defaults: `true`, `600`).
- `MAX_INPUT_LENGTH` — Maximum character limit for external prompt/context inputs (default: `3500`).

---

## Usage

### Offline Deterministic Mock Mode

```bash
python main.py --all --mock
python main.py --task 1 --mock
python main.py --task 2 --mock
python main.py --task 3 --mock
```

### Live Gemini API Mode

```bash
python main.py --check-model
python main.py --all
python main.py --task 1 --temperature 0.1 --workers 2
```

Optional CLI flags: `--context "<text>"`, `--output-dir <path>`, `--sequential`, `--no-cache`, `--temperature <float>`, `--workers <int>`, `--profile`.

---

## Testing

```bash
pytest
```
