"""
tests/rpa/test_rpa_workflow.py

RPA-style workflow automation tests.
Simulates a realistic business process:
  1. Read orders from a CSV file
  2. Validate and enrich each order
  3. Filter actionable orders (pending only)
  4. Calculate totals and flag anomalies
  5. Generate a summary report (JSON + CSV output)

This demonstrates data processing automation — the kind of workflow
an RPA bot would handle in a real enterprise setting.
"""

import pytest
import csv
import json
import os
from pathlib import Path
from datetime import datetime, timezone


# ---------------------------------------------------------------------------
# RPA Workflow Processor (the "robot")
# ---------------------------------------------------------------------------

class OrderProcessor:
    """
    Simulates an RPA bot that processes a CSV of orders.
    In a real scenario this could read from an ERP, SAP, or web portal.
    """

    VALID_STATUSES = {"pending", "shipped", "cancelled"}
    ANOMALY_THRESHOLD = 500.0  # Flag orders above this total value

    def __init__(self, csv_path: str, output_dir: str = None):
        self.csv_path = csv_path
        self.output_dir = output_dir or str(Path(csv_path).parent)
        self.raw_orders = []
        self.processed_orders = []
        self.errors = []

    def read_orders(self):
        """Step 1: Read and parse the CSV input."""
        with open(self.csv_path, newline="") as f:
            reader = csv.DictReader(f)
            self.raw_orders = list(reader)
        return self.raw_orders

    def validate_order(self, order: dict) -> tuple[bool, str]:
        """Step 2: Validate a single order row."""
        if not order.get("order_id"):
            return False, "Missing order_id"
        if order.get("status", "").lower() not in self.VALID_STATUSES:
            return False, f"Invalid status: {order.get('status')}"
        try:
            qty = int(order.get("qty", 0))
            if qty < 0:
                return False, "Negative quantity"
        except (ValueError, TypeError):
            return False, "Non-integer quantity"
        try:
            float(order.get("price", 0))
        except (ValueError, TypeError):
            return False, "Non-numeric price"
        return True, "OK"

    def enrich_order(self, order: dict) -> dict:
        """Step 3: Add computed fields to each order."""
        enriched = dict(order)
        try:
            qty = int(order.get("qty", 0))
            price = float(order.get("price", 0))
            total = qty * price
            enriched["total_value"] = round(total, 2)
            enriched["is_anomaly"] = total > self.ANOMALY_THRESHOLD
            enriched["processed_at"] = datetime.now(timezone.utc).isoformat()
        except (ValueError, TypeError):
            enriched["total_value"] = 0.0
            enriched["is_anomaly"] = False
            enriched["processed_at"] = datetime.now(timezone.utc).isoformat()
        return enriched

    def process(self):
        """Run the full pipeline: read → validate → enrich."""
        self.read_orders()
        for order in self.raw_orders:
            valid, reason = self.validate_order(order)
            if valid:
                self.processed_orders.append(self.enrich_order(order))
            else:
                self.errors.append({"order": order, "reason": reason})
        return self.processed_orders

    def get_pending_orders(self):
        return [o for o in self.processed_orders if o.get("status", "").lower() == "pending"]

    def get_anomalies(self):
        return [o for o in self.processed_orders if o.get("is_anomaly")]

    def get_summary(self) -> dict:
        pending = self.get_pending_orders()
        return {
            "total_orders": len(self.raw_orders),
            "processed": len(self.processed_orders),
            "errors": len(self.errors),
            "pending_count": len(pending),
            "pending_total_value": round(sum(o["total_value"] for o in pending), 2),
            "anomaly_count": len(self.get_anomalies()),
        }

    def export_summary_json(self) -> str:
        path = os.path.join(self.output_dir, "order_summary.json")
        with open(path, "w") as f:
            json.dump(self.get_summary(), f, indent=2)
        return path

    def export_processed_csv(self) -> str:
        if not self.processed_orders:
            return ""
        path = os.path.join(self.output_dir, "processed_orders.csv")
        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=self.processed_orders[0].keys())
            writer.writeheader()
            writer.writerows(self.processed_orders)
        return path


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def processor(sample_csv_path, tmp_path):
    proc = OrderProcessor(csv_path=sample_csv_path, output_dir=str(tmp_path))
    proc.process()
    return proc


# ---------------------------------------------------------------------------
# Tests: Input reading
# ---------------------------------------------------------------------------

class TestOrderReading:

    def test_reads_all_rows(self, sample_csv_path):
        proc = OrderProcessor(sample_csv_path)
        orders = proc.read_orders()
        assert len(orders) == 5

    def test_order_has_required_fields(self, sample_csv_path):
        proc = OrderProcessor(sample_csv_path)
        orders = proc.read_orders()
        required = {"order_id", "product", "qty", "price", "status"}
        for order in orders:
            assert required.issubset(set(order.keys()))


