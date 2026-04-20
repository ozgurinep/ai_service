from __future__ import annotations

from pathlib import Path

import pandas as pd

from app.pipelines.cafe_metrics.service import CafeMetricsService
from app.pipelines.campaign_decision.service import CampaignDecisionService
from app.pipelines.product_affinity.service import ProductAffinityService
from app.pipelines.segmentation.service import SegmentationService
from app.schemas.cafe_metrics import CafeMetricsRequest
from app.schemas.campaign import CampaignDecisionRequest
from app.schemas.product_affinity import ProductAffinityRequest
from app.schemas.segmentation import SegmentationRequest
from app.services.qr_loader import QrCsvLoader
from app.services.transaction_loader import TransactionCsvLoader


RAW_DIR = Path("data/raw")
LOYALTY_TRANSACTIONS_PATH = RAW_DIR / "loyalty_transactions.csv"
QRCODES_PATH = RAW_DIR / "qrcodes.csv"


def main() -> None:
    if not LOYALTY_TRANSACTIONS_PATH.exists():
        raise FileNotFoundError(
            f"Could not find transactions CSV file at: {LOYALTY_TRANSACTIONS_PATH}"
        )

    if not QRCODES_PATH.exists():
        raise FileNotFoundError(
            f"Could not find QR CSV file at: {QRCODES_PATH}"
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

    print("=" * 90)
    print("CAMPAIGN DECISION DEMO")
    print("=" * 90)
    print(f"Transactions CSV : {LOYALTY_TRANSACTIONS_PATH}")
    print(f"QR Codes CSV     : {QRCODES_PATH}")
    print(f"Tenant ID        : {tenant_id}")
    print(f"Target Cafe ID   : {target_cafe_id}")
    print(f"Tenant Cafes     : {len(cafe_ids)} -> {cafe_ids}")
    print("=" * 90)

    # Load canonical transaction records enriched with QR items
    tx_loader = TransactionCsvLoader()
    transactions = tx_loader.load(
        csv_path=LOYALTY_TRANSACTIONS_PATH,
        tenant_id=tenant_id,
        qr_csv_path=QRCODES_PATH,
    )

    # Load basket records for affinity pipeline
    qr_loader = QrCsvLoader()
    baskets = qr_loader.load(
        csv_path=QRCODES_PATH,
        tenant_id=tenant_id,
    )

    print(f"Loaded tenant-scoped transactions : {len(transactions)}")
    print(f"Loaded tenant-scoped baskets      : {len(baskets)}")
    print("-" * 90)

    # 1) Segmentation
    segmentation_service = SegmentationService()
    segmentation_response = segmentation_service.run(
        SegmentationRequest(
            tenant_id=tenant_id,
            cafe_id=target_cafe_id,
            transactions=transactions,
        )
    )

    print(f"Segmentation Status    : {segmentation_response.status}")
    print(f"Segmented Customers    : {len(segmentation_response.customer_segments)}")
    print(f"Segment Summary Count  : {len(segmentation_response.segment_summary)}")
    print("-" * 90)

    # 2) Product Affinity
    affinity_service = ProductAffinityService()
    affinity_response = affinity_service.run(
        ProductAffinityRequest(
            tenant_id=tenant_id,
            cafe_id=target_cafe_id,
            baskets=baskets,
        )
    )

    print(f"Product Affinity Status: {affinity_response.status}")
    print(f"Affinity Rule Count    : {len(affinity_response.rules)}")
    print("-" * 90)

    # 3) Cafe Metrics
    cafe_metrics_service = CafeMetricsService()
    cafe_metrics_response = cafe_metrics_service.run(
        CafeMetricsRequest(
            tenant_id=tenant_id,
            cafe_id=target_cafe_id,
            transactions=transactions,
        )
    )

    print(f"Cafe Metrics Status    : {cafe_metrics_response.status}")
    print("-" * 90)

    if cafe_metrics_response.status != "success" or cafe_metrics_response.metrics is None:
        print("Cafe metrics could not be generated. Aborting campaign decision.")
        return

    metrics = cafe_metrics_response.metrics

    print("CAFE METRICS SNAPSHOT")
    print("-" * 90)
    print(f"Total Transactions           : {metrics.total_transactions}")
    print(f"Active Customer Count        : {metrics.active_customer_count}")
    print(f"Total Revenue                : {metrics.total_revenue}")
    print(f"Average Order Value          : {metrics.avg_order_value}")
    print(f"Average Items Per Order      : {metrics.avg_items_per_order}")
    print(f"Avg Monthly Visits/Customer  : {metrics.avg_monthly_visits_per_customer}")
    print(f"Repeat Purchase Rate         : {metrics.repeat_purchase_rate}")
    print(f"Avg Days Between Orders      : {metrics.avg_days_between_orders}")
    print(f"Beverage Order Share         : {metrics.beverage_order_share}")
    print("-" * 90)

    # 4) Campaign Decision
    campaign_service = CampaignDecisionService()
    campaign_response = campaign_service.run(
        CampaignDecisionRequest(
            tenant_id=tenant_id,
            cafe_id=target_cafe_id,
            segment_summary=segmentation_response.segment_summary,
            affinity_rules=affinity_response.rules,
            cafe_metrics=metrics,
        )
    )

    print(f"Campaign Decision Status : {campaign_response.status}")
    print("=" * 90)

    if campaign_response.status != "success" or campaign_response.selected_campaign is None:
        print("No campaign recommendation produced.")
        print("=" * 90)
        return

    campaign = campaign_response.selected_campaign

    print("SELECTED CAMPAIGN")
    print("-" * 90)
    print(f"Campaign Type     : {campaign.campaign_type}")
    print(f"Target Segment    : {campaign.target_segment}")
    print(f"Score             : {campaign.score}")

    if campaign.stamp_threshold is not None:
        print(f"Stamp Threshold   : {campaign.stamp_threshold}")

    if campaign.reward_product_type is not None:
        print(f"Reward Type       : {campaign.reward_product_type}")

    if campaign.multiplier_value is not None:
        print(f"Multiplier Value  : {campaign.multiplier_value}")

    if campaign.discount_percentage is not None:
        print(f"Discount %        : {campaign.discount_percentage}")

    if campaign.primary_product_name is not None:
        print(f"Primary Product   : {campaign.primary_product_name}")

    if campaign.secondary_product_name is not None:
        print(f"Secondary Product : {campaign.secondary_product_name}")

    print("Reason Codes      :")
    for reason in campaign.reason_codes:
        print(f"  - {reason}")

    print("-" * 90)
    print("SCORING BREAKDOWN")
    print("-" * 90)
    for item in campaign_response.scoring_breakdown:
        print(
            f"{item.campaign_type:<18} | "
            f"score={item.score:<6} | "
            f"reasons={', '.join(item.reason_codes)}"
        )

    print("=" * 90)
    print("Demo completed successfully.")
    print("=" * 90)


if __name__ == "__main__":
    main()