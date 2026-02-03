import asyncio
import json
import logging
import time
from datetime import datetime, timezone
from typing import Dict
from uuid import uuid4

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, HttpUrl
from prometheus_client import (
    Counter,
    Histogram,
    generate_latest,
    CONTENT_TYPE_LATEST,
)

# ==================================================
# LOGGING SETUP (JSON, stdout, production-ready)
# ==================================================

logger = logging.getLogger("service-status-monitor")
logger.setLevel(logging.INFO)

handler = logging.StreamHandler()
handler.setLevel(logging.INFO)


class JsonFormatter(logging.Formatter):
    def format(self, record):
        log_record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        if hasattr(record, "extra_data"):
            log_record.update(record.extra_data)

        return json.dumps(log_record)


handler.setFormatter(JsonFormatter())
logger.addHandler(handler)

# ==================================================
# PROMETHEUS METRICS (DECLARATION ONLY)
# ==================================================

HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint"],
)

SERVICE_CHECK_TOTAL = Counter(
    "service_check_total",
    "Total service checks",
    ["service_name", "status"],
)

SERVICE_CHECK_LATENCY = Histogram(
    "service_check_latency_ms",
    "Service check latency in milliseconds",
    ["service_name"],
    buckets=(50, 100, 200, 500, 1000, 2000, 5000),
)

# ==================================================
# FASTAPI APP
# ==================================================

app = FastAPI(
    title="Service Status Monitor",
    description="API simples para monitorar a saúde de serviços",
    version="1.0.0",
)

logger.info("Application starting")

# ==================================================
# MODELS
# ==================================================

class ServiceCreate(BaseModel):
    name: str
    url: HttpUrl


class Service(ServiceCreate):
    id: str
    created_at: datetime


# ==================================================
# IN-MEMORY STORAGE
# ==================================================

services_db: Dict[str, Service] = {}
CHECK_INTERVAL_SECONDS = 30

# ==================================================
# BACKGROUND TASK
# ==================================================

async def check_services_periodically():
    logger.info("Service check task started")

    async with httpx.AsyncClient(timeout=5.0) as client:
        while True:
            for service in services_db.values():
                start_time = time.perf_counter()

                try:
                    response = await client.get(service.url)
                    latency_ms = int((time.perf_counter() - start_time) * 1000)

                    SERVICE_CHECK_TOTAL.labels(service.name, "UP").inc()
                    SERVICE_CHECK_LATENCY.labels(service.name).observe(latency_ms)

                    logger.info(
                        "Service check",
                        extra={
                            "extra_data": {
                                "event": "service_check",
                                "service_id": service.id,
                                "service_name": service.name,
                                "url": str(service.url),
                                "status": "UP",
                                "latency_ms": latency_ms,
                                "http_status": response.status_code,
                            }
                        },
                    )

                except Exception as e:
                    latency_ms = int((time.perf_counter() - start_time) * 1000)

                    SERVICE_CHECK_TOTAL.labels(service.name, "DOWN").inc()
                    SERVICE_CHECK_LATENCY.labels(service.name).observe(latency_ms)

                    logger.warning(
                        "Service check",
                        extra={
                            "extra_data": {
                                "event": "service_check",
                                "service_id": service.id,
                                "service_name": service.name,
                                "url": str(service.url),
                                "status": "DOWN",
                                "latency_ms": latency_ms,
                                "error": str(e),
                            }
                        },
                    )

            await asyncio.sleep(CHECK_INTERVAL_SECONDS)


# Global variable to hold the background task and prevent garbage collection
background_task = None

@app.on_event("startup")
async def startup_event():
    global background_task
    background_task = asyncio.create_task(check_services_periodically())
    logger.info("Background service check task scheduled")

# ==================================================
# ROUTES
# ==================================================

@app.get("/health", tags=["infra"])
def healthcheck():
    HTTP_REQUESTS_TOTAL.labels("GET", "/health").inc()
    return {
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/", tags=["infra"])
def root():
    HTTP_REQUESTS_TOTAL.labels("GET", "/").inc()
    return {
        "message": "Service Status Monitor is running",
    }


@app.post("/services", response_model=Service, tags=["services"])
def create_service(service: ServiceCreate):
    HTTP_REQUESTS_TOTAL.labels("POST", "/services").inc()

    service_id = str(uuid4())
    new_service = Service(
        id=service_id,
        name=service.name,
        url=service.url,
        created_at=datetime.now(timezone.utc),
    )

    services_db[service_id] = new_service
    logger.info("Service created", extra={"extra_data": {"service_id": service_id}})
    return new_service


@app.get("/services", response_model=list[Service], tags=["services"])
def list_services():
    HTTP_REQUESTS_TOTAL.labels("GET", "/services").inc()
    return list(services_db.values())


@app.get("/services/{service_id}", response_model=Service, tags=["services"])
def get_service(service_id: str):
    HTTP_REQUESTS_TOTAL.labels("GET", "/services/{id}").inc()

    service = services_db.get(service_id)
    if not service:
        logger.warning(
            "Service not found",
            extra={"extra_data": {"service_id": service_id}},
        )
        raise HTTPException(status_code=404, detail="Service not found")

    return service


@app.get("/metrics", tags=["metrics"])
def metrics():
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )
