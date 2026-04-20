from __future__ import annotations

from pathlib import Path

import pandas as pd

from app.pipelines.cafe_metrics.service import CafeMetricsService
from app.schemas.cafe_metrics import CafeMetricsRequest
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

    print("=" * 80)
    print("CAFE METRICS DEMO")
    print("=" * 80)
    print(f"CSV Path      : {LOYALTY_TRANSACTIONS_PATH}")
    print(f"Tenant ID     : {tenant_id}")
    print(f"Target Cafe ID: {target_cafe_id}")
    print(f"Tenant Cafes  : {len(cafe_ids)} -> {cafe_ids}")
    print("=" * 80)

    loader = TransactionCsvLoader()
    tenant_records = loader.load(
        csv_path=LOYALTY_TRANSACTIONS_PATH,
        tenant_id=tenant_id,
        qr_csv_path=RAW_DIR / "qrcodes.csv",
    )


    print(f"Loaded tenant-scoped transactions: {len(tenant_records)}")

    service = CafeMetricsService()
    request = CafeMetricsRequest(
        tenant_id=tenant_id,
        cafe_id=target_cafe_id,
        transactions=tenant_records,
    )

    response = service.run(request)

    print(f"Pipeline Status: {response.status}")
    print("-" * 80)

    if response.status != "success" or response.metrics is None:
        print("No cafe metrics result produced.")
        return

    metrics = response.metrics

    print("CAFE METRICS")
    print("-" * 80)
    print(f"Total Transactions             : {metrics.total_transactions}")
    print(f"Active Customer Count         : {metrics.active_customer_count}")
    print(f"Total Revenue                 : {metrics.total_revenue}")
    print(f"Average Order Value           : {metrics.avg_order_value}")
    print(f"Average Items Per Order       : {metrics.avg_items_per_order}")
    print(f"Avg Monthly Visits/Customer   : {metrics.avg_monthly_visits_per_customer}")
    print(f"Repeat Purchase Rate          : {metrics.repeat_purchase_rate}")
    print(f"Avg Days Between Orders       : {metrics.avg_days_between_orders}")
    print(f"Beverage Order Share          : {metrics.beverage_order_share}")
    
    print("-" * 80)
    print("TOP PRODUCTS")
    print("-" * 80)
    for product in metrics.top_products:
        print(
            f"{product.product_name:<40} | "
            f"orders={product.order_count:<5} | "
            f"qty={product.quantity_sold:<5} | "
            f"revenue={product.revenue}"
        )

    print("-" * 80)
    print("LOW PERFORMING PRODUCTS")
    print("-" * 80)
    for product in metrics.low_performing_products:
        print(
            f"{product.product_name:<40} | "
            f"orders={product.order_count:<5} | "
            f"qty={product.quantity_sold:<5} | "
            f"revenue={product.revenue}"
        )

    print("=" * 80)
    print("Demo completed successfully.")
    print("=" * 80)

    print(f"Median Order Value            : {metrics.median_order_value}")
    print(f"Median Items Per Order        : {metrics.median_items_per_order}")
    print(f"Median Monthly Visits/Customer: {metrics.median_monthly_visits_per_customer}")
    print(f"Median Days Between Orders    : {metrics.median_days_between_orders}")
    print(f"Avg Daily Transaction Volume  : {metrics.avg_daily_transaction_volume}")
    print(f"Frequency Band                : {metrics.benchmark_profile.frequency_band}")
    print(f"Volume Band                   : {metrics.benchmark_profile.volume_band}")
    print(f"Benchmark Confidence          : {metrics.benchmark_profile.benchmark_confidence}")

if __name__ == "__main__":
    main()