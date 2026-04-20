from __future__ import annotations

import json
from pathlib import Path
from typing import List, Optional

import pandas as pd

from app.schemas.product_affinity import BasketItem, BasketRecord


class QrCsvLoader:
    """
    Loads qrcodes CSV files into canonical BasketRecord models.
    """

    REQUIRED_COLUMNS = {
        "qr_code_id",
        "tenant_id",
        "cafe_id",
        "customer_id",
        "created_at",
        "line_items_json",
    }

    def load(
        self,
        csv_path: str | Path,
        tenant_id: Optional[str] = None,
        cafe_id: Optional[str] = None,
    ) -> List[BasketRecord]:
        path = Path(csv_path)

        if not path.exists():
            raise FileNotFoundError(f"QR CSV not found: {path}")

        df = pd.read_csv(path)
        self._validate_columns(df)

        if tenant_id is not None:
            df = df[df["tenant_id"].astype(str) == str(tenant_id)]

        if cafe_id is not None:
            df = df[df["cafe_id"].astype(str) == str(cafe_id)]

        if df.empty:
            return []

        df["created_at"] = pd.to_datetime(df["created_at"], utc=True, errors="coerce")
        df = df.dropna(
            subset=[
                "qr_code_id",
                "tenant_id",
                "cafe_id",
                "customer_id",
                "created_at",
                "line_items_json",
            ]
        )

        records: List[BasketRecord] = []

        for _, row in df.iterrows():
            items = self._parse_items(row["line_items_json"])

            records.append(
                BasketRecord(
                    basket_id=str(row["qr_code_id"]),
                    tenant_id=str(row["tenant_id"]),
                    cafe_id=str(row["cafe_id"]),
                    customer_id=str(row["customer_id"]),
                    created_at=row["created_at"].to_pydatetime(),
                    items=items,
                )
            )

        return records

    def _parse_items(self, raw_json: str) -> List[BasketItem]:
        try:
            parsed = json.loads(raw_json)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid line_items_json value: {raw_json}") from exc

        if not isinstance(parsed, list):
            raise ValueError("line_items_json must be a JSON array")

        items: List[BasketItem] = []

        for item in parsed:
            if not isinstance(item, dict):
                continue

            product_id = str(item.get("productId", ""))
            product_name = str(item.get("productName", ""))
            category_id = item.get("categoryId")
            quantity = item.get("quantity", 1)
            unit_price = item.get("unitPrice", 0)

            if not product_id or not product_name:
                continue

            items.append(
                BasketItem(
                    product_id=product_id,
                    category_id=str(category_id) if category_id is not None else None,
                    product_name=product_name,
                    quantity=int(quantity),
                    unit_price=float(unit_price),
                )
            )

        return items

    def _validate_columns(self, df: pd.DataFrame) -> None:
        missing = self.REQUIRED_COLUMNS.difference(df.columns)
        if missing:
            raise ValueError(
                f"QR CSV missing required columns: {sorted(missing)}"
            )