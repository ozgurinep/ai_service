from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class TransactionItem(BaseModel):
    product_id: str
    category_id: Optional[str] = None
    product_name: str
    quantity: int = Field(..., ge=1)
    unit_price: float = Field(..., ge=0)


class TransactionRecord(BaseModel):
    transaction_id: str
    tenant_id: str
    cafe_id: str
    customer_id: str
    amount_spent: float = Field(..., ge=0)
    points_earned: int = Field(0, ge=0)
    completed_at: datetime
    items: List[TransactionItem] = Field(default_factory=list)


class SegmentationRequest(BaseModel):
    tenant_id: str
    cafe_id: str
    as_of_date: Optional[datetime] = None
    transactions: List[TransactionRecord]


class CustomerSegmentationFeature(BaseModel):
    tenant_id: str
    cafe_id: str
    customer_id: str

    total_orders: int
    total_spent: float
    avg_order_value: float

    first_purchase_at: datetime
    last_purchase_at: datetime

    recency_days: int
    customer_lifetime_days: int

    orders_last_30d: int
    spend_last_30d: float

    orders_last_90d: int
    spend_last_90d: float

    frequency_percentile: float
    monetary_percentile: float
    recency_percentile: float


class CustomerSegmentResult(BaseModel):
    tenant_id: str
    cafe_id: str
    customer_id: str

    segment_name: str

    total_orders: int
    total_spent: float
    avg_order_value: float

    recency_days: int
    customer_lifetime_days: int

    orders_last_30d: int
    spend_last_30d: float

    orders_last_90d: int
    spend_last_90d: float

    frequency_percentile: float
    monetary_percentile: float
    recency_percentile: float


class SegmentSummaryItem(BaseModel):
    segment_name: str
    customer_count: int
    ratio: float
    avg_recency_days: float
    avg_total_orders: float
    avg_total_spent: float


class SegmentationResponse(BaseModel):
    tenant_id: str
    cafe_id: str
    status: str
    customer_segments: List[CustomerSegmentResult]
    segment_summary: List[SegmentSummaryItem]
    model_version: str = "v1-percentile-rule-based"