"""HTTP-интерфейс для эксплуатации и общий цикл фоновой задачи."""
import logging
import os
import time
from pathlib import Path

import psycopg
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram, generate_latest
from prometheus_client.exposition import CONTENT_TYPE_LATEST

from . import db

VERSION = os.getenv("APP_VERSION", "dev")
STATIC = Path(__file__).with_name("static")
log = logging.getLogger("service")


def create_api(title, business_gauges):
    app = FastAPI(title=title, version=VERSION)
    app.mount("/static", StaticFiles(directory=STATIC), name="assets")
    registry = CollectorRegistry()
    requests = Counter("app_http_requests_total", "Requests", ["route", "code"], registry=registry)
    latency = Histogram("app_http_request_duration_seconds", "HTTP duration", ["route"],
                        registry=registry)

    @app.middleware("http")
    async def record(request: Request, call_next):
        start = time.monotonic()
        code = 500
        try:
            response = await call_next(request)
            code = response.status_code
            return response
        finally:
            # Группируем по шаблону пути, без пользовательских идентификаторов.
            route = getattr(request.scope.get("route"), "path", "other")
            requests.labels(route, str(code)).inc()
            latency.labels(route).observe(time.monotonic() - start)

    @app.exception_handler(psycopg.Error)
    async def unavailable(request, error):
        log.warning("db_error type=%s", type(error).__name__)
        return JSONResponse({"detail": "Ошибка базы данных. Проверьте подключение и логи."},
                            status_code=503)

    @app.get("/", include_in_schema=False)
    def home():
        return FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-store"})

    @app.get("/health")
    def health():
        return {"status": "ok", "version": VERSION}

    @app.get("/ready")
    def ready():
        with db.database() as conn:
            conn.execute("SELECT 1 FROM worker_status LIMIT 1")
        return {"status": "ready", "db": "ok", "version": VERSION}

    @app.get("/metrics", include_in_schema=False)
    def metrics():
        gauges = CollectorRegistry()
        try:
            with db.database() as conn:
                values = {"app_db_up": 1, "app_worker_age_seconds": db.age(conn)}
                values.update(business_gauges(conn))
        except psycopg.Error:
            values = {"app_db_up": 0}
        for name, value in values.items():
            Gauge(name, name, registry=gauges).set(value)
        return Response(generate_latest(registry) + generate_latest(gauges),
                        headers={"Content-Type": CONTENT_TYPE_LATEST})

    return app


def run_worker(tick):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    interval = int(os.getenv("POLL_SECONDS", "5"))
    if not 1 <= interval <= 300:
        raise SystemExit("POLL_SECONDS должен быть в диапазоне от 1 до 300")
    log.info("worker_started version=%s interval=%s", VERSION, interval)
    while True:
        try:
            tick()
            log.info("cycle_ok version=%s", VERSION)
        except psycopg.Error as error:
            log.warning("db_error type=%s retry_seconds=%s", type(error).__name__, interval)
        time.sleep(interval)
