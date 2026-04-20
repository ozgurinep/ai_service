from fastapi import APIRouter

from app.schemas.feedback import CampaignOutcomeRequest, CampaignOutcomeResponse
from app.services.feedback_store import append_feedback

router = APIRouter(prefix="/ai/feedback", tags=["Feedback"])


@router.post("/campaign-outcome", response_model=CampaignOutcomeResponse)
async def submit_campaign_outcome(body: CampaignOutcomeRequest) -> CampaignOutcomeResponse:
    feedback_id = await append_feedback(body.model_dump(mode="json"))
    return CampaignOutcomeResponse(
        status="ok",
        message="Feedback stored",
        feedback_id=feedback_id,
    )
