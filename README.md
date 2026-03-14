# ApplySense

ApplySense is an AI-assisted resume-to-job fit analysis tool built with **Python, FastAPI, and Streamlit**.

It helps a job seeker answer four practical questions before applying:
- **Is this role a strong target?**
- **Why does it fit, or not fit?**
- **What skills or keywords are missing?**
- **What should I change in my application next?**

This repo is positioned as a **portfolio-ready product prototype**:
- credible enough for demos and interviews
- practical enough to run locally
- designed with an explainable scoring layer instead of pure black-box AI

---

## What it does

### Candidate + role analysis
- parses resume content into a structured candidate profile
- parses a job description into a structured role profile
- scores candidate-role fit using weighted matching logic
- labels fit as:
  - Strong fit
  - Promising fit
  - Partial fit
  - Stretch fit
- identifies strengths, gaps, and extracted role keywords

### Tailoring support
- suggests a role-aligned professional summary
- rewrites resume bullets into stronger role-facing wording
- highlights missing keywords to incorporate
- generates interview talking points

### Product workflow
- staged Streamlit workspace
- job URL import for public role pages
- multi-role comparison and ranking
- persistent saved analyses stored locally
- exportable analysis reports
- optional debug mode for structured parsed data

---

## Why this project is interesting

A lot of AI career tools collapse into a vague “upload resume, get magic score” experience.

ApplySense takes a more deliberate approach:
- **fit scoring stays deterministic and explainable**
- **LLM usage is optional and constrained to tailoring text**
- **fallback behavior is first-class**, so the app still works without paid model access

That hybrid design keeps the product more trustworthy, more stable, and easier to explain.

---

## Trust model

ApplySense is intentionally hybrid.

### Deterministic layer
These stay local, explainable, and non-LLM-driven:
- fit score
- fit band
- role ranking
- strengths / gaps identification

### AI-assisted layer
These can optionally use OpenAI when configured:
- summary rewrite
- bullet rewrites
- interview talking points

If external AI is unavailable, the app falls back to a built-in local generation path.

---

## Current status

### Completed
- credibility-first product hardening
- multi-role comparison
- persistent saved analyses
- job URL ingestion
- fallback-safe optional OpenAI integration
- live provider request path verified
- graceful fallback on provider failure / quota issues

### Current reality
This is a **strong prototype**, not a production SaaS product.

It is best described as:
- demo-ready
- portfolio-ready
- interview-ready
- architecture-ready for deeper AI integration later

---

## Architecture

### Backend
- **FastAPI** for analysis endpoints
- **Pydantic** schemas for structured data contracts
- local scoring logic for fit analysis
- optional OpenAI-backed tailoring generation

### Frontend
- **Streamlit** product-style workspace
- staged workflow for candidate → role → review → results
- compare-roles view and saved-analysis history

### Data handling
- local JSON persistence for saved analyses
- sample resume and sample role data for demo flow

---

## Scoring approach

Current weighted score:
- **45%** skill overlap
- **25%** keyword coverage
- **30%** semantic similarity

Semantic similarity is approximated using lightweight token-based comparison.

This keeps the product:
- cheap to run
- explainable
- stable for demos
- more trustworthy than a pure keyword counter

---

## Optional OpenAI tailoring

Phase 2 adds an optional OpenAI-backed tailoring path.

### Behavior
- fit scoring and role ranking remain deterministic
- only tailoring suggestions are upgraded with the LLM
- if no API key is configured, the app falls back to the built-in local generation layer
- if the provider fails or returns invalid output, the app falls back instead of breaking `/analyze`

### Environment variables
- `OPENAI_API_KEY` — enables OpenAI-assisted tailoring
- `OPENAI_MODEL` — optional model override
- `APPLYSENSE_LLM_MODEL` — legacy alias still supported
- `OPENAI_TIMEOUT_SECONDS` — optional request timeout override
- `OPENAI_BASE_URL` — optional OpenAI-compatible endpoint override

### Example

```bash
export OPENAI_API_KEY=your_key_here
export OPENAI_MODEL=gpt-4.1-mini
```

---

## Quick start

### 1. Create a virtual environment

```bash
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

### 4. Run the Streamlit app

```bash
streamlit run streamlit_app.py
```

### 5. Run tests

```bash
pytest -q
```

---

## Project structure

```text
applysense/
  app/
    generation.py
    llm.py
    main.py
    parsing.py
    schemas.py
    scoring.py
    storage.py
  data/
    sample_jobs/
    sample_resumes/
  tests/
    test_api.py
    test_llm.py
    test_llm_fallback.py
    test_parsing.py
    test_scoring.py
    test_storage.py
  streamlit_app.py
  requirements.txt
  pytest.ini
  README.md
```

---

## Current limitations

- local-only persistence
- Streamlit session-state-driven UX
- heuristic scoring rather than recruiter ground-truth evaluation
- no auth, billing, or multi-user deployment stack
- live OpenAI success depends on quota / billing availability

---

## Why this works well as a portfolio project

This project demonstrates:
- Python application architecture
- FastAPI backend development
- Pydantic data modelling
- lightweight NLP / keyword extraction
- explainable scoring and ranking logic
- product-oriented Streamlit UX design
- graceful fallback handling for external AI integration
- iterative, reviewer-driven product refinement

---

## Interview explanation

If asked how it works:

> I built a resume-to-job fit analysis tool that parses structured resume and role data, scores fit using deterministic matching logic, identifies strengths and gaps, and layers in optional AI-assisted tailoring for better application suggestions without turning the core product into a black box.
