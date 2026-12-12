# Streamlit Community Cloud deployment

Current public app: [smarthire-paraspingale.streamlit.app](https://smarthire-paraspingale.streamlit.app/). Deployed on 12 December 2026 from `codex/recruiter-walkthrough`. Home, tour, sample resume scoring, a complete 15-answer interview, report download, and new-interview reset were verified. Groq free-tier limits can still affect later runs; see [implementation status](IMPLEMENTATION_STATUS.md).

## Release configuration

- Repository: `paraspingale-hub/Interview_ats_Assist`.
- Branch: `codex/recruiter-walkthrough` (use the latest verified commit).
- Main file: `app.py` at repository root.
- Python: 3.12 in Advanced settings.
- Install from `requirements.txt`; development tools are separate.
- Choose an available `streamlit.app` subdomain in the dashboard; record the returned URL in README after successful verification.

## Credentials

Enter root-level TOML secrets in the Streamlit hosting dashboard. For local development only, the same content can go in the ignored `.streamlit/secrets.toml`:

```toml
GROQ_API_KEY = "your-key-entered-locally"
GROQ_MODEL = "openai/gpt-oss-20b"
ENABLE_OLLAMA = "false"
```

Never commit secrets or paste keys into the chat. Check that the selected model is available to your account. Gemini is optional: configure `GEMINI_API_KEY` and `GEMINI_MODEL` only after verifying an available model with your account. The historical Gemini default remains for local compatibility; it is not a verified hosted model choice.

Cloud launch requires Groq to generate a valid 15-question list and evaluate an answer successfully. If it cannot, do not describe the AI path as deployed and verified. The tour and ATS path are independently usable.

## Publish and verify

1. Review changes and tests, then commit and push the release branch.
2. Open [Streamlit Community Cloud](https://share.streamlit.io), sign in, choose the repository/branch and root entry point, then configure Python and secrets.
3. Deploy. Wait for a running application rather than treating an accepted build as success.
4. In a fresh browser session, check Home, walkthrough, sample download, PDF upload and scoring, a full interview, questions/report downloads, and new interview.
5. Check a second browser session to confirm no cross-session report or answer visibility.
6. Save the verified public URL and release SHA in README and the implementation status.

Hosting may require the owner to sign in or approve GitHub access. Those account actions cannot be replaced by a local preview.

## Before a recruiter call

Open the application at least 10 minutes early, wake it if needed, and generate a question set. Confirm API quota, the sample PDF, recorded report, and downloads. Use fictional data. Keep the recorded walkthrough video available independently of the provider.

## Storage and rollback

Server files are temporary convenience copies. Download content lives in the current session and is available even when disk writes fail. Do not treat hosting disk space as durable storage.

Keep the previous verified commit. If a release fails, redeploy that commit/branch in the dashboard; do not erase history or reset unrelated work. Read hosted build logs and safe provider errors before retrying.

References: [Deploy](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy), [Secrets](https://docs.streamlit.io/deploy/concepts/secrets), [Hosting sleep behavior](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app).
