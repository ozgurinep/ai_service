from __future__ import annotations

from app.pipelines.segmentation.features import build_customer_features
from app.pipelines.segmentation.inference import (
    build_segment_summary,
    run_segmentation_inference,
)
from app.schemas.segmentation import SegmentationRequest, SegmentationResponse


class SegmentationService:
    """
    Public service entrypoint for the segmentation pipeline.
    """

    def run(self, request: SegmentationRequest) -> SegmentationResponse:
        filtered_transactions = [
            tx
            for tx in request.transactions
            if tx.tenant_id == request.tenant_id and tx.cafe_id == request.cafe_id
        ]

        if not filtered_transactions:
            return SegmentationResponse(
                tenant_id=request.tenant_id,
                cafe_id=request.cafe_id,
                status="no_data",
                customer_segments=[],
                segment_summary=[],
                model_version="v1-percentile-rule-based",
            )

        features = build_customer_features(
            records=filtered_transactions,
            as_of_date=request.as_of_date,
        )

        customer_segments = run_segmentation_inference(features)
        segment_summary = build_segment_summary(customer_segments)

        return SegmentationResponse(
            tenant_id=request.tenant_id,
            cafe_id=request.cafe_id,
            status="success",
            customer_segments=customer_segments,
            segment_summary=segment_summary,
            model_version="v1-percentile-rule-based",
        )