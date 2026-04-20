from __future__ import annotations

from app.pipelines.cafe_metrics.features import build_cafe_metrics
from app.schemas.cafe_metrics import CafeMetricsRequest, CafeMetricsResponse


class CafeMetricsService:
    """
    Public service entrypoint for the cafe metrics pipeline.
    """

    def run(self, request: CafeMetricsRequest) -> CafeMetricsResponse:
        filtered_transactions = [
            tx
            for tx in request.transactions
            if tx.tenant_id == request.tenant_id
            and tx.cafe_id == request.cafe_id
        ]

        if not filtered_transactions:
            return CafeMetricsResponse(
                tenant_id=request.tenant_id,
                cafe_id=request.cafe_id,
                status="no_data",
                metrics=None,
                model_version="v1-basic-cafe-metrics",
            )

        metrics = build_cafe_metrics(
            records=filtered_transactions,
            tenant_id=request.tenant_id,
            cafe_id=request.cafe_id,
            as_of_date=request.as_of_date,
        )

        return CafeMetricsResponse(
            tenant_id=request.tenant_id,
            cafe_id=request.cafe_id,
            status="success",
            metrics=metrics,
            model_version="v1-basic-cafe-metrics",
        )