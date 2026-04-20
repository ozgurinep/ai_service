from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.cafe_metrics import CafeMetricsResult
from app.schemas.product_affinity import AffinityRuleResult
from app.schemas.segmentation import SegmentSummaryItem


class CampaignType:
    STAMP_CARD = "StampCard"
    COMBO_REWARD = "ComboReward"
    POINTS_MULTIPLIER = "PointsMultiplier"


class CampaignScoringBreakdown(BaseModel):
    campaign_type: str
    score: float = Field(..., ge=0, le=100)
    reason_codes: List[str] = Field(default_factory=list)


class CampaignDecisionRequest(BaseModel):
    tenant_id: str
    cafe_id: str
    segment_summary: List[SegmentSummaryItem]
    affinity_rules: List[AffinityRuleResult]
    cafe_metrics: CafeMetricsResult


class CampaignRecommendation(BaseModel):
    campaign_type: str
    target_segment: Optional[str] = None

    primary_product_id: Optional[str] = None
    primary_product_name: Optional[str] = None

    secondary_product_id: Optional[str] = None
    secondary_product_name: Optional[str] = None

    stamp_threshold: Optional[int] = None
    reward_product_type: Optional[str] = None

    multiplier_value: Optional[float] = None
    discount_percentage: Optional[float] = None

    score: float = Field(..., ge=0, le=100)
    reason_codes: List[str] = Field(default_factory=list)


class CampaignDecisionResponse(BaseModel):
    tenant_id: str
    cafe_id: str
    status: str
    selected_campaign: Optional[CampaignRecommendation] = None
    scoring_breakdown: List[CampaignScoringBreakdown] = Field(default_factory=list)
    model_version: str = "v1-rule-based-campaign-decision"