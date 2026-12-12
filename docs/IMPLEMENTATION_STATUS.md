# Recruiter-demo implementation status

Updated 12 December 2026. The public app is running at [smarthire-paraspingale.streamlit.app](https://smarthire-paraspingale.streamlit.app/). A complete hosted 15-answer interview, report download, and new-interview reset passed with Groq after the model and retry fixes. Free-tier limits can still vary with usage.

## Phase gates

| Phase | Result | Acceptance evidence |
| --- | --- | --- |
| Understand and preserve existing flow | Complete | ATS scoring dictionaries and algorithm retained; normal interview still uses 15 questions and two evaluation workers. |
| Explain the project in the app | Complete | Five-stop walkthrough, optional explanation panels, actual provider metadata, and current-source expanders. |
| Prepare reproducible demonstration material | Complete | Fictional text PDF, matching fictional answers, complete real model example, downloadable report, presenter guide, and captioned backup video. |
| Local functional verification | Complete with boundaries below | Automated app flow and failure checks; browser PDF upload, navigation, responsive layouts, and recorded example display. |
| Publish release branch | Complete | Remote branch `codex/recruiter-walkthrough` verified at `7fcf18e` for the completed presentation package; subsequent documentation-only commits record deployment progress. Application implementation: `9444e0a`. |
| Public Streamlit launch | Complete for recruiter demo | Streamlit Community Cloud runs `codex/recruiter-walkthrough`, root `app.py`, Python 3.12. Hosted home, walkthrough, sample PDF scoring, 15-answer interview, report download, and new-interview reset were verified. A separate-session isolation check remains unrun. |

## Verification evidence

- On 12 December 2026, the public site loaded at the URL above. The hosted fictional PDF with Python Backend produced 151 extracted words, seven matched keywords, raw score 26, and Intermediate tier. The hosted walkthrough loaded. Before the owner added a key, starting an interview showed missing Groq and Gemini keys.
- After a Groq key was added privately, the retired free-tier model returned HTTP 404. The application now maps that model ID to Groq's recommended `openai/gpt-oss-20b`. A rapid 15-answer run had four evaluations limited by HTTP 429; a second run with initial bounded retries had one. After extending the retry window, a paced hosted run generated 15 questions, evaluated all 15 answers without provider failures, rendered and downloaded the report, and reset to setup with Start New Interview. The test used fictional placeholder answers; its scores are not an accuracy benchmark.
- The local checkout at `f3519eb` passed `16` tests with one PyPDF2 deprecation warning before this documentation update. The hosted deployment was built from the earlier published `5b2acbc` commit. No live cloud-provider test was possible without a key.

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

1. Keep the Groq key in Streamlit's private Secrets settings. Use `GROQ_MODEL="openai/gpt-oss-20b"` when editing settings; the application also maps the retired ID. Keep `ENABLE_OLLAMA="false"`. Never paste the key into chat or commit it.
2. Verify session isolation in two fresh browser sessions before making privacy claims about shared usage.
3. Check quota and app wake-up before a recruiter call; this successful run does not guarantee provider availability at every future time.

The public URL is verified for the home page, guided tour, ATS sample, full 15-answer interview, report download, and new-interview reset. Live evaluation depends on Groq's free-tier quota; limited evaluations are marked in the report rather than presented as candidate scores.