# ---------------------------------------------------------------------------
# Tests: Validation
# ---------------------------------------------------------------------------

class TestOrderValidation:

    def test_valid_order_passes(self, sample_csv_path):
        proc = OrderProcessor(sample_csv_path)
        valid, reason = proc.validate_order({
            "order_id": "ORD-TEST", "product": "X",
            "qty": "2", "price": "10.00", "status": "pending"
        })
        assert valid is True
        assert reason == "OK"

    def test_missing_order_id_fails(self, sample_csv_path):
        proc = OrderProcessor(sample_csv_path)
        valid, reason = proc.validate_order({
            "order_id": "", "product": "X",
            "qty": "2", "price": "10.00", "status": "pending"
        })
        assert valid is False

    def test_invalid_status_fails(self, sample_csv_path):
        proc = OrderProcessor(sample_csv_path)
        valid, reason = proc.validate_order({
            "order_id": "ORD-999", "product": "X",
            "qty": "1", "price": "5.00", "status": "unknown"
        })
        assert valid is False
        assert "Invalid status" in reason

    def test_negative_qty_fails(self, sample_csv_path):
        proc = OrderProcessor(sample_csv_path)
        valid, reason = proc.validate_order({
            "order_id": "ORD-998", "product": "X",
            "qty": "-1", "price": "5.00", "status": "pending"
        })
        assert valid is False


# ---------------------------------------------------------------------------
# Tests: Enrichment
# ---------------------------------------------------------------------------

class TestOrderEnrichment:

    def test_total_value_is_calculated(self, processor):
        for order in processor.processed_orders:
            expected = round(int(order["qty"]) * float(order["price"]), 2)
            assert order["total_value"] == expected

    def test_processed_at_is_set(self, processor):
        for order in processor.processed_orders:
            assert "processed_at" in order
            assert order["processed_at"] != ""

    def test_anomaly_flag_set_correctly(self, processor):
        for order in processor.processed_orders:
            if order["total_value"] > OrderProcessor.ANOMALY_THRESHOLD:
                assert order["is_anomaly"] is True
            else:
                assert order["is_anomaly"] is False


# ---------------------------------------------------------------------------
# Tests: Filtering & business logic
# ---------------------------------------------------------------------------

class TestBusinessLogic:

    def test_pending_orders_only_pending(self, processor):
        pending = processor.get_pending_orders()
        assert all(o["status"] == "pending" for o in pending)

    def test_cancelled_order_excluded_from_pending(self, processor):
        pending_ids = [o["order_id"] for o in processor.get_pending_orders()]
        assert "ORD-005" not in pending_ids  # status: cancelled in fixture

    def test_shipped_order_excluded_from_pending(self, processor):
        pending_ids = [o["order_id"] for o in processor.get_pending_orders()]
        assert "ORD-003" not in pending_ids  # status: shipped in fixture

    def test_laptop_order_is_anomaly(self, processor):
        # ORD-001: Laptop, qty=2, price=999.99 → total=1999.98 > threshold
        anomaly_ids = [o["order_id"] for o in processor.get_anomalies()]
        assert "ORD-001" in anomaly_ids

    def test_mouse_order_is_not_anomaly(self, processor):
        # ORD-002: Mouse, qty=5, price=25.00 → total=125.00 < threshold
        anomaly_ids = [o["order_id"] for o in processor.get_anomalies()]
        assert "ORD-002" not in anomaly_ids


# ---------------------------------------------------------------------------
# Tests: Summary & export
# ---------------------------------------------------------------------------

class TestSummaryAndExport:

    def test_summary_total_matches_input(self, processor):
        summary = processor.get_summary()
        assert summary["total_orders"] == 5

    def test_summary_error_count_correct(self, processor):
        summary = processor.get_summary()
        # ORD-005 has qty=0 but is valid (zero is allowed); no errors expected
        assert summary["errors"] == 0

    def test_summary_pending_total_is_positive(self, processor):
        summary = processor.get_summary()
        assert summary["pending_total_value"] > 0

    def test_json_export_creates_file(self, processor):
        path = processor.export_summary_json()
        assert os.path.exists(path)

    def test_json_export_is_valid_json(self, processor):
        path = processor.export_summary_json()
        with open(path) as f:
            data = json.load(f)
        assert "total_orders" in data
        assert "pending_count" in data

    def test_csv_export_creates_file(self, processor):
        path = processor.export_processed_csv()
        assert os.path.exists(path)

    def test_csv_export_has_enriched_columns(self, processor):
        path = processor.export_processed_csv()
        with open(path) as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        assert "total_value" in rows[0]
        assert "is_anomaly" in rows[0]
        assert "processed_at" in rows[0]
