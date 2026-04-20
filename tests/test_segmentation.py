from pathlib import Path

import pandas as pd

from app.pipelines.segmentation.service import SegmentationService
from app.schemas.segmentation import SegmentationRequest
from app.services.transaction_loader import TransactionCsvLoader


RAW_DIR = Path("data/raw")
LOYALTY_TRANSACTIONS_PATH = RAW_DIR / "loyalty_transactions.csv"


def test_segmentation_with_real_synthetic_csv():
    assert LOYALTY_TRANSACTIONS_PATH.exists(), (
        f"CSV file not found: {LOYALTY_TRANSACTIONS_PATH}"
    )

    raw_df = pd.read_csv(LOYALTY_TRANSACTIONS_PATH)
    assert not raw_df.empty

    tenant_id = str(raw_df["tenantId"].iloc[0])

    tenant_df = raw_df[raw_df["tenantId"].astype(str) == tenant_id]
    assert not tenant_df.empty

    cafe_ids = sorted(tenant_df["cafeId"].astype(str).unique().tolist())
    assert len(cafe_ids) >= 1

    target_cafe_id = cafe_ids[0]

    loader = TransactionCsvLoader()
    records = loader.load(
        csv_path=LOYALTY_TRANSACTIONS_PATH,
        tenant_id=tenant_id,
    )

    assert len(records) > 0

    service = SegmentationService()

    request = SegmentationRequest(
        tenant_id=tenant_id,
        cafe_id=target_cafe_id,
        transactions=records,
    )

    response = service.run(request)

    assert response.status == "success"
    assert response.tenant_id == tenant_id
    assert response.cafe_id == target_cafe_id

    assert len(response.customer_segments) > 0
    assert len(response.segment_summary) > 0

    allowed_segments = {"VIP", "Regular", "At Risk", "New"}

    for customer in response.customer_segments:
        assert customer.tenant_id == tenant_id
        assert customer.cafe_id == target_cafe_id
        assert customer.segment_name in allowed_segments

    summary_total = sum(item.customer_count for item in response.segment_summary)
    assert summary_total == len(response.customer_segments)

    summary_segment_names = {item.segment_name for item in response.segment_summary}
    assert summary_segment_names.issubset(allowed_segments)