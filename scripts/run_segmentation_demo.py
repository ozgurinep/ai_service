from __future__ import annotations

from pathlib import Path

import pandas as pd

from app.pipelines.segmentation.service import SegmentationService
from app.schemas.segmentation import SegmentationRequest
from app.services.transaction_loader import TransactionCsvLoader


RAW_DIR = Path("data/raw")
LOYALTY_TRANSACTIONS_PATH = RAW_DIR / "loyalty_transactions.csv"


def main() -> None:
    if not LOYALTY_TRANSACTIONS_PATH.exists():
        raise FileNotFoundError(
            f"Could not find CSV file at: {LOYALTY_TRANSACTIONS_PATH}"
        )

    raw_df = pd.read_csv(LOYALTY_TRANSACTIONS_PATH)

    if raw_df.empty:
        raise ValueError("loyalty_transactions.csv is empty.")

    tenant_ids = sorted(raw_df["tenantId"].astype(str).unique().tolist())
    if not tenant_ids:
        raise ValueError("No tenantId values found in loyalty_transactions.csv.")

    tenant_id = tenant_ids[0]

    tenant_df = raw_df[raw_df["tenantId"].astype(str) == tenant_id]
    cafe_ids = sorted(tenant_df["cafeId"].astype(str).unique().tolist())

    if not cafe_ids:
        raise ValueError(f"No cafeId values found for tenant {tenant_id}.")

    target_cafe_id = cafe_ids[0]

    print("=" * 70)
    print("SEGMENTATION DEMO")
    print("=" * 70)
    print(f"CSV Path      : {LOYALTY_TRANSACTIONS_PATH}")
    print(f"Tenant ID     : {tenant_id}")
    print(f"Target Cafe ID: {target_cafe_id}")
    print(f"Tenant Cafes  : {len(cafe_ids)} -> {cafe_ids}")
    print("=" * 70)

    loader = TransactionCsvLoader()
    tenant_records = loader.load(
        csv_path=LOYALTY_TRANSACTIONS_PATH,
        tenant_id=tenant_id,
    )

    print(f"Loaded tenant-scoped transactions: {len(tenant_records)}")

    service = SegmentationService()
    request = SegmentationRequest(
        tenant_id=tenant_id,
        cafe_id=target_cafe_id,
        transactions=tenant_records,
    )

    response = service.run(request)

    print(f"Pipeline Status: {response.status}")
    print(f"Customer Count : {len(response.customer_segments)}")
    print("-" * 70)

    if response.status != "success":
        print("No segmentation result produced.")
        return

    print("SEGMENT SUMMARY")
    print("-" * 70)
    for item in response.segment_summary:
        print(
            f"{item.segment_name:<10} | "
            f"count={item.customer_count:<5} | "
            f"ratio={item.ratio:<8} | "
            f"avg_recency={item.avg_recency_days:<8} | "
            f"avg_orders={item.avg_total_orders:<8} | "
            f"avg_spent={item.avg_total_spent:<10}"
        )

    print("-" * 70)
    print("SAMPLE CUSTOMER SEGMENTS (first 10)")
    print("-" * 70)

    for customer in response.customer_segments[:10]:
        print(
            f"customer_id={customer.customer_id} | "
            f"segment={customer.segment_name:<8} | "
            f"recency={customer.recency_days:<4} | "
            f"orders={customer.total_orders:<4} | "
            f"spent={customer.total_spent:<8} | "
            f"freq_pct={customer.frequency_percentile:<6} | "
            f"mon_pct={customer.monetary_percentile:<6} | "
            f"rec_pct={customer.recency_percentile:<6}"
        )

    print("=" * 70)
    print("Demo completed successfully.")
    print("=" * 70)


if __name__ == "__main__":
    main()