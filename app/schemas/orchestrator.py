from typing import List

from pydantic import BaseModel, Field

from app.schemas.campaign import CampaignDecisionResponse
from app.schemas.product_affinity import BasketRecord
from app.schemas.segmentation import TransactionRecord


class CampaignOrchestratorRequest(BaseModel):
    tenant_id: str
    cafe_id: str
    transactions: List[TransactionRecord] = Field(default_factory=list)
    baskets: List[BasketRecord] = Field(default_factory=list)


class CampaignOrchestratorResponse(BaseModel):
    tenant_id: str
    cafe_id: str
    status: str

    campaign_decision: CampaignDecisionResponse

    model_version: str = "v1-orchestrated-campaign-flow"