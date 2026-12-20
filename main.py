from fastapi import FastAPI, HTTPException
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from fastapi import Request, Response
import time
import socket
import os
from pathlib import Path
from contextlib import asynccontextmanager

from psycopg import Error as DatabaseError
from psycopg_pool import PoolTimeout, PoolClosed
from starlette.concurrency import run_in_threadpool

from database import create_connection_pool, check_database

RUNTIME_FAULT_MARKER = Path('/tmp/devsecops-runtime-fault')

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.db_pool = None
    app.state.database_enabled = os.getenv("DB_ENABLED", "false").lower() == "true"

    try:
        if app.state.database_enabled:
            app.state.db_pool = await run_in_threadpool(create_connection_pool)
            await run_in_threadpool(app.state.db_pool.open, wait=False)
        yield
    finally:
        if app.state.db_pool is not None:
            await run_in_threadpool(app.state.db_pool.close)
            app.state.db_pool = None


app = FastAPI(title="DevSecOps Mini Project", lifespan=lifespan)

HTTP_REQUESTS = Counter("http_requests_total", "HTTP requests", ["method", "handler", "status"])
HTTP_DURATION = Histogram("http_request_duration_seconds", "HTTP request duration", ["method", "handler"])


@app.middleware("http")
async def collect_metrics(request: Request, call_next):
    if request.url.path == "/metrics":
        return await call_next(request)
    started = time.perf_counter()
    status = "5xx"
    try:
        response = await call_next(request)
        status = f"{response.status_code // 100}xx"
        return response
    finally:
        route = request.scope.get("route")
        handler = getattr(route, "path", "unmatched")
        HTTP_REQUESTS.labels(request.method, handler, status).inc()
        HTTP_DURATION.labels(request.method, handler).observe(time.perf_counter() - started)


@app.get("/metrics", include_in_schema=False)
def metrics():
    return Response(generate_latest(), headers={"Content-Type": CONTENT_TYPE_LATEST})


@app.get("/")
def home():
    return {
        "application": "devsecops-api",
        "status": "running",
        "hostname": socket.gethostname()
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/version")
def get_version():
    return {
        "application": "devsecops-api",
        "version": "v4",
        "deployment": "blue-green"
    }


@app.get("/predict")
def predict():
    if os.getenv("FAULT_INJECTION_ENABLED", "false").lower() == "true":
        raise HTTPException(status_code=500, detail="Controlled lab failure")
    if (os.getenv("RUNTIME_FAULT_ENABLED", "false").lower() == "true"
            and RUNTIME_FAULT_MARKER.is_file()):
        raise HTTPException(status_code=500, detail="Controlled runtime lab failure")
    return {
        "prediction": "approved",
        "status": "success",
        "model_version": "v4"
    }


@app.get("/ready")
def readiness(request: Request):
    if not getattr(request.app.state, "database_enabled",
                   os.getenv("DB_ENABLED", "false").lower() == "true"):
        return {"status": "ready", "database": "disabled"}

    pool = getattr(request.app.state, "db_pool", None)
    if pool is not None:
        try:
            if check_database(pool):
                return {"status": "ready", "database": "connected"}
        except (DatabaseError, PoolTimeout, PoolClosed):
            pass

    raise HTTPException(status_code=503, detail="Database unavailable")
