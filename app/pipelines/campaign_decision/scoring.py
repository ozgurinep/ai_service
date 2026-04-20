from __future__ import annotations

from typing import Dict, List, Tuple

from app.schemas.campaign import CampaignScoringBreakdown, CampaignType
from app.schemas.cafe_metrics import CafeMetricsResult
from app.schemas.product_affinity import AffinityRuleResult
from app.schemas.segmentation import SegmentSummaryItem


def build_campaign_scores(
    segment_summary: List[SegmentSummaryItem],
    affinity_rules: List[AffinityRuleResult],
    cafe_metrics: CafeMetricsResult,
) -> List[CampaignScoringBreakdown]:
    segment_ratio_map = _build_segment_ratio_map(segment_summary)

    stamp_score, stamp_reasons = score_stamp_card(
        segment_ratio_map=segment_ratio_map,
        cafe_metrics=cafe_metrics,
    )

    combo_score, combo_reasons = score_combo_reward(
        affinity_rules=affinity_rules,
        cafe_metrics=cafe_metrics,
    )

    points_score, points_reasons = score_points_multiplier(
        segment_ratio_map=segment_ratio_map,
        cafe_metrics=cafe_metrics,
    )

    scores = [
        CampaignScoringBreakdown(
            campaign_type=CampaignType.STAMP_CARD,
            score=round(stamp_score, 2),
            reason_codes=stamp_reasons,
        ),
        CampaignScoringBreakdown(
            campaign_type=CampaignType.COMBO_REWARD,
            score=round(combo_score, 2),
            reason_codes=combo_reasons,
        ),
        CampaignScoringBreakdown(
            campaign_type=CampaignType.POINTS_MULTIPLIER,
            score=round(points_score, 2),
            reason_codes=points_reasons,
        ),
    ]

    scores.sort(key=lambda x: (-x.score, x.campaign_type))
    return scores


def score_stamp_card(
    segment_ratio_map: Dict[str, float],
    cafe_metrics: CafeMetricsResult,
) -> Tuple[float, List[str]]:
    score = 0.0
    reasons: List[str] = []

    frequency_band = cafe_metrics.benchmark_profile.frequency_band

    if cafe_metrics.beverage_order_share >= 0.75:
        score += 18
        reasons.append("beverage_led_business")
    elif cafe_metrics.beverage_order_share >= 0.60:
        score += 10
        reasons.append("beverage_share_supportive")

    if _is_good_visit_frequency(cafe_metrics):
        score += 15
        reasons.append("visit_frequency_fits_cafe_profile")

    if cafe_metrics.repeat_purchase_rate >= 0.80:
        score += 14
        reasons.append("strong_repeat_behavior")
    elif cafe_metrics.repeat_purchase_rate >= 0.60:
        score += 9
        reasons.append("repeat_behavior_present")

    if 0 < cafe_metrics.median_days_between_orders <= 5:
        score += 10
        reasons.append("short_revisit_cycle")
    elif 0 < cafe_metrics.median_days_between_orders <= 9:
        score += 6
        reasons.append("revisit_cycle_acceptable")

    regular_ratio = segment_ratio_map.get("Regular", 0.0)
    if regular_ratio >= 0.55:
        score += 10
        reasons.append("regular_segment_dominant")
    elif regular_ratio >= 0.40:
        score += 6
        reasons.append("regular_segment_meaningful")

    if _is_accessible_order_value(cafe_metrics):
        score += 5
        reasons.append("order_value_suitable_for_stamp_card")

    if frequency_band == "high_frequency_cafe":
        score += 4
        reasons.append("high_frequency_cafe_profile")

    return min(score, 100.0), reasons


def score_combo_reward(
    affinity_rules: List[AffinityRuleResult],
    cafe_metrics: CafeMetricsResult,
) -> Tuple[float, List[str]]:
    score = 0.0
    reasons: List[str] = []

    if affinity_rules:
        score += 20
        reasons.append("affinity_rules_available")

        top_rule = affinity_rules[0]

        if top_rule.lift >= 1.50:
            score += 15
            reasons.append("high_lift_cross_sell_signal")
        elif top_rule.lift >= 1.20:
            score += 10
            reasons.append("moderate_lift_cross_sell_signal")
        elif top_rule.lift >= 1.05:
            score += 6
            reasons.append("usable_lift_cross_sell_signal")

        if top_rule.confidence >= 0.04:
            score += 10
            reasons.append("high_confidence_pair")
        elif top_rule.confidence >= 0.025:
            score += 6
            reasons.append("usable_confidence_pair")

        if top_rule.pair_count >= 20:
            score += 8
            reasons.append("pair_volume_sufficient")
        elif top_rule.pair_count >= 15:
            score += 5
            reasons.append("pair_volume_acceptable")

    if cafe_metrics.avg_items_per_order >= 1.45:
        score += 10
        reasons.append("multi_item_orders_present")
    elif cafe_metrics.avg_items_per_order >= 1.25:
        score += 6
        reasons.append("some_multi_item_behavior_present")

    if cafe_metrics.beverage_order_share >= 0.70:
        score += 5
        reasons.append("cross_sell_friendly_menu_mix")

    if cafe_metrics.low_performing_products:
        score += 5
        reasons.append("low_performing_products_available")

    return min(score, 100.0), reasons


def score_points_multiplier(
    segment_ratio_map: Dict[str, float],
    cafe_metrics: CafeMetricsResult,
) -> Tuple[float, List[str]]:
    score = 0.0
    reasons: List[str] = []

    vip_ratio = segment_ratio_map.get("VIP", 0.0)
    at_risk_ratio = segment_ratio_map.get("At Risk", 0.0)
    new_ratio = segment_ratio_map.get("New", 0.0)

    if vip_ratio >= 0.12:
        score += 15
        reasons.append("meaningful_vip_segment")
    elif vip_ratio >= 0.08:
        score += 10
        reasons.append("vip_segment_present")

    if at_risk_ratio >= 0.10:
        score += 20
        reasons.append("reactivation_opportunity_present")
    elif at_risk_ratio >= 0.06:
        score += 12
        reasons.append("at_risk_segment_present")

    if new_ratio >= 0.10:
        score += 10
        reasons.append("new_customer_activation_opportunity")
    elif new_ratio >= 0.06:
        score += 6
        reasons.append("new_customer_segment_present")

    if cafe_metrics.repeat_purchase_rate >= 0.70:
        score += 8
        reasons.append("loyalty_incentive_can_compound")

    if _is_good_visit_frequency(cafe_metrics):
        score += 8
        reasons.append("visit_frequency_supports_points_incentive")

    if cafe_metrics.active_customer_count >= 250:
        score += 8
        reasons.append("audience_size_sufficient")
    elif cafe_metrics.active_customer_count >= 150:
        score += 5
        reasons.append("audience_size_acceptable")

    return min(score, 100.0), reasons


def _is_good_visit_frequency(cafe_metrics: CafeMetricsResult) -> bool:
    band = cafe_metrics.benchmark_profile.frequency_band
    visits = cafe_metrics.avg_monthly_visits_per_customer

    if band == "low_frequency_cafe":
        return visits >= 2.0
    if band == "mid_frequency_cafe":
        return visits >= 3.5
    return visits >= 5.0


def _is_accessible_order_value(cafe_metrics: CafeMetricsResult) -> bool:
    return cafe_metrics.avg_order_value <= (cafe_metrics.median_order_value * 1.15)


def _build_segment_ratio_map(
    segment_summary: List[SegmentSummaryItem],
) -> Dict[str, float]:
    return {
        item.segment_name: float(item.ratio)
        for item in segment_summary
    }