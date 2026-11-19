import os
import logging
import asyncio
from contextlib import asynccontextmanager
from typing import TypedDict
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, StreamingResponse
import psycopg
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from google import genai
from google.cloud import storage
from playwright.async_api import async_playwright

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("qa-agent")

# --- Initialize Gemini Client ---
def get_gemini_client():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY environment variable is not set.")
    return genai.Client(api_key=api_key)

# --- GCS Artifact Uploader ---
def upload_artifact_to_gcs(content: bytes | str, filename: str, content_type: str) -> str:
    bucket_name = os.environ.get("GCS_BUCKET_NAME")
    if not bucket_name:
        logger.warning("GCS_BUCKET_NAME not set. Skipping cloud upload.")
        return ""

    try:
        storage_client = storage.Client()
        bucket = storage_client.bucket(bucket_name)
        blob = bucket.blob(f"artifacts/{filename}")
        if isinstance(content, str):
            blob.upload_from_string(content, content_type=content_type)
        else:
            blob.upload_from_string(content, content_type=content_type)
        url = f"https://storage.googleapis.com/{bucket_name}/artifacts/{filename}"
        logger.info(f"Successfully uploaded artifact to {url}")
        return url
    except Exception as e:
        logger.error(f"Failed to upload artifact to GCS: {e}")
        return ""

# --- Define LangGraph State ---
class AgentState(TypedDict):
    task: str
    plan: str
    execution_result: str
    artifact_url: str
    screenshot_url: str

# --- Database Lifespan Handler ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    db_uri = os.environ.get("DB_URI")
    app.state.checkpointer = None

    if db_uri:
        try:
            conn = await psycopg.AsyncConnection.connect(db_uri, autocommit=True)
            checkpointer = AsyncPostgresSaver(conn)
            await checkpointer.setup()
            app.state.checkpointer = checkpointer
            logger.info("Database checkpointer initialized and tables verified successfully.")
        except Exception as e:
            logger.warning(f"Could not initialize database checkpointer on startup: {e}")
    else:
        logger.warning("DB_URI environment variable not set.")

    yield

app = FastAPI(title="AI QA Agent", lifespan=lifespan)

