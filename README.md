# AI QA Agent

AI QA Agent is a small FastAPI service that accepts a QA task, uses Gemini to
create a test plan and a simulated execution report, and streams progress back
to a browser dashboard or API client. It can optionally checkpoint workflow
state in PostgreSQL and upload the report to Google Cloud Storage.

## How it works

The runnable application is in `main.py`:

1. `POST /agent/run-stream` accepts a JSON object containing a `task`.
2. A LangGraph planner node asks Gemini (`gemini-3.8-flash`) for a three-step
   test plan.
3. An executor node asks Gemini to simulate assertions and produce a QA
   execution report. This is an AI-generated report, not the result of
   executing browser tests.
4. If configured, the report is uploaded to Cloud Storage. The graph streams
   node updates to the caller as plain text.

The root page (`GET /`) provides a simple dashboard for submitting tasks and
viewing the stream. `GET /health` returns a basic health response.

PostgreSQL checkpointing is optional: when `DB_URI` is set, the application
initializes a LangGraph PostgreSQL checkpointer during startup and passes it to
the graph. Without it, the graph runs without checkpoint persistence.

## Getting started

Requirements: Python 3.11 or later, a Gemini API key, and (optionally) access
to PostgreSQL and Google Cloud Storage.

1. Create and activate a virtual environment.
2. Install dependencies and the Playwright Chromium browser:

   ```bash
   python -m pip install -r requirements.txt
   playwright install chromium
   ```

3. Set the Gemini API key:

   ```bash
   export GEMINI_API_KEY="your-api-key"
   ```

4. Optionally configure persistence and report uploads:

   ```bash
   export DB_URI="postgresql://user:password@host:5432/database"
   export GCS_BUCKET_NAME="your-bucket-name"
   ```

   Cloud Storage access also requires Google Cloud credentials, for example
   Application Default Credentials.

5. Start the service:

   ```bash
   uvicorn main:app --reload
   ```

   Open `http://localhost:8000` for the dashboard. The server also provides a
   `POST /agent/run-stream` endpoint. For example:

   ```bash
   curl -N http://localhost:8000/agent/run-stream \
     -H 'Content-Type: application/json' \
     -d '{"task":"Create a QA plan for the checkout flow"}'
   ```

   The request returns a plain-text stream. Set `PORT` to choose a different
   port when running `python main.py` or in the Docker image.

## Project files

| File | Purpose |
| --- | --- |
| `main.py` | FastAPI app, dashboard, health and streaming endpoints, Gemini workflow, and optional PostgreSQL/Cloud Storage integrations. |
| `nodes.py` | Defines the `QAState` TypedDict used by the separate QA workflow prototype. |
| `state.py` | Gemini-backed test-case generation, Playwright-script generation/execution, and failure-triage functions. |
| `workflow.py` | LangGraph definition for the separate approval-based QA workflow prototype. |
| `test_execution.py` | Example Playwright login tests; the prototype automation node overwrites this file when invoked. |
| `requirements.txt` | Python dependencies. |
| `Dockerfile` | Builds a Python 3.11 container, installs Chromium, and starts Uvicorn. |

## Separate workflow prototype

`nodes.py`, `state.py`, and `workflow.py` describe an approval-based flow for
generating Gherkin cases, generating and running Playwright automation, and
triaging failed test logs. This flow is separate from the FastAPI workflow in
`main.py`, and is not what `/agent/run-stream` runs. Its current module
imports do not match where the state type and node functions are defined, so
it needs wiring fixes before it can be built and used.

The checked-in Playwright example targets `http://localhost:3000` and uses
placeholder selectors and credentials. It is not automatically invoked by
the live endpoint. To run the sample tests, first start the application under
test at that URL, update the selectors and test account in
`test_execution.py`, then run:

```bash
pytest test_execution.py
```

Generated scripts from the prototype execute as local Python subprocesses.
Treat generated code as untrusted; add isolation and safeguards before using
that flow against sensitive systems.
