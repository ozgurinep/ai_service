from __future__ import annotations

from typing import Dict, List

from app.schemas.campaign import (
    CampaignRecommendation,
    CampaignScoringBreakdown,
    CampaignType,
)
from app.schemas.cafe_metrics import CafeMetricsResult
from app.schemas.product_affinity import AffinityRuleResult
from app.schemas.segmentation import SegmentSummaryItem


def generate_campaign_recommendation(
    tenant_id: str,
    cafe_id: str,
    selected_score: CampaignScoringBreakdown,
    segment_summary: List[SegmentSummaryItem],
    affinity_rules: List[AffinityRuleResult],
    cafe_metrics: CafeMetricsResult,
) -> CampaignRecommendation:
    if selected_score.campaign_type == CampaignType.STAMP_CARD:
        return _generate_stamp_card_recommendation(
            score_item=selected_score,
            segment_summary=segment_summary,
            cafe_metrics=cafe_metrics,
        )

    if selected_score.campaign_type == CampaignType.COMBO_REWARD:
        return _generate_combo_reward_recommendation(
            score_item=selected_score,
            affinity_rules=affinity_rules,
        )

    if selected_score.campaign_type == CampaignType.POINTS_MULTIPLIER:
        return _generate_points_multiplier_recommendation(
            score_item=selected_score,
            segment_summary=segment_summary,
        )

    raise ValueError(f"Unsupported campaign type: {selected_score.campaign_type}")


def _generate_stamp_card_recommendation(
    score_item: CampaignScoringBreakdown,
    segment_summary: List[SegmentSummaryItem],
    cafe_metrics: CafeMetricsResult,
) -> CampaignRecommendation:
    target_segment = _select_primary_stamp_segment(segment_summary)
    stamp_threshold = _determine_stamp_threshold(cafe_metrics)

    return CampaignRecommendation(
        campaign_type=CampaignType.STAMP_CARD,
        target_segment=target_segment,
        stamp_threshold=stamp_threshold,
        reward_product_type="FreeDrink",
        score=score_item.score,
        reason_codes=score_item.reason_codes,
    )


def _generate_combo_reward_recommendation(
    score_item: CampaignScoringBreakdown,
    affinity_rules: List[AffinityRuleResult],
) -> CampaignRecommendation:
    if not affinity_rules:
        return CampaignRecommendation(
            campaign_type=CampaignType.COMBO_REWARD,
            score=score_item.score,
            reason_codes=score_item.reason_codes + ["no_affinity_rule_available"],
        )

    best_rule = affinity_rules[0]
    discount_percentage = _determine_combo_discount(best_rule)

    return CampaignRecommendation(
        campaign_type=CampaignType.COMBO_REWARD,
        primary_product_id=best_rule.primary_product_id,
        primary_product_name=best_rule.primary_product_name,
        secondary_product_id=best_rule.secondary_product_id,
        secondary_product_name=best_rule.secondary_product_name,
        discount_percentage=discount_percentage,
        score=score_item.score,
        reason_codes=score_item.reason_codes,
    )


def _generate_points_multiplier_recommendation(
    score_item: CampaignScoringBreakdown,
    segment_summary: List[SegmentSummaryItem],
) -> CampaignRecommendation:
    target_segment = _select_points_multiplier_segment(segment_summary)
    multiplier_value = _determine_multiplier_value(target_segment)

    return CampaignRecommendation(
        campaign_type=CampaignType.POINTS_MULTIPLIER,
        target_segment=target_segment,
        multiplier_value=multiplier_value,
        score=score_item.score,
        reason_codes=score_item.reason_codes,
    )


def _determine_stamp_threshold(cafe_metrics: CafeMetricsResult) -> int:
    # Cold-start fallback
    if cafe_metrics.benchmark_profile.benchmark_confidence == "low":
        visits = cafe_metrics.avg_monthly_visits_per_customer
        if visits < 3.0:
            return 5
        if visits < 5.0:
            return 6
        if visits < 7.0:
            return 8
        if visits < 9.0:
            return 9
        return 10

    dynamic_threshold = round(cafe_metrics.median_monthly_visits_per_customer * 1.4)

    if cafe_metrics.benchmark_profile.frequency_band == "low_frequency_cafe":
        dynamic_threshold = max(dynamic_threshold - 1, 5)
    elif cafe_metrics.benchmark_profile.frequency_band == "high_frequency_cafe":
        dynamic_threshold = min(dynamic_threshold + 1, 10)

    return max(5, min(dynamic_threshold, 10))


def _determine_combo_discount(rule: AffinityRuleResult) -> float:
    if rule.lift >= 1.5:
        return 8.0
    if rule.lift >= 1.2:
        return 10.0
    return 12.0


def _select_primary_stamp_segment(
    segment_summary: List[SegmentSummaryItem],
) -> str:
    ratio_map = _build_segment_ratio_map(segment_summary)

    if ratio_map.get("Regular", 0.0) >= 0.30:
        return "Regular"

    if ratio_map.get("New", 0.0) >= 0.10:
        return "New"

    return "Regular"


def _select_points_multiplier_segment(
    segment_summary: List[SegmentSummaryItem],
) -> str:
    ratio_map = _build_segment_ratio_map(segment_summary)

    if ratio_map.get("At Risk", 0.0) >= 0.08:
        return "At Risk"

    if ratio_map.get("VIP", 0.0) >= 0.10:
        return "VIP"

    if ratio_map.get("New", 0.0) >= 0.08:
        return "New"

    return "Regular"


def _determine_multiplier_value(target_segment: str) -> float:
    if target_segment == "At Risk":
        return 2.0
    if target_segment == "VIP":
        return 1.5
    if target_segment == "New":
        return 2.0
    return 1.25


def _build_segment_ratio_map(
    segment_summary: List[SegmentSummaryItem],
) -> Dict[str, float]:
    return {
        item.segment_name: float(item.ratio)
        for item in segment_summary
    }