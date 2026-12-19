import json
import logging
import time
import uuid

from fastapi import FastAPI, HTTPException, Request, Response
from prometheus_client import (CONTENT_TYPE_LATEST, Counter, Histogram,
                               generate_latest)
from pydantic import BaseModel


# --- Logs: one JSON object per line ---
class JsonFormatter(logging.Formatter):
    def format(self, record):
        data = {
            "time": self.formatTime(record),
            "level": record.levelname,
            "message": record.getMessage(),
        }
        data.update(getattr(record, "extra_data", {}))
        return json.dumps(data)


handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
logger = logging.getLogger("todo-api")
logger.addHandler(handler)
logger.setLevel(logging.INFO)

# --- Metrics ---
REQUESTS = Counter("http_requests_total", "Total HTTP requests",
                   ["method", "path", "status"])
LATENCY = Histogram("http_request_duration_seconds",
                    "Request duration in seconds", ["method", "path"])

app = FastAPI(title="Todo API")
todos: dict[int, dict] = {}
counter = {"next_id": 1}


@app.middleware("http")
async def observe(request: Request, call_next):
    # Tracing: a request ID on every request, response and log line
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    start = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        return response
    except Exception:
        logger.exception("unhandled error", extra={"extra_data": {
            "request_id": request_id, "path": request.url.path}})
        raise
    finally:
        duration = time.perf_counter() - start
        route = request.scope.get("route")
        path = route.path if route else request.url.path
        if path != "/metrics":
            REQUESTS.labels(request.method, path, status).inc()
            LATENCY.labels(request.method, path).observe(duration)
            logger.info("request", extra={"extra_data": {
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status": status,
                "duration_ms": round(duration * 1000, 2),
            }})


class TodoIn(BaseModel):
    title: str
    done: bool = False


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/todos")
def list_todos():
    return list(todos.values())


@app.post("/todos", status_code=201)
def create_todo(todo: TodoIn):
    item = {"id": counter["next_id"], **todo.model_dump()}
    todos[item["id"]] = item
    counter["next_id"] += 1
    return item


@app.get("/todos/{todo_id}")
def get_todo(todo_id: int):
    if todo_id not in todos:
        raise HTTPException(status_code=404, detail="Todo not found")
    return todos[todo_id]


@app.put("/todos/{todo_id}")
def update_todo(todo_id: int, todo: TodoIn):
    if todo_id not in todos:
        raise HTTPException(status_code=404, detail="Todo not found")
    todos[todo_id] = {"id": todo_id, **todo.model_dump()}
    return todos[todo_id]


@app.delete("/todos/{todo_id}", status_code=204)
def delete_todo(todo_id: int):
    if todo_id not in todos:
        raise HTTPException(status_code=404, detail="Todo not found")
    del todos[todo_id]