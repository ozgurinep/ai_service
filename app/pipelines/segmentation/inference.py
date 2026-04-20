from __future__ import annotations

from collections import defaultdict
from typing import List

from app.pipelines.segmentation.rules import assign_segment
from app.schemas.segmentation import (
    CustomerSegmentResult,
    CustomerSegmentationFeature,
    SegmentSummaryItem,
)


def run_segmentation_inference(
    features: List[CustomerSegmentationFeature],
) -> List[CustomerSegmentResult]:
    """
    Assigns a segment label to each customer feature row.
    """
    results: List[CustomerSegmentResult] = []

    for feature in features:
        segment_name = assign_segment(feature)

        results.append(
            CustomerSegmentResult(
                tenant_id=feature.tenant_id,
                cafe_id=feature.cafe_id,
                customer_id=feature.customer_id,
                segment_name=segment_name,
                total_orders=feature.total_orders,
                total_spent=feature.total_spent,
                avg_order_value=feature.avg_order_value,
                recency_days=feature.recency_days,
                customer_lifetime_days=feature.customer_lifetime_days,
                orders_last_30d=feature.orders_last_30d,
                spend_last_30d=feature.spend_last_30d,
                orders_last_90d=feature.orders_last_90d,
                spend_last_90d=feature.spend_last_90d,
                frequency_percentile=feature.frequency_percentile,
                monetary_percentile=feature.monetary_percentile,
                recency_percentile=feature.recency_percentile,
            )
        )

    return results


def build_segment_summary(
    customer_segments: List[CustomerSegmentResult],
) -> List[SegmentSummaryItem]:
    """
    Builds cafe-level summary grouped by segment_name.
    """
    if not customer_segments:
        return []

    total_customers = len(customer_segments)

    grouped = defaultdict(list)
    for customer in customer_segments:
        grouped[customer.segment_name].append(customer)

    summary: List[SegmentSummaryItem] = []

    for segment_name, customers in grouped.items():
        customer_count = len(customers)
        ratio = customer_count / total_customers if total_customers > 0 else 0.0

        avg_recency_days = sum(c.recency_days for c in customers) / customer_count
        avg_total_orders = sum(c.total_orders for c in customers) / customer_count
        avg_total_spent = sum(c.total_spent for c in customers) / customer_count

        summary.append(
            SegmentSummaryItem(
                segment_name=segment_name,
                customer_count=customer_count,
                ratio=round(ratio, 4),
                avg_recency_days=round(avg_recency_days, 2),
                avg_total_orders=round(avg_total_orders, 2),
                avg_total_spent=round(avg_total_spent, 2),
            )
        )

    # Optional: fixed order for readability
    preferred_order = {
        "VIP": 0,
        "Regular": 1,
        "At Risk": 2,
        "New": 3,
    }

    summary.sort(key=lambda x: preferred_order.get(x.segment_name, 999))
    return summary