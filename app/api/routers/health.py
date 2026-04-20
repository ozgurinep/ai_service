from fastapi import APIRouter

router = APIRouter(tags=["Health"])


@router.get("/ai/health")
def health_check() -> dict:
    return {"status": "healthy", "service": "ai-campaign-service"}
