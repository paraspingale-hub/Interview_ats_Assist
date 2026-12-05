# SmartHire · a project that explains itself

SmartHire is a human-guided learning project connecting a Streamlit interface, PDF text extraction, readable JSON configuration, external model requests, background tasks, and downloadable reports.

**Presentation:** choose **Take a guided tour** on the home page. Enable **Show how it works** to inspect the actual inputs, calculations, provider attempts, and current source code. The normal interview remains 15 questions.

- Source: [Interview_ats_Assist](https://github.com/paraspingale-hub/Interview_ats_Assist)
- Local preview: http://localhost:8501
- Public deployment: pending hosting account setup and cloud credentials; a local preview is not a public URL.
- [Presenter guide](docs/PRESENTER_GUIDE.md) · [Deployment runbook](docs/DEPLOYMENT.md) · [Implementation status](docs/IMPLEMENTATION_STATUS.md)

## Run locally

Use Python 3.12, matching the intended cloud runtime:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Configure cloud keys in the ignored `.streamlit/secrets.toml` using the example in the deployment runbook, or export the variables before launch. Copying `.env.example` to `.env` alone does **not** load it: this project does not use python-dotenv.

For Ollama, start your existing local service, install a model yourself, and set `OLLAMA_MODEL` to its exact name. `ENABLE_OLLAMA=true` is the local default. Cloud deployment must set it to `false` because hosted localhost is not your laptop.

## Architecture

```mermaid
flowchart LR
    Browser --> Streamlit
    Streamlit --> PDF[PyPDF2 text extraction]
    PDF --> Words[Whitespace split]
    Words --> JSON[Selected domain JSON]
    JSON --> Score[Keyword weights and tier]
    Streamlit --> Prompt[Domain and difficulty prompt]
    Prompt --> Providers[Groq / Gemini / Ollama]
    Providers --> Questions[Parse 15 questions]
    Questions --> Answers[Submit answers]
    Answers --> Workers[Two evaluation workers]
    Workers --> Collect[Collect results in question order]
    Collect --> Report[History, total, average, report]
    Report --> Download[Browser download]
```

The ATS path is deterministic keyword coverage. Each matching configured substring contributes its weight once. The result is a raw sum, not a percentage. The existing weights and tier thresholds are unchanged; some domains cannot reach their configured expert threshold.

The interview asks the selected provider to generate 15 questions, then evaluates submitted answers in a two-worker executor. Worker results are collected once at the report stage. Score extraction, averages, and performance bands retain their existing behavior. Failed evaluations are visible and currently contribute zero; this is an implementation limitation rather than evidence of a poor answer.

Session state holds the active interview, trace metadata, and download content. A browser refresh/disconnection or server restart can lose unfinished work. Local report files are best-effort copies; downloads remain available if a write fails. No database or authentication service is used.

Cloud prompts include the candidate name, domain, question, and answer. Provider tracing exposes provider/model/status/duration only, never credentials or raw HTTP errors. The ATS flow does not send the resume to an AI provider. Its PDF is processed on the application server.

## Walkthrough and sample material

`demo/fictional_resume.pdf` contains a fictional candidate and embedded text. Try it with Python Backend. The explanation panel reads actual extracted text and actual score results.

`demo/recorded_interview.json` contains a complete model-generated example captured on 5 December 2026 with fictional candidate answers, provider traces, and its capture timestamp. All 15 evaluations completed through local Ollama (`qwen3.5:9b`). It is clearly labelled as a recorded example and never replaces a live interview. The capture tool refuses to publish failed or incomplete evaluations.

[Backup walkthrough video](demo/walkthrough.mp4) · [Captions](demo/walkthrough.srt) · [Recorded report](demo/recorded_interview_report.txt)

The 72-second silent video is an edited sequence of actual application screenshots, with an optional English caption track. It is a presentation backup, not a continuous live interview recording. Download it before presenting; enable captions in your video player. Rebuild it with `python tools/build_demo_video.py` when screenshots change (requires FFmpeg).

Curated source expanders read function bodies from the current checkout rather than maintaining copied snippets. The tour and explanation views never call providers or advance interview state.

## Development checks

```sh
pip install -r requirements-dev.txt
python -m pytest tests -q
```

Tests exercise provider failures, privacy-safe errors, PDF handling, filenames, a full 15-answer UI flow, session isolation, storage failure, and walkthrough views. Test provider responses are mocked and are never presented as a recorded real example. Live model and hosted checks are reported separately in the implementation status.

The optional sample PDF builder uses ReportLab: `python tools/build_sample_resume.py`.

## Repository notes

The main entry point is root `app.py`. The standalone interview and ATS scripts are retained. `index.html` is a historical localhost landing page; it is not the deployed entry point. The Word outline and older generated project PDFs describe earlier ideas or snapshots; use this README and the current source for the implemented behavior.

## Capture a real recorded example

Use fictional answers only. Generate the questions through the real provider first, then answer that exact set:

```sh
python tools/capture_example.py --generate
# Inspect artifacts/local/capture_questions.json; supply exactly 15 answers in a JSON list.
python tools/capture_example.py --answers demo/fictional_answers.json
```

The supplied answers correspond to the captured example's questions; if you regenerate questions, supply new matching answers. The capture helper checkpoints successful evaluations under ignored `artifacts/local/` and can resume the same questions/answers. It publishes `demo/recorded_interview.json` only after 15 successful provider evaluations. The helper waits between submissions to accommodate a single local model slot; the live application retains its two-worker pool and immediate question progression.

For thinking-capable local models, `OLLAMA_THINK=false` is optional. `OLLAMA_TIMEOUT=300` can accommodate a slow local model; the default remains 120 seconds. Neither setting affects cloud calls.
