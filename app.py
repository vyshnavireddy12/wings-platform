import os
from fastapi import FastAPI
from contextlib import asynccontextmanager
from dotenv import load_dotenv

# Load env variables (AWS credentials, Gemini API keys, etc.)
load_dotenv()
print(f"[DEBUG] Loaded AWS_ACCESS_KEY_ID: {os.environ.get('AWS_ACCESS_KEY_ID', 'MISSING')[:5]}...")
print(f"[DEBUG] Loaded GEMINI_API_KEY: {os.environ.get('GEMINI_API_KEY', 'MISSING')[:5]}...")

from agents.governance_brain import build_governance_graph
from routers.governance import router as governance_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize async connections and compile graph
    print("WINGS Platform starting up...")
    print("Compiling LangGraph orchestrator...")
    app.state.graph = build_governance_graph()
    yield
    # Shutdown: Close connections
    print("WINGS Platform shutting down...")

from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="WINGS Governance Platform API",
    description="Autonomous multi-agent cloud governance platform for startups.",
    version="0.1.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(governance_router)

@app.get("/")
async def root():
    return {"status": "healthy", "service": "WINGS Core API"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
