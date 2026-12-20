from functools import lru_cache
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from hrassist.assistant import Assistant
from hrassist.llm import chat
from hrassist.reports import department_report
from hrassist.search import PolicySearch
from hrassist.settings import LLM_MODEL, LLM_URL

app = FastAPI(title="HRAssist")


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)


@lru_cache
def assistant() -> Assistant:
    return Assistant(PolicySearch.from_database(), chat if LLM_URL else None)


@app.get("/api/status")
def status() -> dict:
    return {"model": LLM_MODEL if LLM_URL else None}


@app.post("/api/ask")
def ask(body: Question) -> dict:
    try:
        return assistant().ask(body.question).as_dict()
    except httpx.HTTPError as error:
        raise HTTPException(502, "The language model did not respond. Check that it is running.") from error


@app.get("/api/reports/departments")
def departments() -> list[dict]:
    return department_report()


app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True))
