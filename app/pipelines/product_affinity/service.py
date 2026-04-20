from __future__ import annotations

from app.pipelines.product_affinity.features import build_affinity_feature_set
from app.pipelines.product_affinity.inference import generate_affinity_rules
from app.schemas.product_affinity import (
    ProductAffinityRequest,
    ProductAffinityResponse,
)


class ProductAffinityService:
    def run(self, request: ProductAffinityRequest) -> ProductAffinityResponse:
        filtered_baskets = [
            basket
            for basket in request.baskets
            if basket.tenant_id == request.tenant_id
            and basket.cafe_id == request.cafe_id
        ]

        if not filtered_baskets:
            return ProductAffinityResponse(
                tenant_id=request.tenant_id,
                cafe_id=request.cafe_id,
                status="no_data",
                rules=[],
                model_version="v1-association-rule-based",
            )

        feature_set = build_affinity_feature_set(filtered_baskets)

        rules = generate_affinity_rules(
            feature_set=feature_set,
            min_support=0.0015,
            min_confidence=0.02,
            min_lift=0.9,
            max_rules=30,
            beverage_to_food_only=True,
        )

        return ProductAffinityResponse(
            tenant_id=request.tenant_id,
            cafe_id=request.cafe_id,
            status="success",
            rules=rules,
            model_version="v1-association-rule-based",
        )