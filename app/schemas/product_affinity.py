from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class BasketItem(BaseModel):
    product_id: str
    category_id: Optional[str] = None
    product_name: str
    quantity: int = Field(..., ge=1)
    unit_price: float = Field(..., ge=0)


class BasketRecord(BaseModel):
    basket_id: str
    tenant_id: str
    cafe_id: str
    customer_id: str
    created_at: datetime
    items: List[BasketItem] = Field(default_factory=list)


class ProductAffinityRequest(BaseModel):
    tenant_id: str
    cafe_id: str
    as_of_date: Optional[datetime] = None
    baskets: List[BasketRecord]
    min_support: float = 0.0015
    min_confidence: float = 0.02
    min_lift: float = 0.9
    max_rules: int = 30

class AffinityRuleResult(BaseModel):
    tenant_id: str
    cafe_id: str
    primary_product_id: str
    primary_product_name: str
    secondary_product_id: str
    secondary_product_name: str

    support: float
    confidence: float
    lift: float

    primary_product_count: int
    secondary_product_count: int
    pair_count: int


class ProductAffinityResponse(BaseModel):
    tenant_id: str
    cafe_id: str
    status: str
    rules: List[AffinityRuleResult]
    model_version: str = "v1-association-rule-based"