from __future__ import annotations

from datetime import datetime
from typing import List, Optional

import pandas as pd

from app.schemas.cafe_metrics import (
    CafeBenchmarkProfile,
    CafeMetricsResult,
    ProductSalesMetric,
)
from app.schemas.segmentation import TransactionRecord


BEVERAGE_KEYWORDS = {
    "latte",
    "espresso",
    "americano",
    "macchiato",
    "mocha",
    "cappuccino",
    "frappuccino",
    "cold brew",
    "brew",
    "coffee",
    "tea",
    "chai",
    "matcha",
    "shaken espresso",
    "refresher",
}


def infer_is_beverage(product_name: str) -> bool:
    normalized = product_name.strip().lower()
    return any(keyword in normalized for keyword in BEVERAGE_KEYWORDS)


def build_cafe_metrics(
    records: List[TransactionRecord],
    tenant_id: str,
    cafe_id: str,
    as_of_date: Optional[datetime] = None,
    top_n_products: int = 5,
) -> CafeMetricsResult:
    if not records:
        raise ValueError("Cannot build cafe metrics from empty transaction list.")

    filtered_records = [
        record
        for record in records
        if record.tenant_id == tenant_id and record.cafe_id == cafe_id
    ]

    if not filtered_records:
        raise ValueError("No matching transactions found for tenant_id and cafe_id.")

    tx_rows = []
    item_rows = []

    for record in filtered_records:
        tx_rows.append(
            {
                "transaction_id": record.transaction_id,
                "tenant_id": record.tenant_id,
                "cafe_id": record.cafe_id,
                "customer_id": record.customer_id,
                "amount_spent": float(record.amount_spent),
                "completed_at": pd.to_datetime(record.completed_at),
            }
        )

        for item in record.items:
            item_rows.append(
                {
                    "transaction_id": record.transaction_id,
                    "product_id": item.product_id,
                    "product_name": item.product_name,
                    "quantity": int(item.quantity),
                    "unit_price": float(item.unit_price),
                    "revenue": float(item.quantity) * float(item.unit_price),
                    "is_beverage": infer_is_beverage(item.product_name),
                }
            )

    tx_df = pd.DataFrame(tx_rows)
    tx_df["completed_at"] = pd.to_datetime(tx_df["completed_at"], utc=False)

    reference_date = pd.to_datetime(as_of_date) if as_of_date else tx_df["completed_at"].max()

    total_transactions = len(tx_df)
    active_customer_count = tx_df["customer_id"].nunique()

    total_revenue = float(tx_df["amount_spent"].sum())
    avg_order_value = float(tx_df["amount_spent"].mean()) if total_transactions > 0 else 0.0
    median_order_value = float(tx_df["amount_spent"].median()) if total_transactions > 0 else 0.0

    if item_rows:
        item_df = pd.DataFrame(item_rows)

        items_per_order = (
            item_df.groupby("transaction_id", as_index=False)["quantity"]
            .sum()["quantity"]
        )

        avg_items_per_order = float(items_per_order.mean()) if not items_per_order.empty else 0.0
        median_items_per_order = float(items_per_order.median()) if not items_per_order.empty else 0.0
        beverage_order_share = float(item_df["is_beverage"].mean()) if not item_df.empty else 0.0
    else:
        item_df = pd.DataFrame(
            columns=[
                "transaction_id",
                "product_id",
                "product_name",
                "quantity",
                "unit_price",
                "revenue",
                "is_beverage",
            ]
        )
        avg_items_per_order = 0.0
        median_items_per_order = 0.0
        beverage_order_share = 0.0

    min_date = tx_df["completed_at"].min()
    max_date = reference_date
    days_span = max((max_date - min_date).days, 1)
    months_span = max(days_span / 30.0, 1 / 30.0)

    customer_order_counts = (
        tx_df.groupby("customer_id", as_index=False)
        .agg(order_count=("transaction_id", "count"))
    )

    customer_order_counts["monthly_visits"] = customer_order_counts["order_count"] / months_span
    avg_monthly_visits_per_customer = float(customer_order_counts["monthly_visits"].mean())
    median_monthly_visits_per_customer = float(customer_order_counts["monthly_visits"].median())

    repeat_customers = (customer_order_counts["order_count"] > 1).sum()
    repeat_purchase_rate = (
        float(repeat_customers / active_customer_count)
        if active_customer_count > 0
        else 0.0
    )

    avg_days_between_orders, median_days_between_orders = _compute_order_gap_metrics(tx_df)

    avg_daily_transaction_volume = float(total_transactions / max(days_span, 1))

    benchmark_profile = _build_benchmark_profile(
        avg_monthly_visits_per_customer=avg_monthly_visits_per_customer,
        avg_daily_transaction_volume=avg_daily_transaction_volume,
        total_transactions=total_transactions,
        active_customer_count=active_customer_count,
    )

    top_products = _build_top_products(item_df, top_n=top_n_products)
    low_performing_products = _build_low_performing_products(item_df, top_n=top_n_products)

    return CafeMetricsResult(
        tenant_id=tenant_id,
        cafe_id=cafe_id,
        total_transactions=total_transactions,
        active_customer_count=active_customer_count,
        total_revenue=round(total_revenue, 2),
        avg_order_value=round(avg_order_value, 2),
        median_order_value=round(median_order_value, 2),
        avg_items_per_order=round(avg_items_per_order, 2),
        median_items_per_order=round(median_items_per_order, 2),
        avg_monthly_visits_per_customer=round(avg_monthly_visits_per_customer, 2),
        median_monthly_visits_per_customer=round(median_monthly_visits_per_customer, 2),
        repeat_purchase_rate=round(repeat_purchase_rate, 4),
        avg_days_between_orders=round(avg_days_between_orders, 2),
        median_days_between_orders=round(median_days_between_orders, 2),
        avg_daily_transaction_volume=round(avg_daily_transaction_volume, 2),
        beverage_order_share=round(beverage_order_share, 4),
        benchmark_profile=benchmark_profile,
        top_products=top_products,
        low_performing_products=low_performing_products,
    )


