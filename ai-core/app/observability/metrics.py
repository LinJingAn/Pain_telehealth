from prometheus_client import Counter, Histogram

REQUESTS = Counter("http_requests_total", "Total HTTP requests", ["method", "endpoint", "status"])
LATENCY = Histogram("http_request_duration_seconds", "Request latency", ["endpoint"])

def instrument_app(app):
    @app.middleware("http")
    async def metrics_middleware(request, call_next):
        endpoint = request.url.path
        with LATENCY.labels(endpoint=endpoint).time():
            response = await call_next(request)
        REQUESTS.labels(method=request.method, endpoint=endpoint, status=str(response.status_code)).inc()
        return response