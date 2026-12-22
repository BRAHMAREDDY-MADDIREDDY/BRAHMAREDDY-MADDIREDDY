import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from reconcile import BASE, reconcile


class ReconcileTests(unittest.TestCase):
    def test_january_expected_findings(self):
        report = reconcile(BASE / "data", "2027-01")
        self.assertEqual(report["asset_rows"], 6)
        self.assertEqual(report["invoice_lines_in_month"], 7)
        self.assertEqual(report["anomaly_count"], 7)
        self.assertEqual(
            {(row["rule"], row["device_id"]) for row in report["anomalies"]},
            {("MISSING_INVOICE", "DEV-02"), ("SIM_CUSTOMER_MISMATCH", "DEV-03"),
             ("MISSING_SIM", "DEV-04"), ("BILLED_INACTIVE_SIM", "DEV-05"),
             ("MULTIPLE_BILLING_LINES", "DEV-06"), ("INVOICE_CUSTOMER_MISMATCH", "DEV-06"),
             ("ORPHAN_INVOICE", "DEV-99")},
        )

    def test_billing_month_filter(self):
        feb = reconcile(BASE / "data", "2027-02")
        self.assertEqual(feb["invoice_lines_in_month"], 1)
        self.assertNotIn("DEV-02", {r["device_id"] for r in feb["anomalies"]})
        self.assertIn("DEV-01", {r["device_id"] for r in feb["anomalies"]
                                 if r["rule"] == "MISSING_INVOICE"})

    def test_duplicate_source_key_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            for item in (BASE / "data").glob("*.csv"):
                shutil.copy(item, path / item.name)
            with (path / "assets.csv").open("a") as stream:
                stream.write("DEV-01,SIM-XX,CUSTOMER-A\n")
            with self.assertRaisesRegex(ValueError, "duplicate source identifier DEV-01"):
                reconcile(path, "2027-01")

    def test_additional_business_rules(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            for item in (BASE / "data").glob("*.csv"):
                shutil.copy(item, path / item.name)
            with (path / "assets.csv").open("a") as stream:
                stream.write("DEV-07,SIM-01,CUSTOMER-X\n")
            rows = reconcile(path, "2027-01")["anomalies"]
            self.assertIn({"rule": "UNKNOWN_ASSET_CUSTOMER", "device_id": "DEV-07",
                           "evidence": "CUSTOMER-X"}, rows)
            self.assertIn({"rule": "SHARED_SIM_ASSIGNMENT", "device_id": "DEV-01",
                           "evidence": "SIM-01"}, rows)

    def test_cli_and_invalid_month(self):
        cmd = [sys.executable, str(BASE / "reconcile.py")]
        run = subprocess.run(cmd, check=True, text=True, capture_output=True)
        self.assertEqual(json.loads(run.stdout)["anomaly_count"], 7)
        error = subprocess.run(cmd + ["--month", "2027-13"], text=True, capture_output=True)
        self.assertEqual(error.returncode, 2)
        self.assertIn("YYYY-MM", error.stderr)
