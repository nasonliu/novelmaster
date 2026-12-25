"""FastAPI entry point for NovelMaster (叙事工坊)."""

from __future__ import annotations

import re
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.database import init_db
from app.llm.providers import ProviderError
from app.routers import projects, settings, studio
from app.services.activity import current_project_id

_PROJECT_PATH_RE = re.compile(r"^/api/projects/([^/]+)/")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="NovelMaster 叙事工坊 API",
    version="0.1.0",
    lifespan=lifespan,
)


@app.exception_handler(ProviderError)
async def provider_error_handler(_request: Request, exc: ProviderError):
    return JSONResponse(status_code=502, content={"detail": str(exc)})


@app.exception_handler(ValueError)
async def value_error_handler(_request: Request, exc: ValueError):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.exception_handler(ValidationError)
async def validation_error_handler(_request: Request, exc: ValidationError):
    errs = exc.errors()
    if errs:
        first = errs[0]
        msg = f"模型返回字段格式不完整：{first.get('loc')} - {first.get('msg')}"
    else:
        msg = f"模型返回字段校验失败：{exc}"
    return JSONResponse(status_code=422, content={"detail": msg})

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def bind_project_activity_context(request: Request, call_next):
    path = request.url.path
    match = _PROJECT_PATH_RE.match(path)
    if match and not path.endswith(("/activity", "/activity/cancel")):
        token = current_project_id.set(match.group(1))
        try:
            return await call_next(request)
        finally:
            current_project_id.reset(token)
    return await call_next(request)

app.include_router(settings.router)
app.include_router(projects.router)
app.include_router(studio.router)
