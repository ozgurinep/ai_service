from __future__ import annotations

from datetime import datetime
from typing import Iterable, List, Optional

import pandas as pd

from app.schemas.segmentation import (
    CustomerSegmentationFeature,
    TransactionRecord,
)


def _safe_percentile_rank(series: pd.Series, ascending: bool = True) -> pd.Series:
    """
    Returns percentile ranks in [0, 100].
    ascending=True  -> larger values get higher percentile
    ascending=False -> smaller values get higher percentile
    """
    if series.empty:
        return pd.Series(dtype=float)

    ranked = series.rank(method="average", pct=True, ascending=ascending)
    return (ranked * 100).round(2)


def _records_to_dataframe(records: Iterable[TransactionRecord]) -> pd.DataFrame:
    rows = []
    for record in records:
        rows.append(
            {
                "transaction_id": record.transaction_id,
                "tenant_id": record.tenant_id,
                "cafe_id": record.cafe_id,
                "customer_id": record.customer_id,
                "amount_spent": float(record.amount_spent),
                "points_earned": int(record.points_earned),
                "completed_at": pd.to_datetime(record.completed_at),
            }
        )

    if not rows:
        return pd.DataFrame(
            columns=[
                "transaction_id",
                "tenant_id",
                "cafe_id",
                "customer_id",
                "amount_spent",
                "points_earned",
                "completed_at",
            ]
        )

    df = pd.DataFrame(rows)
    df["completed_at"] = pd.to_datetime(df["completed_at"], utc=False)
    return df


def build_customer_features(
    records: List[TransactionRecord],
    as_of_date: Optional[datetime] = None,
) -> List[CustomerSegmentationFeature]:
    """
    Aggregates transaction records into customer-level segmentation features.
    """
    df = _records_to_dataframe(records)

    if df.empty:
        return []

    reference_date = pd.to_datetime(as_of_date) if as_of_date else df["completed_at"].max()

    grouped = (
        df.groupby(["tenant_id", "cafe_id", "customer_id"], as_index=False)
        .agg(
            total_orders=("transaction_id", "count"),
            total_spent=("amount_spent", "sum"),
            avg_order_value=("amount_spent", "mean"),
            first_purchase_at=("completed_at", "min"),
            last_purchase_at=("completed_at", "max"),
        )
    )

    grouped["recency_days"] = (
        reference_date.normalize() - grouped["last_purchase_at"].dt.normalize()
    ).dt.days

    grouped["customer_lifetime_days"] = (
        reference_date.normalize() - grouped["first_purchase_at"].dt.normalize()
    ).dt.days

    last_30d_cutoff = reference_date - pd.Timedelta(days=30)
    last_90d_cutoff = reference_date - pd.Timedelta(days=90)

    orders_30d = (
        df[df["completed_at"] >= last_30d_cutoff]
        .groupby(["tenant_id", "cafe_id", "customer_id"], as_index=False)
        .agg(
            orders_last_30d=("transaction_id", "count"),
            spend_last_30d=("amount_spent", "sum"),
        )
    )

    orders_90d = (
        df[df["completed_at"] >= last_90d_cutoff]
        .groupby(["tenant_id", "cafe_id", "customer_id"], as_index=False)
        .agg(
            orders_last_90d=("transaction_id", "count"),
            spend_last_90d=("amount_spent", "sum"),
        )
    )

    grouped = grouped.merge(
        orders_30d,
        on=["tenant_id", "cafe_id", "customer_id"],
        how="left",
    )
    grouped = grouped.merge(
        orders_90d,
        on=["tenant_id", "cafe_id", "customer_id"],
        how="left",
    )

    grouped["orders_last_30d"] = grouped["orders_last_30d"].fillna(0).astype(int)
    grouped["spend_last_30d"] = grouped["spend_last_30d"].fillna(0.0).astype(float)
    grouped["orders_last_90d"] = grouped["orders_last_90d"].fillna(0).astype(int)
    grouped["spend_last_90d"] = grouped["spend_last_90d"].fillna(0.0).astype(float)

    # Percentiles are calculated per cafe, not globally.
    grouped["frequency_percentile"] = (
        grouped.groupby("cafe_id")["total_orders"]
        .transform(lambda s: _safe_percentile_rank(s, ascending=True))
        .astype(float)
    )

    grouped["monetary_percentile"] = (
        grouped.groupby("cafe_id")["total_spent"]
        .transform(lambda s: _safe_percentile_rank(s, ascending=True))
        .astype(float)
    )

    # For recency: smaller is better, so smaller values should get higher percentile.
    grouped["recency_percentile"] = (
        grouped.groupby("cafe_id")["recency_days"]
        .transform(lambda s: _safe_percentile_rank(s, ascending=False))
        .astype(float)
    )

    grouped["avg_order_value"] = grouped["avg_order_value"].round(2)
    grouped["total_spent"] = grouped["total_spent"].round(2)
    grouped["spend_last_30d"] = grouped["spend_last_30d"].round(2)
    grouped["spend_last_90d"] = grouped["spend_last_90d"].round(2)

    feature_models: List[CustomerSegmentationFeature] = []

    for row in grouped.to_dict(orient="records"):
        feature_models.append(
            CustomerSegmentationFeature(
                tenant_id=row["tenant_id"],
                cafe_id=row["cafe_id"],
                customer_id=row["customer_id"],
                total_orders=int(row["total_orders"]),
                total_spent=float(row["total_spent"]),
                avg_order_value=float(row["avg_order_value"]),
                first_purchase_at=row["first_purchase_at"].to_pydatetime(),
                last_purchase_at=row["last_purchase_at"].to_pydatetime(),
                recency_days=int(row["recency_days"]),
                customer_lifetime_days=int(row["customer_lifetime_days"]),
                orders_last_30d=int(row["orders_last_30d"]),
                spend_last_30d=float(row["spend_last_30d"]),
                orders_last_90d=int(row["orders_last_90d"]),
                spend_last_90d=float(row["spend_last_90d"]),
                frequency_percentile=float(row["frequency_percentile"]),
                monetary_percentile=float(row["monetary_percentile"]),
                recency_percentile=float(row["recency_percentile"]),
            )
        )

    return feature_models