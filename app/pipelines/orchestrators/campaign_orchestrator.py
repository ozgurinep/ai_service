from __future__ import annotations

from app.pipelines.cafe_metrics.service import CafeMetricsService
from app.pipelines.campaign_decision.service import CampaignDecisionService
from app.pipelines.product_affinity.service import ProductAffinityService
from app.pipelines.segmentation.service import SegmentationService
from app.schemas.cafe_metrics import CafeMetricsRequest
from app.schemas.campaign import CampaignDecisionRequest, CampaignDecisionResponse
from app.schemas.orchestrator import (
    CampaignOrchestratorRequest,
    CampaignOrchestratorResponse,
)
from app.schemas.product_affinity import ProductAffinityRequest
from app.schemas.segmentation import SegmentationRequest


class CampaignOrchestrator:
    """
    End-to-end orchestration flow:

    1. Segmentation
    2. Product Affinity
    3. Cafe Metrics
    4. Campaign Decision
    """

    def __init__(self) -> None:
        self.segmentation_service = SegmentationService()
        self.product_affinity_service = ProductAffinityService()
        self.cafe_metrics_service = CafeMetricsService()
        self.campaign_decision_service = CampaignDecisionService()

    def run(
        self,
        request: CampaignOrchestratorRequest,
    ) -> CampaignOrchestratorResponse:
        segmentation_response = self.segmentation_service.run(
            SegmentationRequest(
                tenant_id=request.tenant_id,
                cafe_id=request.cafe_id,
                transactions=request.transactions,
            )
        )

        affinity_response = self.product_affinity_service.run(
            ProductAffinityRequest(
                tenant_id=request.tenant_id,
                cafe_id=request.cafe_id,
                baskets=request.baskets,
            )
        )

        cafe_metrics_response = self.cafe_metrics_service.run(
            CafeMetricsRequest(
                tenant_id=request.tenant_id,
                cafe_id=request.cafe_id,
                transactions=request.transactions,
            )
        )

        if cafe_metrics_response.status != "success" or cafe_metrics_response.metrics is None:
            return CampaignOrchestratorResponse(
                tenant_id=request.tenant_id,
                cafe_id=request.cafe_id,
                status="failed",
                campaign_decision=CampaignDecisionResponse(
                    tenant_id=request.tenant_id,
                    cafe_id=request.cafe_id,
                    status="no_decision",
                    selected_campaign=None,
                    scoring_breakdown=[],
                    model_version="v1-rule-based-campaign-decision",
                ),
                model_version="v1-orchestrated-campaign-flow",
            )

        decision_response = self.campaign_decision_service.run(
            CampaignDecisionRequest(
                tenant_id=request.tenant_id,
                cafe_id=request.cafe_id,
                segment_summary=segmentation_response.segment_summary,
                affinity_rules=affinity_response.rules,
                cafe_metrics=cafe_metrics_response.metrics,
            )
        )

        return CampaignOrchestratorResponse(
            tenant_id=request.tenant_id,
            cafe_id=request.cafe_id,
            status="success",
            campaign_decision=decision_response,
            model_version="v1-orchestrated-campaign-flow",
        )