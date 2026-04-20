from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd

from app.schemas.segmentation import TransactionItem, TransactionRecord


class TransactionCsvLoader:
    """
    Loads loyalty transaction CSV files into canonical TransactionRecord models.
    Optionally enriches each transaction with item data from qrcodes.csv.
    """

    REQUIRED_TRANSACTION_COLUMNS = {
        "id",
        "tenantId",
        "endUserId",
        "cafeId",
        "points",
        "amountSpent",
        "completedAt",
    }

    REQUIRED_QR_COLUMNS = {
        "qr_code_id",
        "tenant_id",
        "cafe_id",
        "customer_id",
        "line_items_json",
    }

    def load(
        self,
        csv_path: str | Path,
        tenant_id: Optional[str] = None,
        cafe_id: Optional[str] = None,
        qr_csv_path: Optional[str | Path] = None,
    ) -> List[TransactionRecord]:
        path = Path(csv_path)

        if not path.exists():
            raise FileNotFoundError(f"Transaction CSV not found: {path}")

        df = pd.read_csv(path)
        self._validate_transaction_columns(df)

        if tenant_id is not None:
            df = df[df["tenantId"].astype(str) == str(tenant_id)]

        if cafe_id is not None:
            df = df[df["cafeId"].astype(str) == str(cafe_id)]

        if df.empty:
            return []

        qr_item_map: Dict[str, List[TransactionItem]] = {}
        if qr_csv_path is not None:
            qr_item_map = self._load_qr_items(qr_csv_path, tenant_id=tenant_id, cafe_id=cafe_id)

        df["completedAt"] = pd.to_datetime(df["completedAt"], utc=True, errors="coerce")
        df = df.dropna(
            subset=["completedAt", "id", "tenantId", "endUserId", "cafeId", "amountSpent"]
        )

        records: List[TransactionRecord] = []

        for _, row in df.iterrows():
            points_value = 0 if pd.isna(row["points"]) else int(row["points"])
            qr_code_id = str(row["qrCodeId"]) if "qrCodeId" in row and pd.notna(row["qrCodeId"]) else None
            items = qr_item_map.get(qr_code_id, []) if qr_code_id else []

            records.append(
                TransactionRecord(
                    transaction_id=str(row["id"]),
                    tenant_id=str(row["tenantId"]),
                    cafe_id=str(row["cafeId"]),
                    customer_id=str(row["endUserId"]),
                    amount_spent=float(row["amountSpent"]),
                    points_earned=points_value,
                    completed_at=row["completedAt"].to_pydatetime(),
                    items=items,
                )
            )

        return records

    def _load_qr_items(
        self,
        qr_csv_path: str | Path,
        tenant_id: Optional[str] = None,
        cafe_id: Optional[str] = None,
    ) -> Dict[str, List[TransactionItem]]:
        path = Path(qr_csv_path)

        if not path.exists():
            raise FileNotFoundError(f"QR CSV not found: {path}")

        df = pd.read_csv(path)
        self._validate_qr_columns(df)

        if tenant_id is not None:
            df = df[df["tenant_id"].astype(str) == str(tenant_id)]

        if cafe_id is not None:
            df = df[df["cafe_id"].astype(str) == str(cafe_id)]

        qr_item_map: Dict[str, List[TransactionItem]] = {}

        for _, row in df.iterrows():
            qr_code_id = str(row["qr_code_id"])
            raw_json = row["line_items_json"]

            try:
                parsed = json.loads(raw_json)
            except json.JSONDecodeError:
                parsed = []

            items: List[TransactionItem] = []
            if isinstance(parsed, list):
                for item in parsed:
                    if not isinstance(item, dict):
                        continue

                    product_id = str(item.get("productId", ""))
                    product_name = str(item.get("productName", ""))
                    category_id = item.get("categoryId")
                    quantity = int(item.get("quantity", 1))
                    unit_price = float(item.get("unitPrice", 0))

                    if not product_id or not product_name:
                        continue

                    items.append(
                        TransactionItem(
                            product_id=product_id,
                            category_id=str(category_id) if category_id is not None else None,
                            product_name=product_name,
                            quantity=quantity,
                            unit_price=unit_price,
                        )
                    )

            qr_item_map[qr_code_id] = items

        return qr_item_map

    def _validate_transaction_columns(self, df: pd.DataFrame) -> None:
        missing = self.REQUIRED_TRANSACTION_COLUMNS.difference(df.columns)
        if missing:
            raise ValueError(
                f"Transaction CSV missing required columns: {sorted(missing)}"
            )

    def _validate_qr_columns(self, df: pd.DataFrame) -> None:
        missing = self.REQUIRED_QR_COLUMNS.difference(df.columns)
        if missing:
            raise ValueError(
                f"QR CSV missing required columns: {sorted(missing)}"
            )