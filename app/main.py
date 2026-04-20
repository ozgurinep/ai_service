from fastapi import FastAPI

from app.api.routers import feedback, health, orchestrator
from app.middleware.api_key import ApiKeyMiddleware


app = FastAPI(
    title="AI Campaign Service",
    version="1.0.0",
    description="AI-powered campaign recommendation service for loyalty SaaS",
)

app.add_middleware(ApiKeyMiddleware)

app.include_router(health.router)
app.include_router(orchestrator.router)
app.include_router(feedback.router)


@app.get("/")
def root() -> dict:
    return {
        "message": "AI Campaign Service is running."
    }