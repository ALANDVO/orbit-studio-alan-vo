from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from contextlib import asynccontextmanager
from typing import Optional
import uvicorn

from app.crud import create_issue, get_issue, get_issues, update_issue, delete_issue
from app.database import init_db, get_session, AsyncSession, engine
from app.models import Issue, IssuePhase
from app.schemas import IssueCreate, IssueUpdate, IssueResponse, IssueListResponse

class Settings(BaseModel):
    app_name: str = "orbit-studio"
    environment: str = "development"
    demo_mode: bool = False
    llm_provider: str = "openai-compatible"
    llm_model: str = "gpt-4o-mini"
    llm_base_url: str = "https://api.openai.com/v1"
    llm_api_key: str = ""

settings = Settings()

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    docs_url="/docs",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class HealthResponse(BaseModel):
    status: str

@app.get("/health", response_model=HealthResponse)
async def health_check():
    return HealthResponse(status="healthy")

@app.get("/")
async def root():
    return {"message": "Orbit Studio API", "version": "1.0.0", "docs": "/docs"}

@app.post("/api/issues", response_model=IssueResponse, status_code=201)
async def create_issue_endpoint(issue: IssueCreate, session: AsyncSession = Depends(get_session)):
    db_issue = await create_issue(session, issue)
    return db_issue

@app.get("/api/issues", response_model=IssueListResponse)
async def list_issues(
    session: AsyncSession = Depends(get_session),
    page: int = 1,
    page_size: int = 20,
    phase: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
):
    items, total = await get_issues(session, page, page_size, phase, search)
    return {"items": items, "total": total, "page": page, "page_size": page_size, "total_pages": (total + page_size - 1) // page_size if total > 0 else 0}

@app.get("/api/issues/{issue_id}", response_model=IssueResponse)
async def get_issue_endpoint(issue_id: int, session: AsyncSession = Depends(get_session)):
    db_issue = await get_issue(session, issue_id)
    if not db_issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    return db_issue

@app.put("/api/issues/{issue_id}", response_model=IssueResponse)
async def update_issue_endpoint(issue_id: int, issue_update: IssueUpdate, session: AsyncSession = Depends(get_session)):
    db_issue = await update_issue(session, issue_id, issue_update)
    if not db_issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    return db_issue

@app.delete("/api/issues/{issue_id}", status_code=204)
async def delete_issue_endpoint(issue_id: int, session: AsyncSession = Depends(get_session)):
    success = await delete_issue(session, issue_id)
    if not success:
        raise HTTPException(status_code=404, detail="Issue not found")

class ExplainResponse(BaseModel):
    explanation: str
    provider: str
    model: str

@app.post("/api/issues/{issue_id}/explain", response_model=ExplainResponse)
async def explain_issue(issue_id: int, session: AsyncSession = Depends(get_session)):
    db_issue = await get_issue(session, issue_id)
    if not db_issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    
    provider = settings.llm_provider
    model = settings.llm_model
    
    # Graceful degradation: no LLM key configured
    if not settings.llm_api_key:
        explanation = f"Advisory: Issue '{db_issue.title}' is in phase '{db_issue.phase}'. Consider reviewing for completeness and clarity."
        return ExplainResponse(explanation=explanation, provider=provider, model=model)
    
    # Real LLM explanation would be generated here, using configured base URL
    explanation = f"LLM explanation for issue ID {issue_id} using {provider}/{model} at {settings.llm_base_url}."
    return ExplainResponse(explanation=explanation, provider=provider, model=model)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
