from __future__ import annotations

from app.pipelines.campaign_decision.parameter_generator import (
    generate_campaign_recommendation,
)
from app.pipelines.campaign_decision.scoring import build_campaign_scores
from app.schemas.campaign import (
    CampaignDecisionRequest,
    CampaignDecisionResponse,
)


class CampaignDecisionService:
    """
    Public service entrypoint for campaign decision pipeline.
    """

    def run(self, request: CampaignDecisionRequest) -> CampaignDecisionResponse:
        if request.cafe_metrics.tenant_id != request.tenant_id:
            return CampaignDecisionResponse(
                tenant_id=request.tenant_id,
                cafe_id=request.cafe_id,
                status="invalid_input",
                selected_campaign=None,
                scoring_breakdown=[],
                model_version="v1-rule-based-campaign-decision",
            )

        if request.cafe_metrics.cafe_id != request.cafe_id:
            return CampaignDecisionResponse(
                tenant_id=request.tenant_id,
                cafe_id=request.cafe_id,
                status="invalid_input",
                selected_campaign=None,
                scoring_breakdown=[],
                model_version="v1-rule-based-campaign-decision",
            )

        scoring_breakdown = build_campaign_scores(
            segment_summary=request.segment_summary,
            affinity_rules=request.affinity_rules,
            cafe_metrics=request.cafe_metrics,
        )

        if not scoring_breakdown:
            return CampaignDecisionResponse(
                tenant_id=request.tenant_id,
                cafe_id=request.cafe_id,
                status="no_decision",
                selected_campaign=None,
                scoring_breakdown=[],
                model_version="v1-rule-based-campaign-decision",
            )

        selected_score = scoring_breakdown[0]

        recommendation = generate_campaign_recommendation(
            tenant_id=request.tenant_id,
            cafe_id=request.cafe_id,
            selected_score=selected_score,
            segment_summary=request.segment_summary,
            affinity_rules=request.affinity_rules,
            cafe_metrics=request.cafe_metrics,
        )

        return CampaignDecisionResponse(
            tenant_id=request.tenant_id,
            cafe_id=request.cafe_id,
            status="success",
            selected_campaign=recommendation,
            scoring_breakdown=scoring_breakdown,
            model_version="v1-rule-based-campaign-decision",
        )