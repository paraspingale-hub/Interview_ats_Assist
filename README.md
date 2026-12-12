# SmartHire

**Resume keyword analysis and an AI-assisted technical mock interview in one Streamlit application.**

SmartHire is a Python learning project with two complete user journeys: upload a PDF resume to inspect domain-specific keyword coverage, or complete a 15-question technical interview and download a feedback report. A built-in guided tour shows the data flow and source code behind each step.

![SmartHire home page](docs/screenshots/01-home.jpg)

## At a glance

| Area | What it does |
| --- | --- |
| Resume analyzer | Extracts embedded PDF text, compares it with one of 14 IT-domain JSON dictionaries, and displays matched keywords, a weighted score, and a configured tier. |
| Mock interview | Generates 15 numbered questions for a user-entered domain and selected difficulty, evaluates submitted answers, and produces a downloadable text report. |
| Guided tour | Walks through the PDF pipeline, AI requests, background evaluations, and reporting with live source excerpts. |
| Recorded example | Shows a clearly labelled completed interview using fictional answers when a live model is unavailable. |

> **Scope:** The resume score is a deterministic keyword-weight sum, not an ATS compatibility percentage or hiring prediction. AI is used for interview questions and feedback, not resume scoring.

## Quick start

### Prerequisites

- Python **3.12**
- Git, if cloning the repository
- An AI provider for a **live interview**: a Groq API key, a Gemini API key, or a locally running Ollama model. The resume analyzer, tour, and recorded example work without one.

### Install and run

```bash
git clone https://github.com/paraspingale-hub/Interview_ats_Assist.git
cd Interview_ats_Assist
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open **http://localhost:8501** in your browser. Stop the server with `Ctrl+C`.

On Windows PowerShell, activate the environment with `.venv\Scripts\Activate.ps1` instead of `source .venv/bin/activate`.

### Configure a live interview

Choose one provider. For example, to use Groq in the same terminal **before** starting Streamlit:

```bash
export GROQ_API_KEY="your-key"
export GROQ_MODEL="openai/gpt-oss-20b"
python -m streamlit run app.py
```

For local Ollama, start its service, install a model, and set `OLLAMA_MODEL` to the model's exact installed name. The app calls `http://localhost:11434/api/generate`. It tries providers in this order: **Groq → Gemini → Ollama**. Missing or failed providers fall through to the next provider. Set `ENABLE_OLLAMA=false` on a cloud host without a local Ollama service.

| Variable | Purpose | Default in code |
| --- | --- | --- |
| `GROQ_API_KEY` | Enables Groq requests | Unset |
| `GROQ_MODEL` | Groq model ID | `openai/gpt-oss-20b` |
| `GEMINI_API_KEY` | Enables Gemini requests | Unset |
| `GEMINI_MODEL` | Gemini model ID; choose one available to your account | `gemini-1.5-flash` |
| `ENABLE_OLLAMA` | Enables the local Ollama fallback | `true` |
| `OLLAMA_MODEL` | Name of an installed Ollama model | `llama3:latest` |
| `OLLAMA_TIMEOUT` | Ollama request timeout in seconds | `120` |
| `OLLAMA_THINK` | Optional Ollama thinking setting | Unset |

The app reads these settings from environment variables. A copied `.env.example` file is **not loaded automatically**. Keep credentials out of Git; `.env` and `.streamlit/secrets.toml` are ignored. If using Streamlit secrets, put provider settings at the root level of the TOML file; see the [deployment instructions](docs/DEPLOYMENT.md).

## Try the application

1. **Resume analyzer:** Select **ATS Resume Analyzer**, choose a domain, and upload a text-based PDF. Use the [fictional sample resume](demo/fictional_resume.pdf) with **Python Backend** for a repeatable walkthrough. Turn on **Show how it works** to inspect extraction and scoring.
2. **Mock interview:** Enter a name and technical domain, choose Beginner, Intermediate, or Advanced, then start. Submit answers one at a time. After all 15 submissions, the app waits for evaluations and displays the full report. Download the questions and report as text files.
3. **Guided tour:** Choose **Take a guided tour** on the home page. Its five stops explain the implementation without calling a model or changing an active interview. The final stop includes a [recorded completed example](demo/recorded_interview.json) and report.

![Resume analyzer on desktop](docs/screenshots/ats-desktop.jpg)

## How it works

```mermaid
flowchart LR
    UI[Streamlit UI] --> PDF[PDF text extraction]
    PDF --> KW[JSON keyword weights]
    KW --> ATS[Raw score, tier, matches]
    UI --> Q[15-question model request]
    Q --> A[Answer submissions]
    A --> W[Two evaluation workers]
    W --> R[Ordered feedback and report]
```

