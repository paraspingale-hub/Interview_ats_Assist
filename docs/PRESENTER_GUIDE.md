# SmartHire recruiter presentation

## Opening

“I built SmartHire to understand how a complete application connects a user interface, document processing, structured data, external AI services, background work, and report generation. I’ll show the application and the code behind each step.”

## Five-to-seven-minute route

| Time | Action | Explain |
| --- | --- | --- |
| 0:00–0:45 | Home → Take a guided tour → Purpose | Two journeys share one Streamlit application. Show the architecture and technology roles. |
| 0:45–2:15 | Download sample PDF → ATS → Python Backend → upload → Show how it works | PyPDF2 extracts embedded text. Whitespace splitting produces words. JSON supplies keywords and weights. Walk through the actual sum and tier. |
| 2:15–3:15 | Interview → Alex Morgan → Python Backend → Beginner | A formatted prompt becomes an HTTP request. Provider fallback tries configured services. The parser requires 15 numbered questions. |
| 3:15–4:30 | Answer one or two questions | Submitting creates a future. Two workers can evaluate while the interface advances. Open the actual request metadata and current source. |
| 4:30–5:30 | Walkthrough → Reports & deployment | Explicitly say “This is a recorded completed run.” Show the 15 evaluations, total, average, and report download. |
| 5:30–7:00 | Source expander and architecture | Explain one decision and one limitation. Invite the recruiter to explore afterward. |

## The code you should be able to explain

- `render_ats_analyzer`: selects input, extracts PDF text, calls scoring, displays results.
- `ScoreCalculator`: checks configured substrings, adds each weight once, applies tier boundaries.
- `ask_llm` and `call_llm_with_fallback`: build the question prompt and try providers in order.
- `parse_questions`: accepts numbered lines, requires 15, truncates extras.
- `evaluate_answer_for_background`: constructs an evaluation prompt and returns a record without changing shared history.
- `render_report_stage`: waits for futures in question order and records results once.
- `generate_final_report`: computes totals/averages and assembles question-wise feedback.

## Likely questions

**Why Streamlit?** It lets me build forms, state, navigation, and data views in Python while keeping the complete flow readable. The custom presentation layer is optional.

**Why JSON?** Fourteen small, readable keyword dictionaries are enough for this learning project. They are configuration, not training data for a model.

**Is the ATS AI-powered?** The ATS uses PDF extraction and deterministic keyword matching. AI providers handle question generation and answer evaluation.

**Why two workers?** Model calls involve waiting for a response. Futures allow the UI to move on. The report collects results in the original order. Two workers are a deliberate small bound, not a scalability claim.

**What persists?** Active work is in Streamlit session state. Questions and reports have downloadable text; server files are best-effort. There is no database-backed history.

**What happens when a provider fails?** It tries the next enabled provider. Safe failure messages are shown. Failed evaluations currently receive zero, and the report explicitly flags unavailable evaluations.

**Is this fully local?** The ATS is processed on the app server. Cloud interview providers receive prompts and answers. Ollama can run locally; the hosted server cannot use my laptop’s localhost.

**Does difficulty adapt?** The user selects a difficulty at setup. The application does not adjust difficulty dynamically.

**What did you learn?** Connect your explanation to the current code: parsing and file handling, structured configuration, HTTP requests, asynchronous work, session lifecycle, error handling, and deployment differences.

**What would you improve next?** Pick one appropriate boundary: persistent history, stronger structured provider responses, or OCR for scanned PDFs. Explain the reason before proposing a bigger architecture.

## Backup and rehearsal

Rehearse without reading every line. Wake the hosted app before the meeting. If AI service access is unavailable, show the labelled captured example and explain the failure honestly. Never describe a saved result as a live response. The recorded example and video are demonstration material, not evidence of general model accuracy.

Download [the 72-second backup video](../demo/walkthrough.mp4) and [captions](../demo/walkthrough.srt) before the call. It is silent and assembled from actual app screenshots; turn on the English subtitle track or narrate the steps yourself. Pause on any screen for questions. This is an edited walkthrough, not a continuous recording of a live interview.

The completed example uses Ollama `qwen3.5:9b`, recorded on 5 December 2026. Its 15 scores total 125, with an average of 8.33/10. These numbers describe that example only. The report's original static author/date header is project metadata; the capture timestamp displayed in the app identifies this run.

Until a public URL is verified, demonstrate the local app or the video. Do not send a recruiter a localhost link: it only works on the computer running the server.
