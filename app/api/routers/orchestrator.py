from fastapi import APIRouter

from app.pipelines.orchestrators.campaign_orchestrator import CampaignOrchestrator
from app.schemas.orchestrator import (
    CampaignOrchestratorRequest,
    CampaignOrchestratorResponse,
)

router = APIRouter(prefix="/ai/orchestrator", tags=["Orchestrator"])


@router.post(
    "/campaign-recommendation",
    response_model=CampaignOrchestratorResponse,
)
def run_campaign_recommendation(
    request: CampaignOrchestratorRequest,
) -> CampaignOrchestratorResponse:
    orchestrator = CampaignOrchestrator()
    return orchestrator.run(request)