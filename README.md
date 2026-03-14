# ApplySense

ApplySense is a local AI-assisted resume-to-job fit analysis workspace.

It helps a job seeker:
- compare a resume against a job description
- understand fit, gaps, and keyword coverage
- decide whether a role is worth prioritising
- generate practical tailoring suggestions before applying

This project is built as a **portfolio-ready product prototype**:
- credible enough for demos and interviews
- lightweight enough to run locally
- structured so it can grow into a deeper LLM-backed application later

## What it does

### Core analysis
- parses resume content into a structured candidate profile
- parses a job description into a structured role profile
- computes a weighted fit score
- labels fit as:
  - Strong fit
  - Promising fit
  - Partial fit
  - Stretch fit
- identifies strengths, gaps, and extracted job keywords

### Tailoring support
- suggests a role-aligned professional summary
- proposes stronger resume bullet rewrites
- highlights missing keywords to incorporate
- surfaces interview talking points

### Workspace features
- Streamlit analysis workspace with staged workflow
- job URL import for public role pages
- multi-role comparison and ranking
- persistent saved analyses stored locally
- exportable report output
- optional debug mode for parsed structured data

## Trust model

ApplySense is intentionally hybrid:
- **scoring is heuristic and directional**, not a hiring guarantee
- default operation works locally without requiring external AI APIs
- structured parsing and fit scoring remain explainable
- generation can be extended later with external LLM providers if needed

## Interfaces
- **FastAPI backend** for programmatic access
- **Streamlit UI** for live demo, screenshots, and portfolio presentation

## Demo flow
1. Add a candidate resume
2. Add or import a target role
3. Review parsed candidate and role summaries
4. Generate a fit report
5. Optionally compare multiple roles or reopen saved reports

## Why this works as a portfolio project

This project demonstrates:
- Python application design
- FastAPI backend development
- Pydantic schema modelling
- scoring and ranking logic
- lightweight NLP / keyword extraction
- product-oriented Streamlit UX design
- iterative multi-agent review and refinement
- an AI-ready architecture without hard dependency on API keys

## Project structure

```text
ai-job-copilot/
  app/
    __init__.py
    generation.py
    main.py
    schemas.py
    scoring.py
    storage.py
  data/
    sample_jobs/
    sample_resumes/
  tests/
    test_api.py
    test_scoring.py
    test_storage.py
  streamlit_app.py
  requirements.txt
  pytest.ini
  README.md
```

## Quick start

### 1. Create a virtual environment

```bash
cd /home/parallels/.openclaw/workspace/ai-job-copilot
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the API

```bash
uvicorn app.main:app --reload
```

Open:
- `http://127.0.0.1:8000`
- `http://127.0.0.1:8000/docs`

### 4. Run the demo UI

In a second terminal:

```bash
cd /home/parallels/.openclaw/workspace/ai-job-copilot
source .venv/bin/activate
streamlit run streamlit_app.py
```

### 5. Run tests

```bash
pytest -q
```

## Scoring approach

Current weighted score:
- **45%** skill overlap
- **25%** keyword coverage
- **30%** semantic similarity

Semantic similarity is approximated with:
- Jaccard overlap over cleaned tokens
- cosine-similarity-style token comparison

This keeps the app lightweight and explainable while still feeling more realistic than a simple keyword counter.

## Current limits

This is a strong prototype, not a production SaaS application.

Current limits include:
- local-only persistence
- Streamlit session-state-driven workflow
- heuristic scoring rather than recruiter-ground-truth evaluation
- no authentication, billing, or deployment stack

## Optional LLM tailoring

Phase 2 adds an optional OpenAI-backed tailoring path.

Behavior:
- fit scoring and role ranking remain deterministic
- only tailoring suggestions are upgraded with the LLM
- if no API key is configured, the app falls back to the built-in local generation layer
- if the provider fails or returns bad output, the app falls back instead of breaking `/analyze`

Environment variables:
- `OPENAI_API_KEY` — enables OpenAI-assisted tailoring
- `OPENAI_MODEL` — optional model override
- `APPLYSENSE_LLM_MODEL` — legacy alias still supported
- `OPENAI_TIMEOUT_SECONDS` — optional request timeout override
- `OPENAI_BASE_URL` — optional OpenAI-compatible endpoint override

Example:

```bash
export OPENAI_API_KEY=your_key_here
export OPENAI_MODEL=gpt-4.1-mini
```

## Good next steps
- richer URL ingestion for more job board formats
- stronger comparison UX and side-by-side role views
- SQLite/Postgres-backed history
- deployment on Render / Railway

## Interview explanation

If asked how it works, a concise explanation is:

> I built a lightweight resume-job fit analysis tool that parses structured resume and job data, scores fit using hybrid matching logic, identifies strengths and gaps, and generates practical tailoring suggestions through a FastAPI backend and Streamlit product prototype.
