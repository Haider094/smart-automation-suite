"""
src/rpa_library/OrderLibrary.py

Custom Robot Framework keyword library for order processing RPA workflows.
Robot Framework automatically maps method names to keywords:
  read_orders_from_csv  →  Read Orders From CSV
"""

import csv
import json
import os
from datetime import datetime
from typing import List, Dict, Any


class OrderLibrary:
    """
    Custom Robot Framework library providing keywords for order processing automation.
    Can be imported directly in .robot files:
        Library    path/to/OrderLibrary.py
    """

    ROBOT_LIBRARY_SCOPE = "GLOBAL"
    ANOMALY_THRESHOLD = 500.0

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------

    def create_sample_orders_csv(self, path: str) -> None:
        """
        Create a sample orders CSV file at the given path.
        Used to provide consistent test data for RPA workflow tests.
        """
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        rows = [
            {"order_id": "ORD-001", "product": "Laptop",   "qty": 2, "price": 999.99, "status": "pending"},
            {"order_id": "ORD-002", "product": "Mouse",    "qty": 5, "price":  25.00, "status": "pending"},
            {"order_id": "ORD-003", "product": "Monitor",  "qty": 1, "price": 399.00, "status": "shipped"},
            {"order_id": "ORD-004", "product": "Keyboard", "qty": 3, "price":  79.99, "status": "pending"},
            {"order_id": "ORD-005", "product": "Webcam",   "qty": 0, "price":  49.00, "status": "cancelled"},
        ]
        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

    def read_orders_from_csv(self, path: str) -> List[Dict[str, Any]]:
        """
        Read all orders from a CSV file.
        Returns a list of dicts, one per row.

        Example:
        | ${orders}= | Read Orders From CSV | ${INPUT_FILE} |
        """
        with open(path, newline="") as f:
            reader = csv.DictReader(f)
            return list(reader)

    # ------------------------------------------------------------------
    # Processing
    # ------------------------------------------------------------------

    def process_orders(self, orders: List[Dict]) -> List[Dict]:
        """
        Validate and enrich each order.
        Adds: total_value, is_anomaly, processed_at fields.
        Skips rows that fail validation.

        Example:
        | ${processed}= | Process Orders | ${orders} |
        """
        results = []
        for order in orders:
            if not self._is_valid(order):
                continue
            enriched = dict(order)
            try:
                qty = int(order.get("qty", 0))
                price = float(order.get("price", 0))
                total = round(qty * price, 2)
            except (ValueError, TypeError):
                total = 0.0
            enriched["total_value"] = total
            enriched["is_anomaly"] = total > self.ANOMALY_THRESHOLD
            enriched["processed_at"] = datetime.utcnow().isoformat()
            results.append(enriched)
        return results

    # ------------------------------------------------------------------
    # Filtering
    # ------------------------------------------------------------------

    def filter_by_status(self, orders: List[Dict], status: str) -> List[Dict]:
        """
        Return only orders matching the given status (case-insensitive).

        Example:
        | ${pending}= | Filter By Status | ${processed} | pending |
        """
        return [o for o in orders if o.get("status", "").lower() == status.lower()]

    def get_anomalies(self, orders: List[Dict]) -> List[Dict]:
        """
        Return orders flagged as anomalies (total_value > threshold).

        Example:
        | ${anomalies}= | Get Anomalies | ${processed} |
        """
        return [o for o in orders if o.get("is_anomaly") is True]

    # ------------------------------------------------------------------
    # Reporting
    # ------------------------------------------------------------------

    def build_summary(self, processed_orders: List[Dict]) -> Dict:
        """
        Build a summary dictionary from processed orders.

        Example:
        | ${summary}= | Build Summary | ${processed} |
        """
        pending = self.filter_by_status(processed_orders, "pending")
        anomalies = self.get_anomalies(processed_orders)
        return {
            "total_orders": len(processed_orders),
            "pending_count": len(pending),
            "pending_total_value": round(sum(float(o.get("total_value", 0)) for o in pending), 2),
            "anomaly_count": len(anomalies),
            "generated_at": datetime.utcnow().isoformat(),
        }

    def export_summary_to_json(self, summary: Dict, path: str) -> None:
        """
        Write the summary dict to a JSON file.

        Example:
        | Export Summary To JSON | ${summary} | ${OUTPUT_JSON} |
        """
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w") as f:
            json.dump(summary, f, indent=2)

    def export_to_csv(self, orders: List[Dict], path: str) -> None:
        """
        Write processed orders to a CSV file.

        Example:
        | Export To CSV | ${processed} | ${OUTPUT_CSV} |
        """
        if not orders:
            return
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=orders[0].keys())
            writer.writeheader()
            writer.writerows(orders)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _is_valid(self, order: Dict) -> bool:
        if not order.get("order_id"):
            return False
        valid_statuses = {"pending", "shipped", "cancelled"}
        if order.get("status", "").lower() not in valid_statuses:
            return False
        try:
            if int(order.get("qty", 0)) < 0:
                return False
            float(order.get("price", 0))
        except (ValueError, TypeError):
            return False
        return True