def _compute_order_gap_metrics(tx_df: pd.DataFrame) -> tuple[float, float]:
    customer_gap_means: List[float] = []

    for _, customer_df in tx_df.groupby("customer_id"):
        sorted_dates = customer_df["completed_at"].sort_values().tolist()

        if len(sorted_dates) < 2:
            continue

        gaps = []
        for i in range(1, len(sorted_dates)):
            gaps.append((sorted_dates[i] - sorted_dates[i - 1]).days)

        if gaps:
            customer_gap_means.append(sum(gaps) / len(gaps))

    if not customer_gap_means:
        return 0.0, 0.0

    gap_series = pd.Series(customer_gap_means, dtype=float)
    return float(gap_series.mean()), float(gap_series.median())


def _build_benchmark_profile(
    avg_monthly_visits_per_customer: float,
    avg_daily_transaction_volume: float,
    total_transactions: int,
    active_customer_count: int,
) -> CafeBenchmarkProfile:
    if avg_monthly_visits_per_customer < 2.5:
        frequency_band = "low_frequency_cafe"
    elif avg_monthly_visits_per_customer < 5.0:
        frequency_band = "mid_frequency_cafe"
    else:
        frequency_band = "high_frequency_cafe"

    if avg_daily_transaction_volume < 15:
        volume_band = "low_volume_cafe"
    elif avg_daily_transaction_volume < 50:
        volume_band = "mid_volume_cafe"
    else:
        volume_band = "high_volume_cafe"

    if total_transactions >= 200 and active_customer_count >= 50:
        benchmark_confidence = "high"
    elif total_transactions >= 100 and active_customer_count >= 25:
        benchmark_confidence = "medium"
    else:
        benchmark_confidence = "low"

    return CafeBenchmarkProfile(
        frequency_band=frequency_band,
        volume_band=volume_band,
        benchmark_confidence=benchmark_confidence,
    )


def _build_top_products(item_df: pd.DataFrame, top_n: int) -> List[ProductSalesMetric]:
    if item_df.empty:
        return []

    product_df = (
        item_df.groupby(["product_id", "product_name"], as_index=False)
        .agg(
            order_count=("transaction_id", "nunique"),
            quantity_sold=("quantity", "sum"),
            revenue=("revenue", "sum"),
        )
        .sort_values(by=["revenue", "order_count"], ascending=[False, False])
    )

    return [
        ProductSalesMetric(
            product_id=str(row["product_id"]),
            product_name=str(row["product_name"]),
            order_count=int(row["order_count"]),
            quantity_sold=int(row["quantity_sold"]),
            revenue=round(float(row["revenue"]), 2),
        )
        for _, row in product_df.head(top_n).iterrows()
    ]


def _build_low_performing_products(item_df: pd.DataFrame, top_n: int) -> List[ProductSalesMetric]:
    if item_df.empty:
        return []

    product_df = (
        item_df.groupby(["product_id", "product_name"], as_index=False)
        .agg(
            order_count=("transaction_id", "nunique"),
            quantity_sold=("quantity", "sum"),
            revenue=("revenue", "sum"),
        )
    )

    product_df = product_df[product_df["order_count"] > 0].sort_values(
        by=["revenue", "order_count"],
        ascending=[True, True],
    )

    return [
        ProductSalesMetric(
            product_id=str(row["product_id"]),
            product_name=str(row["product_name"]),
            order_count=int(row["order_count"]),
            quantity_sold=int(row["quantity_sold"]),
            revenue=round(float(row["revenue"]), 2),
        )
        for _, row in product_df.head(top_n).iterrows()
    ]