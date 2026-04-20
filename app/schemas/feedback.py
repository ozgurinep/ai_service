from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class CampaignOutcomeRequest(BaseModel):
    tenant_id: str
    cafe_id: str
    campaign_id: str
    campaign_type: str
    ai_model_version: str = "unknown"
    ai_score: float = Field(..., ge=0)
    ai_reason_codes: List[str] = Field(default_factory=list)
    target_segment: Optional[str] = None
    total_participants: int = Field(..., ge=0)
    active_participants: int = Field(..., ge=0)
    total_redemptions: int = Field(..., ge=0)
    conversion_rate: float = Field(..., ge=0)
    total_bonus_points_awarded: int = Field(..., ge=0)
    duration_days: int = Field(..., ge=1)
    status: str
    completed_at: str


class CampaignOutcomeResponse(BaseModel):
    status: str
    message: str
    feedback_id: str