**Resume pipeline.** `PyPDF2` reads embedded PDF text. The text is split on whitespace, joined, and lowercased. For the selected domain, each configured keyword that appears as a substring contributes its weight once. Configured thresholds determine the displayed tier. The app shows matched terms and their weights. Image-only scans need OCR, which this project does not provide.

**Interview pipeline.** A prompt requests 15 numbered questions for the chosen domain and difficulty. The parser requires at least 15 usable questions and keeps the first 15. Each answer is submitted to a `ThreadPoolExecutor` with two workers so the next question can appear while earlier answers are evaluated. At the report stage, results are collected in question order. The final text includes per-answer feedback and extracted scores, a total, and an average.

**Provider behavior.** `requests` sends generation and evaluation prompts to the first working configured provider. Cloud evaluation prompts include the candidate name, domain, question, and answer. Provider tracing records provider, model, status, and duration without exposing keys or raw error responses. A failed evaluation is marked in the report and currently contributes zero to the total.

**State and storage.** Active interviews live in Streamlit session state. Question sets and reports can be downloaded; the app also attempts to save local text copies under `YourInterviewer/questions/` and `YourInterviewer/reports/`. These files are best-effort and are not durable cloud storage. Refreshes, disconnections, or server restarts can lose unfinished work. There is no account system or database-backed interview history.

## Technology and repository layout

| Component | Technology | Main files |
| --- | --- | --- |
| UI and navigation | Python 3.12, Streamlit 1.57 | [`app.py`](app.py), [`YourInterviewer/app.py`](YourInterviewer/app.py) |
| PDF extraction and scoring | PyPDF2, JSON dictionaries | [`ATS/TextExtraction.py`](ATS/TextExtraction.py), [`ATS/ScoreCalculator.py`](ATS/ScoreCalculator.py), [`ATS/`](ATS/) |
| Model integrations | `requests`, Groq, Gemini, Ollama | [`YourInterviewer/Geminiapi.py`](YourInterviewer/Geminiapi.py) |
| Evaluation and reports | `ThreadPoolExecutor`, text downloads | [`YourInterviewer/interview_agent.py`](YourInterviewer/interview_agent.py), [`YourInterviewer/report_generator.py`](YourInterviewer/report_generator.py) |
| Walkthrough and sample material | Streamlit, fictional sample files | [`YourInterviewer/walkthrough.py`](YourInterviewer/walkthrough.py), [`demo/`](demo/) |
| Automated checks | `pytest`, Streamlit AppTest | [`tests/`](tests/) |

The root `app.py` is the supported entry point. `index.html` is a historical localhost page, not the app entry point.

## Run the checks

```bash
python -m pip install -r requirements-dev.txt
python -m pytest tests -q
```

The tests cover PDF handling, provider failures, question parsing, report behavior, session isolation, and a full 15-answer Streamlit flow. UI tests mock provider replies; they do not verify live provider availability. See [implementation status](docs/IMPLEMENTATION_STATUS.md) for the last documented local and live-model checks.

## Demo and deployment

- [Presenter guide](docs/PRESENTER_GUIDE.md) — a 5–7 minute walkthrough for an interview or recruiter call.
- [Recorded example report](demo/recorded_interview_report.txt) — fictional answers evaluated in a completed local Ollama run; it is sample output, not an accuracy benchmark.
- [Backup walkthrough video](demo/walkthrough.mp4) and [captions](demo/walkthrough.srt) — an edited sequence of application screenshots, not a continuous live interview.
- [Streamlit Community Cloud runbook](docs/DEPLOYMENT.md) — deployment configuration and verification steps.

**Live demo:** [smarthire-paraspingale.streamlit.app](https://smarthire-paraspingale.streamlit.app/) runs on Streamlit Community Cloud. The home page, guided tour, sample PDF resume analysis, complete 15-answer interview, report download, and new-interview reset were verified on 12 December 2026. A private Groq key enables the live interview. Groq free-tier rate limits can affect busy periods; the app retries temporary limits and marks unavailable evaluations in the report. `ENABLE_OLLAMA=false` is set on the cloud host.

## Current limitations

- Resume matching is substring-based and uses configured weights; it does not assess semantic fit or parse scanned PDFs.
- Question and score extraction rely on model-formatted text. Invalid question output can require a retry; an unparseable evaluation score becomes zero.
- Live model use depends on provider availability, quota, model configuration, and network access.
- Session state and local text files do not provide persistent multi-user storage.
