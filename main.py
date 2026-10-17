import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from pydantic import BaseModel
from workflow import build_graph
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg_pool import AsyncConnectionPool

DB_URI = os.environ.get("DB_URI", "postgresql://postgres:password@localhost:5432/postgres")

# Global variables for connection pool and compiled graph
pool = None
async_app = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global pool, async_app
    # Initialize a connection pool to Postgres
    async with AsyncConnectionPool(conninfo=DB_URI) as pool:
        # Initialize the checkpointer with the pool
        checkpointer = AsyncPostgresSaver(pool)
        await checkpointer.setup()
        
        # Compile graph with the active checkpointer
        builder = build_graph()
        async_app = builder.compile(checkpointer=checkpointer)
        
        yield

app = FastAPI(title="Enterprise AI QA Agent API", lifespan=lifespan)

class StartRequest(BaseModel):
    requirement_text: str

class ApprovalRequest(BaseModel):
    thread_id: str
    approved: bool

@app.post("/api/v1/qa/start")
async def start_qa_pipeline(payload: StartRequest):
    import uuid
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    
    initial_state = {
        "requirement_text": payload.requirement_text,
        "generated_test_cases": "",
        "user_approved": False,
        "automation_script": "",
        "execution_logs": "",
        "test_passed": False,
        "triage_summary": None
    }
    
    result = await async_app.ainvoke(initial_state, config)
    return {"thread_id": thread_id, "state": result}

@app.post("/api/v1/qa/approve")
async def approve_and_run(payload: ApprovalRequest):
    config = {"configurable": {"thread_id": payload.thread_id}}
    
    await async_app.aupdate_state(config, {"user_approved": payload.approved})
    result = await async_app.ainvoke(None, config)
    return {"thread_id": payload.thread_id, "state": result}