import time
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
import os
from flask import Flask, g, Response, request
import redis

app = Flask(__name__)
r = redis.Redis(host=os.environ.get("REDIS_HOST", "redis"), port=6379)

REQUESTS = Counter("visit_counter_requests_total", "HTTP requests", ["path", "status"])
LATENCY  = Histogram("visit_counter_request_duration_seconds", "Request time", ["path"])

@app.before_request
def start_timer():
    g.start = time.perf_counter()                     # a clock that only goes forward

@app.after_request
def record(response):
    REQUESTS.labels(path=request.path, status=response.status_code).inc()
    LATENCY.labels(path=request.path).observe(time.perf_counter() - g.start)
    return response

@app.route("/")
def index():
    count = r.incr("visits")
    return f"Hello from Catto! This page has been visited {count} times.\n"

@app.route("/health")
def health():
    return ("Working fine", 200)

def sec():
    with open("/run/secrets/api_key") as secrets:
        key = secrets.read()
        key = key.strip()
        app.logger.warning("API key loaded (%d chars)", len(key))

@app.route("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)

if __name__ == "__main__":
    sec()
    app.run(host="0.0.0.0", port=8000)
