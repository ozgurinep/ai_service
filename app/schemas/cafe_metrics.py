from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.segmentation import TransactionRecord


class ProductSalesMetric(BaseModel):
    product_id: str
    product_name: str
    order_count: int = Field(..., ge=0)
    quantity_sold: int = Field(..., ge=0)
    revenue: float = Field(..., ge=0)


class CafeBenchmarkProfile(BaseModel):
    frequency_band: str
    volume_band: str
    benchmark_confidence: str


class CafeMetricsRequest(BaseModel):
    tenant_id: str
    cafe_id: str
    as_of_date: Optional[datetime] = None
    transactions: List[TransactionRecord]


class CafeMetricsResult(BaseModel):
    tenant_id: str
    cafe_id: str

    total_transactions: int
    active_customer_count: int

    total_revenue: float
    avg_order_value: float
    median_order_value: float

    avg_items_per_order: float
    median_items_per_order: float

    avg_monthly_visits_per_customer: float
    median_monthly_visits_per_customer: float

    repeat_purchase_rate: float

    avg_days_between_orders: float
    median_days_between_orders: float

    avg_daily_transaction_volume: float
    beverage_order_share: float

    benchmark_profile: CafeBenchmarkProfile

    top_products: List[ProductSalesMetric]
    low_performing_products: List[ProductSalesMetric]


class CafeMetricsResponse(BaseModel):
    tenant_id: str
    cafe_id: str
    status: str
    metrics: Optional[CafeMetricsResult] = None
    model_version: str = "v2-benchmark-aware-cafe-metrics"