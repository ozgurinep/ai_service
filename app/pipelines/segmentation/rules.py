from app.schemas.segmentation import CustomerSegmentationFeature


SEGMENT_VIP = "VIP"
SEGMENT_REGULAR = "Regular"
SEGMENT_AT_RISK = "At Risk"
SEGMENT_NEW = "New"


def is_new_customer(feature: CustomerSegmentationFeature) -> bool:
    """
    New customer:
    - recently acquired
    - still low order count
    """
    return (
        feature.customer_lifetime_days <= 30
        and feature.total_orders <= 3
    )


def is_vip_customer(feature: CustomerSegmentationFeature) -> bool:
    """
    VIP customer:
    - high frequency
    - high spend
    - recently active
    """
    return (
        feature.frequency_percentile >= 80
        and feature.monetary_percentile >= 80
        and feature.recency_percentile >= 60
    )


def is_at_risk_customer(feature: CustomerSegmentationFeature) -> bool:
    """
    At Risk customer:
    - had some meaningful history
    - has not visited recently
    """
    return (
        feature.total_orders >= 3
        and feature.recency_days >= 30
        and feature.recency_percentile <= 25
    )


def assign_segment(feature: CustomerSegmentationFeature) -> str:
    """
    Segment assignment priority matters.

    Priority:
    1. New
    2. VIP
    3. At Risk
    4. Regular
    """
    if is_new_customer(feature):
        return SEGMENT_NEW

    if is_vip_customer(feature):
        return SEGMENT_VIP

    if is_at_risk_customer(feature):
        return SEGMENT_AT_RISK

    return SEGMENT_REGULAR