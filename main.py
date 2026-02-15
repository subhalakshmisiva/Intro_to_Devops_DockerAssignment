import os
import time
from fastapi import FastAPI, Request
from pydantic import BaseModel
import uvicorn
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from fastapi.responses import Response
# Fix: Import directly from starlette to avoid ModuleNotFoundError
from starlette.middleware.base import BaseHTTPMiddleware

APP_VERSION = os.getenv("APP_VERSION", "1.0")
APP_TITLE = os.getenv("APP_TITLE", "FastAPI DevOps Application")

app = FastAPI(title=APP_TITLE, version=APP_VERSION)

REQUEST_COUNT = Counter('http_requests_total', 'Total HTTP requests', ['method', 'endpoint', 'status'])
REQUEST_DURATION = Histogram('http_request_duration_seconds', 'HTTP request duration', ['method', 'endpoint'])

class InfoResponse(BaseModel):
    APP_VERSION: str
    APP_TITLE: str

class PrometheusMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        start_time = time.time()
        response = await call_next(request)
        duration = time.time() - start_time
        REQUEST_COUNT.labels(
            method=request.method,
            endpoint=request.url.path,
            status=response.status_code
        ).inc()
        REQUEST_DURATION.labels(
            method=request.method,
            endpoint=request.url.path
        ).observe(duration)
        return response

app.add_middleware(PrometheusMiddleware)

@app.get("/get_info", response_model=InfoResponse)
async def get_info():
    return InfoResponse(APP_VERSION=APP_VERSION, APP_TITLE=APP_TITLE)

@app.get("/metrics")
async def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.get("/health")
async def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