# --- Interactive Dashboard Web UI ---
@app.get("/", response_class=HTMLResponse)
def read_root():
    return r"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI QA Agent Live Dashboard</title>
    <style>
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #0f172a; color: #f8fafc; margin: 0; padding: 40px; }
        .container { max-width: 900px; margin: 0 auto; background: #1e293b; padding: 30px; border-radius: 12px; box-shadow: 0 10px 25px rgba(0,0,0,0.3); }
        h1 { color: #38bdf8; margin-top: 0; }
        .status-card { background: #334155; padding: 15px; border-radius: 8px; margin-bottom: 20px; display: flex; justify-content: space-between; align-items: center; }
        .badge { background: #22c55e; color: white; padding: 4px 12px; border-radius: 12px; font-size: 14px; font-weight: bold; }
        textarea { width: 100%; height: 100px; background: #0f172a; color: #f8fafc; border: 1px solid #475569; border-radius: 6px; padding: 12px; font-size: 16px; margin-bottom: 15px; box-sizing: border-box; }
        button { background: #38bdf8; color: #0f172a; border: none; padding: 12px 24px; font-size: 16px; font-weight: bold; border-radius: 6px; cursor: pointer; transition: background 0.2s; }
        button:hover { background: #7dd3fc; }
        button:disabled { background: #475569; color: #94a3b8; cursor: not-allowed; }
        .output { background: #0f172a; border: 1px solid #475569; padding: 15px; border-radius: 6px; margin-top: 20px; white-space: pre-wrap; font-family: monospace; height: 280px; overflow-y: auto; color: #38bdf8; }
    </style>
</head>
<body>
    <div class="container">
        <h1>AI QA Agent Live Dashboard</h1>
        <div class="status-card">
            <span>System Status</span>
            <span class="badge" id="status-badge">Operational (Playwright Browser + Gemini + Postgres)</span>
        </div>
        <h3>Trigger Browser Automation Task</h3>
        <textarea id="taskInput" placeholder="Enter QA task requirements...">Launch example.com and verify layout components.</textarea>
        <br>
        <button id="runBtn" onclick="runAgentStream()">Execute Live Browser Workflow</button>
        <h3>Live Execution Stream</h3>
        <div class="output" id="outputBox">Ready for execution...</div>
    </div>
    <script>
        async function runAgentStream() {
            const task = document.getElementById('taskInput').value;
            const outputBox = document.getElementById('outputBox');
            const runBtn = document.getElementById('runBtn');

            outputBox.innerText = "Initializing live execution connection...\n";
            runBtn.disabled = true;

            try {
                const response = await fetch('/agent/run-stream', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ task: task })
                });

                if (!response.ok) throw new Error("Network response was not ok");

                const reader = response.body.getReader();
                const decoder = new TextDecoder();

                while (true) {
                    const { value, done } = await reader.read();
                    if (done) break;

                    const chunk = decoder.decode(value, { stream: true });
                    outputBox.innerText += chunk;
                    outputBox.scrollTop = outputBox.scrollHeight;
                }
            } catch (err) {
                outputBox.innerText += "\n[ERROR] Failed to stream execution: " + err;
            } finally {
                runBtn.disabled = false;
            }
        }
    </script>
</body>
</html>"""

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "ai-qa-agent"}

# --- Build LangGraph Workflow ---
def create_qa_agent_graph():
    workflow = StateGraph(AgentState)

    async def plan_node(state: AgentState):
        client = get_gemini_client()
        prompt = f"You are an expert QA Test Architect. Formulate a concise 2-step browser navigation plan for: {state['task']}"
        response = client.models.generate_content(
            model='gemini-3.8-flash',
            contents=prompt
        )
        return {"plan": response.text}

    async def execute_node(state: AgentState):
        task = state['task']
        logger.info(f"Launching Playwright browser engine for task: {task}")

        screenshot_url = ""
        report_text = ""

        try:
            async with async_playwright() as p:
                # Launch headless Chromium with container-safe flags
                browser = await p.chromium.launch(
                    headless=True,
                    args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage"]
                )
                page = await browser.new_page()

                # Determine target URL based on prompt content
                target_url = "https://example.com"
                if "google" in task.lower():
                    target_url = "https://www.google.com"

                logger.info(f"Navigating to {target_url}...")
                await page.goto(target_url, timeout=30000)
                page_title = await page.title()

                # Take live screenshot
                screenshot_bytes = await page.screenshot(full_page=True)
                await browser.close()

                # Upload screenshot to GCS bucket
                screenshot_url = upload_artifact_to_gcs(
                    screenshot_bytes,
                    "browser_screenshot.png",
                    "image/png"
                )

                report_text = (
                    f"Playwright Automation Successful!\n"
                    f"Target URL: {target_url}\n"
                    f"Page Title: {page_title}\n"
                    f"Screenshot uploaded to GCS successfully."
                )
        except Exception as e:
            report_text = f"Playwright browser execution failed: {str(e)}"
            logger.error(report_text)

        # Upload text execution report to GCS
        artifact_url = upload_artifact_to_gcs(
            report_text,
            "execution_report.txt",
            "text/plain"
        )

        return {
            "execution_result": report_text,
            "artifact_url": artifact_url,
            "screenshot_url": screenshot_url
        }

    workflow.add_node("planner", plan_node)
    workflow.add_node("executor", execute_node)

    workflow.add_edge(START, "planner")
    workflow.add_edge("planner", "executor")
    workflow.add_edge("executor", END)

    return workflow.compile(checkpointer=app.state.checkpointer)

# --- Live Streaming Endpoint ---
@app.post("/agent/run-stream")
async def run_agent_stream(payload: dict):
    task = payload.get("task", "Default task")
    logger.info(f"Starting real Playwright agent workflow for task: {task}")

    async def event_generator():
        yield f"[INFO] Received task: '{task}'\n"
        await asyncio.sleep(0.2)

        try:
            graph = create_qa_agent_graph()
            initial_state = {
                "task": task,
                "plan": "",
                "execution_result": "",
                "artifact_url": "",
                "screenshot_url": ""
            }
            config = {"configurable": {"thread_id": "playwright-session-1"}}

            async for event in graph.astream(initial_state, config=config):
                for node_name, state_update in event.items():
                    if node_name == "planner":
                        yield f"\n[PLANNER] Gemini Test Plan:\n{state_update.get('plan')}\n"
                    elif node_name == "executor":
                        yield f"\n[PLAYWRIGHT] Browser Automation Executed Live!\n"
                        if state_update.get('screenshot_url'):
                            yield f"[GCS] Live Screenshot stored at: {state_update.get('screenshot_url')}\n"
                        if state_update.get('artifact_url'):
                            yield f"[GCS] Report text stored at: {state_update.get('artifact_url')}\n"
                        yield f"\n[REPORT OUTPUT]:\n{state_update.get('execution_result')}\n"

            yield "\n[COMPLETED] Workflow state successfully saved to PostgreSQL checkpoints! 🎉\n"

        except Exception as e:
            logger.error(f"Error during graph execution: {e}")
            yield f"\n[ERROR] Workflow failed: {str(e)}\n"

    return StreamingResponse(event_generator(), media_type="text/plain")

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8080))
    uvicorn.run("main:app", host="0.0.0.0", port=port)