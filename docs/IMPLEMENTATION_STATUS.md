# Recruiter-demo implementation status

Updated 5 December 2026. The local application and presentation package are ready. Public hosting and live cloud-provider verification remain pending account access and a configured cloud key.

## Phase gates

| Phase | Result | Acceptance evidence |
| --- | --- | --- |
| Understand and preserve existing flow | Complete | ATS scoring dictionaries and algorithm retained; normal interview still uses 15 questions and two evaluation workers. |
| Explain the project in the app | Complete | Five-stop walkthrough, optional explanation panels, actual provider metadata, and current-source expanders. |
| Prepare reproducible demonstration material | Complete | Fictional text PDF, matching fictional answers, complete real model example, downloadable report, presenter guide, and captioned backup video. |
| Local functional verification | Complete with boundaries below | Automated app flow and failure checks; browser PDF upload, navigation, responsive layouts, and recorded example display. |
| Publish release branch | Complete | Remote branch `codex/recruiter-walkthrough` verified at `7fcf18e` for the completed presentation package; subsequent documentation-only commits record deployment progress. Application implementation: `9444e0a`. |
| Public Streamlit launch | Pending owner account step | Sign in, approve any required GitHub connection, configure secrets, deploy, and verify the returned public URL. |

## Verification evidence

- `python -m pytest tests -q`: **16 passed**, with one inherited PyPDF2 deprecation warning. Checks cover provider failures and safe errors, disabled cloud-host Ollama, PDF handling, filenames, full 15-answer Streamlit AppTest flow, failed disk writes, session isolation, out-of-order futures, interrupted report reruns, explanation toggles, source/tour views, and saved example consistency. Provider replies are mocked in UI regression tests.
- The fictional PDF was uploaded through the real local browser UI with Python Backend selected: 151 words, seven matched keywords, raw score 26, Intermediate tier. The scoring calculation remains the existing substring-weight sum.
- Desktop and narrow-screen layouts were inspected. Home navigation, tour stops, source expanders, and the recorded example were exercised. Screenshots are in `docs/screenshots/`.
- A separate real provider capture generated 15 questions and evaluated 15 fictional answers through Ollama `qwen3.5:9b`, with `OLLAMA_THINK=false`. Generation trace: 28.693 seconds. All evaluations completed; total 125, average 8.33/10. The saved trace is execution evidence, not an accuracy benchmark or a cloud latency claim.
- The capture helper submitted evaluations one at a time to accommodate the local model's single slot. The application itself still uses two workers. A full real-provider 15-answer browser interview was not completed; the full UI regression uses mocks and the real provider run uses the application's core functions.
- The recorded-report download control is rendered. Browser download-event automation timed out, so a completed browser download was not verified. Download content and report formatting are covered by automated checks; repeat the browser download check on the deployed site.
- The backup video is 72 seconds of edited still screenshots, H.264 with an optional English subtitle track, and no audio. FFprobe confirmed its duration and streams; FFmpeg decoded the complete file without errors, and an encoded frame was visually checked. It is not a continuous live-session recording.

## Preserved behavior and small fixes

No model-accuracy tuning or ATS weight changes were introduced. Presentation work adds observability without triggering model requests. Minor reliability changes handle blank/unreadable PDFs, indented numbered questions, safe unique filenames, failed local writes, safe provider errors, and duplicate report collection after a rerun. Cloud hosts can explicitly disable local Ollama.

Active interview data remains in Streamlit session state. Refreshes, disconnections, or server restarts can lose unfinished work. Failed evaluations currently contribute zero and are visibly flagged. Scanned PDFs need OCR, which is outside this implementation. The inherited PyPDF2 deprecation warning remains; no parser migration was added.

## Remaining deployment steps

1. Follow [DEPLOYMENT.md](DEPLOYMENT.md) with root `app.py`, Python 3.12, and the release branch.
2. The owner signs in to Streamlit and handles account permissions/terms. Add `GROQ_API_KEY` privately in hosting secrets, plus the chosen available `GROQ_MODEL` and `ENABLE_OLLAMA="false"`. Never paste the key into chat or commit it.
3. Verify the hosted app in fresh sessions: PDF upload/result, 15-question interview, report/downloads, and session isolation. Check failed-provider messaging as well.
4. Record the actual public URL and release SHA in README and this file only after those checks pass.

There is no verified public deployment URL yet. The independent tour, recorded example, and ATS path do not need a model key; live AI generation and evaluation do.
