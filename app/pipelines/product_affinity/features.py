from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from itertools import combinations
from typing import Dict, List, Set, Tuple

from app.schemas.product_affinity import BasketRecord


@dataclass
class ProductStat:
    product_id: str
    product_name: str
    basket_count: int


@dataclass
class ProductPairStat:
    primary_product_id: str
    primary_product_name: str
    secondary_product_id: str
    secondary_product_name: str
    pair_count: int


@dataclass
class AffinityFeatureSet:
    tenant_id: str
    cafe_id: str
    total_baskets: int
    product_stats: List[ProductStat]
    pair_stats: List[ProductPairStat]


def build_affinity_feature_set(
    baskets: List[BasketRecord],
) -> AffinityFeatureSet:
    """
    Builds product-level and pair-level basket statistics from basket records.

    Rules:
    - counts are basket-based, not quantity-based
    - a product counted once per basket even if quantity > 1
    - a pair counted once per basket even if repeated quantities exist
    """
    if not baskets:
        raise ValueError("Cannot build affinity features from empty basket list.")

    tenant_ids = {basket.tenant_id for basket in baskets}
    cafe_ids = {basket.cafe_id for basket in baskets}

    if len(tenant_ids) != 1:
        raise ValueError("All baskets must belong to the same tenant.")

    if len(cafe_ids) != 1:
        raise ValueError("All baskets must belong to the same cafe.")

    tenant_id = next(iter(tenant_ids))
    cafe_id = next(iter(cafe_ids))

    product_counter: Counter[str] = Counter()
    product_names: Dict[str, str] = {}

    pair_counter: Counter[Tuple[str, str]] = Counter()
    pair_names: Dict[Tuple[str, str], Tuple[str, str]] = {}

    total_baskets = 0

    for basket in baskets:
        unique_products = _extract_unique_products_from_basket(basket)

        # Skip empty or single-product baskets for pair generation.
        if not unique_products:
            continue

        total_baskets += 1

        product_ids_in_basket: Set[str] = set()

        for product_id, product_name in unique_products:
            product_counter[product_id] += 1
            product_names[product_id] = product_name
            product_ids_in_basket.add(product_id)

        # Pair generation uses sorted combinations to avoid duplicates like A-B / B-A
        sorted_products = sorted(unique_products, key=lambda x: x[0])

        for (pid1, pname1), (pid2, pname2) in combinations(sorted_products, 2):
            pair_key = (pid1, pid2)
            pair_counter[pair_key] += 1
            pair_names[pair_key] = (pname1, pname2)

    product_stats = [
        ProductStat(
            product_id=product_id,
            product_name=product_names[product_id],
            basket_count=count,
        )
        for product_id, count in product_counter.items()
    ]

    pair_stats = [
        ProductPairStat(
            primary_product_id=pair_key[0],
            primary_product_name=pair_names[pair_key][0],
            secondary_product_id=pair_key[1],
            secondary_product_name=pair_names[pair_key][1],
            pair_count=count,
        )
        for pair_key, count in pair_counter.items()
    ]

    product_stats.sort(key=lambda x: (-x.basket_count, x.product_name))
    pair_stats.sort(key=lambda x: (-x.pair_count, x.primary_product_name, x.secondary_product_name))

    return AffinityFeatureSet(
        tenant_id=tenant_id,
        cafe_id=cafe_id,
        total_baskets=total_baskets,
        product_stats=product_stats,
        pair_stats=pair_stats,
    )


def _extract_unique_products_from_basket(
    basket: BasketRecord,
) -> Set[Tuple[str, str]]:
    """
    Returns unique (product_id, product_name) pairs from a basket.
    A product appears at most once per basket even if quantity > 1.
    """
    unique_products: Set[Tuple[str, str]] = set()

    for item in basket.items:
        if not item.product_id or not item.product_name:
            continue

        unique_products.add((item.product_id, item.product_name))

    return unique_products