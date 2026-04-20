from __future__ import annotations

from typing import Dict, List

from app.pipelines.product_affinity.features import AffinityFeatureSet
from app.pipelines.product_affinity.rules import is_beverage_to_food_rule
from app.schemas.product_affinity import AffinityRuleResult


DEFAULT_MIN_SUPPORT = 0.0015
DEFAULT_MIN_CONFIDENCE = 0.02
DEFAULT_MIN_LIFT = 0.9
DEFAULT_MAX_RULES = 20


def generate_affinity_rules(
    feature_set: AffinityFeatureSet,
    min_support: float = DEFAULT_MIN_SUPPORT,
    min_confidence: float = DEFAULT_MIN_CONFIDENCE,
    min_lift: float = DEFAULT_MIN_LIFT,
    max_rules: int = DEFAULT_MAX_RULES,
    beverage_to_food_only: bool = True,
) -> List[AffinityRuleResult]:
    if feature_set.total_baskets <= 0:
        return []

    product_count_map: Dict[str, int] = {
        stat.product_id: stat.basket_count
        for stat in feature_set.product_stats
    }

    total_baskets = feature_set.total_baskets
    rules: List[AffinityRuleResult] = []

    for pair_stat in feature_set.pair_stats:
        pid_a = pair_stat.primary_product_id
        pname_a = pair_stat.primary_product_name

        pid_b = pair_stat.secondary_product_id
        pname_b = pair_stat.secondary_product_name

        pair_count = pair_stat.pair_count

        basket_count_a = product_count_map.get(pid_a, 0)
        basket_count_b = product_count_map.get(pid_b, 0)

        if basket_count_a <= 0 or basket_count_b <= 0:
            continue

        support_ab = pair_count / total_baskets
        support_a = basket_count_a / total_baskets
        support_b = basket_count_b / total_baskets

        # A -> B
        confidence_a_to_b = pair_count / basket_count_a
        lift_a_to_b = confidence_a_to_b / support_b if support_b > 0 else 0.0

        if (
            support_ab >= min_support
            and confidence_a_to_b >= min_confidence
            and lift_a_to_b >= min_lift
        ):
            if (not beverage_to_food_only) or is_beverage_to_food_rule(pname_a, pname_b):
                rules.append(
                    AffinityRuleResult(
                        tenant_id=feature_set.tenant_id,
                        cafe_id=feature_set.cafe_id,
                        primary_product_id=pid_a,
                        primary_product_name=pname_a,
                        secondary_product_id=pid_b,
                        secondary_product_name=pname_b,
                        support=round(support_ab, 4),
                        confidence=round(confidence_a_to_b, 4),
                        lift=round(lift_a_to_b, 4),
                        primary_product_count=basket_count_a,
                        secondary_product_count=basket_count_b,
                        pair_count=pair_count,
                    )
                )

        # B -> A
        confidence_b_to_a = pair_count / basket_count_b
        lift_b_to_a = confidence_b_to_a / support_a if support_a > 0 else 0.0

        if (
            support_ab >= min_support
            and confidence_b_to_a >= min_confidence
            and lift_b_to_a >= min_lift
        ):
            if (not beverage_to_food_only) or is_beverage_to_food_rule(pname_b, pname_a):
                rules.append(
                    AffinityRuleResult(
                        tenant_id=feature_set.tenant_id,
                        cafe_id=feature_set.cafe_id,
                        primary_product_id=pid_b,
                        primary_product_name=pname_b,
                        secondary_product_id=pid_a,
                        secondary_product_name=pname_a,
                        support=round(support_ab, 4),
                        confidence=round(confidence_b_to_a, 4),
                        lift=round(lift_b_to_a, 4),
                        primary_product_count=basket_count_b,
                        secondary_product_count=basket_count_a,
                        pair_count=pair_count,
                    )
                )

    rules.sort(
        key=lambda rule: (
            -rule.lift,
            -rule.confidence,
            -rule.support,
            rule.primary_product_name,
            rule.secondary_product_name,
        )
    )

    return rules[:max_rules] if max_rules > 0 else rules