from __future__ import annotations

from pathlib import Path

import pandas as pd

from app.pipelines.product_affinity.service import ProductAffinityService
from app.schemas.product_affinity import ProductAffinityRequest
from app.services.qr_loader import QrCsvLoader

from app.pipelines.product_affinity.features import build_affinity_feature_set

RAW_DIR = Path("data/raw")
QRCODES_PATH = RAW_DIR / "qrcodes.csv"


def main() -> None:
    if not QRCODES_PATH.exists():
        raise FileNotFoundError(f"Could not find CSV file at: {QRCODES_PATH}")

    raw_df = pd.read_csv(QRCODES_PATH)
    if raw_df.empty:
        raise ValueError("qrcodes.csv is empty.")

    tenant_ids = sorted(raw_df["tenant_id"].astype(str).unique().tolist())
    if not tenant_ids:
        raise ValueError("No tenant_id values found in qrcodes.csv.")

    tenant_id = tenant_ids[0]

    tenant_df = raw_df[raw_df["tenant_id"].astype(str) == tenant_id]
    cafe_ids = sorted(tenant_df["cafe_id"].astype(str).unique().tolist())

    if not cafe_ids:
        raise ValueError(f"No cafe_id values found for tenant {tenant_id}.")

    target_cafe_id = cafe_ids[0]

    print("=" * 80)
    print("PRODUCT AFFINITY DEMO")
    print("=" * 80)
    print(f"CSV Path      : {QRCODES_PATH}")
    print(f"Tenant ID     : {tenant_id}")
    print(f"Target Cafe ID: {target_cafe_id}")
    print(f"Tenant Cafes  : {len(cafe_ids)} -> {cafe_ids}")
    print("=" * 80)

    loader = QrCsvLoader()
    tenant_baskets = loader.load(
        csv_path=QRCODES_PATH,
        tenant_id=tenant_id,
    )

    print(f"Loaded tenant-scoped baskets: {len(tenant_baskets)}")

    service = ProductAffinityService()
    request = ProductAffinityRequest(
        tenant_id=tenant_id,
        cafe_id=target_cafe_id,
        baskets=tenant_baskets,
    )

    response = service.run(request)

    print(f"Pipeline Status: {response.status}")
    print(f"Rule Count      : {len(response.rules)}")
    print("-" * 80)

    if response.status != "success":
        print("No affinity result produced.")
        return

    print("TOP AFFINITY RULES")
    print("-" * 80)
    for rule in response.rules[:15]:
        print(
            f"{rule.primary_product_name:<35} -> {rule.secondary_product_name:<35} | "
            f"support={rule.support:<7} | "
            f"confidence={rule.confidence:<7} | "
            f"lift={rule.lift:<7} | "
            f"pair_count={rule.pair_count}"
        )

    print("=" * 80)
    print("Demo completed successfully.")
    print("=" * 80)


    filtered_baskets = [
        basket for basket in tenant_baskets
        if basket.tenant_id == tenant_id and basket.cafe_id == target_cafe_id
    ]

    feature_set = build_affinity_feature_set(filtered_baskets)

    print(f"Filtered cafe baskets : {len(filtered_baskets)}")
    print(f"Total baskets used    : {feature_set.total_baskets}")
    print(f"Unique products       : {len(feature_set.product_stats)}")
    print(f"Unique pairs          : {len(feature_set.pair_stats)}")

    print("-" * 80)
    print("TOP PRODUCTS")
    print("-" * 80)
    for product in feature_set.product_stats[:10]:
        print(
            f"{product.product_name:<40} | basket_count={product.basket_count}"
        )

    print("-" * 80)
    print("TOP PAIRS")
    print("-" * 80)
    for pair in feature_set.pair_stats[:10]:
        print(
            f"{pair.primary_product_name:<30} + {pair.secondary_product_name:<30} | "
            f"pair_count={pair.pair_count}"
        )
        
if __name__ == "__main__":
    main()