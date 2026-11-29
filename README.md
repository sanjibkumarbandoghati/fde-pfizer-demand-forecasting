# The Pfizer Channel Engagement: learner pack

## Run the Streamlit demo

The finished demo is the root [app.py](./app.py). It uses the supplied data pack for deterministic KPIs, expiry-risk analysis, and a transparent three-month demand baseline. The optional AI copilot uses OpenAI only when a key is supplied.

```bash
source .venv/bin/activate
streamlit run app.py
```

## Run the FastAPI validation service

The same deterministic analytics are exposed as a JSON API for integration testing and leadership-demo validation:

```bash
source .venv/bin/activate
uvicorn api:app --reload --port 8000
```

Open `http://127.0.0.1:8000/docs` for interactive API documentation. Streamlit remains available at `http://127.0.0.1:8501`.

For local development, copy `.env.example` to `.env` and add your key, or enter it in the AI copilot tab. The `.env` file is git-ignored. For deployment, use the hosting platform's encrypted secrets instead.

The original [starter/](./starter/) folder is retained as the reference skeleton from the learner pack.

## GitHub and Streamlit deployment

This repository is designed to be public only when the supplied teaching-case
data is confirmed to be synthetic. Do not add real customer, employee, patient,
commercially confidential, or regulated information.

1. Create a public GitHub repository without adding a README, `.gitignore`, or license a second time.
2. Push this project, then deploy the root `app.py` with Streamlit Community Cloud.
3. In the deployment's **Secrets** settings, add only:

   ```toml
   OPENAI_API_KEY = "your-key"
   ```

   The dashboard works without this secret. Never commit `.env`, `.streamlit/secrets.toml`, or a real key.
4. Rotate any key that has ever been stored in a local file, terminal output, screenshot, commit, or chat transcript.

The FastAPI service is optional. It disables cross-origin access unless
`ALLOWED_ORIGINS` is explicitly configured, and its `/api/ask` endpoint uses
the deterministic evidence fallback by default. To enable server-side model
calls, set both `ENABLE_REMOTE_MODEL=true` and `OPENAI_API_KEY` in the hosting
platform's secret settings; this should only be done behind authentication and
rate limiting.

Start with [`01_readers_guide.pdf`](./docs/source-material/01_readers_guide.pdf), then read [`02_project_brief.pdf`](./docs/source-material/02_project_brief.pdf).

**Submissions open on Fri 20 Nov. The deadline is Sun 22 Nov, end of day. Projects submitted after the deadline will not be considered for evaluation.**

| File | What it is |
|---|---|
| `docs/source-material/01_readers_guide.pdf` | What is in the pack, what is missing on purpose, and how to work through it |
| `docs/source-material/02_project_brief.pdf` | The goal, what you hand in, what you can use, limits, and how you are evaluated |
| `docs/source-material/03_build_and_deploy_guide.pdf` | Building with an AI coding agent, folder layout, frontend, and deploying on Vercel step by step |
| `docs/design/` | Architecture, leadership pitch, analysis notes, and setup notes |
| `assets/submission/` | Supporting dashboard screenshots and brand artwork |
| `data-pack/01` to `06` | Six client documents |
| `data-pack/data/` | Seven raw extracts from the client's systems |
| `data-pack/voice-notes/` | Six recordings forwarded by field, CFA and office staff |
| `starter/` | Optional skeleton app for the recommended path |

Fictional teaching case created by FDE Academy. Pfizer Limited is not involved. Publish only after confirming all included data and media are synthetic and cleared for public release.
