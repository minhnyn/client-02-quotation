"""Independent automated product & regression test suite for HansePack Session 8 CR-02 (HP-V2, HP-AC01..HP-AC09, B1..B4).

Verifies:
1. Unchanged customer fixture provenance (SHA-256 of HansePack_Katalog.json and HansePack_Referenzfaelle.json)
   and zero Factory/LLM runtime dependencies (B4, HP-AC01, HP-AC09).
2. All 14 valid customer reference cases Q01-Q14 under HP-V2:
   - Line values, 0%/5%/10% discount tiers, and Decimal ROUND_HALF_UP rounding (Q04, Q13, Q14) preserved 100%
     identically to HP-V1 (B2, HP-AC08).
   - New HP-V2 shipping rule (1500 cents below 40000 cents goods net after discount, 0 cents from 40000 cents
     inclusive) verified across all Q01-Q14, with explicit checks on Q06, Q08, Q10, Q11, and Q12 (B1, HP-AC08).
3. All 10 invalid customer reference cases E01-E10 rejected in Python business logic without silent coercion
   or SKU aggregation (B2, HP-AC04, HP-AC08).
4. Web UI (GET /, POST /api/quotation) dynamically displays HP-V2, mandatory net course notice, stale-input
   invalidation, and forwards E01-E10 to Python backend validation (B3, HP-AC05, HP-AC08).
5. JSON export download (POST /api/quotation/export) matches display and calculation 100% with integer cents
   and rule_version="HP-V2", without R-02 experiment leakage (B3, B5, HP-AC06, HP-AC08).
"""

from __future__ import annotations

import ast
import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from fastapi.testclient import TestClient

import quotation.calculator as _calc_mod
from app import app, export_quotation_dict
from quotation.calculator import (
    COURSE_NOTICE,
    QuotationValidationError,
    build_quotation_export_payload,
    calculate_quotation,
    export_quotation_json,
)

DATA_DIR = REPO_ROOT / "data"
CATALOGUE_PATH = DATA_DIR / "HansePack_Katalog.json"
REFERENCE_PATH = DATA_DIR / "HansePack_Referenzfaelle.json"

EXPECTED_CATALOGUE_SHA256 = (
    "70f0e1a7389b136828a794c79df130762d7638d9f63b373a7fd43e16607f953a"
)
EXPECTED_REFERENCE_SHA256 = (
    "7deb994e5debd82019062574ecfb1e445c4bd474e98b33fb532668ae00dc839a"
)

FORBIDDEN_RUNTIME_IMPORTS = (
    "openai",
    "ollama",
    "langchain",
    "langgraph",
    "src.agents",
    "src.llm",
)


def _load_reference_data() -> dict:
    return json.loads(REFERENCE_PATH.read_text(encoding="utf-8"))


class TestHansePackSession08CR02Suite(unittest.TestCase):
    """Complete Session 8 CR-02 (HP-V2) business, regression, web UI, and JSON export tests."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.ref_data = _load_reference_data()
        cls.valid_cases = {c["id"]: c for c in cls.ref_data["valid_cases"]}
        cls.invalid_cases = {c["id"]: c for c in cls.ref_data["invalid_cases"]}
        cls.client = TestClient(app)

    def test_01_fixture_provenance_zero_factory_dependency_and_no_r02_leakage(self) -> None:
        """B4, B5, HP-AC01, HP-AC09: Fixtures unchanged, zero Factory/LLM imports, no R-02 experiment leakage."""
        self.assertTrue(CATALOGUE_PATH.is_file())
        self.assertTrue(REFERENCE_PATH.is_file())
        self.assertEqual(
            hashlib.sha256(CATALOGUE_PATH.read_bytes()).hexdigest(),
            EXPECTED_CATALOGUE_SHA256,
        )
        self.assertEqual(
            hashlib.sha256(REFERENCE_PATH.read_bytes()).hexdigest(),
            EXPECTED_REFERENCE_SHA256,
        )
        self.assertEqual(len(self.valid_cases), 14)
        self.assertEqual(len(self.invalid_cases), 10)

        # Customer release must NOT contain the isolated R-02 experiment field
        self.assertIsNone(getattr(_calc_mod, "CALCULATION_NOTE", None))

        for rel_py in ("quotation/calculator.py", "main.py", "app.py"):
            py_path = REPO_ROOT / rel_py
            self.assertTrue(py_path.is_file(), f"Missing product file: {rel_py}")
            source = py_path.read_text(encoding="utf-8")
            self.assertNotIn("TODO_FACTORY_GENERATION", source)
            tree = ast.parse(source)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        for bad in FORBIDDEN_RUNTIME_IMPORTS:
                            self.assertFalse(
                                alias.name == bad or alias.name.startswith(f"{bad}."),
                                f"Forbidden import {alias.name!r} in {rel_py}",
                            )
                elif isinstance(node, ast.ImportFrom) and node.module:
                    for bad in FORBIDDEN_RUNTIME_IMPORTS:
                        self.assertFalse(
                            node.module == bad or node.module.startswith(f"{bad}."),
                            f"Forbidden import from {node.module!r} in {rel_py}",
                        )

        req_text = (REPO_ROOT / "requirements.txt").read_text(encoding="utf-8").lower()
        self.assertIn("fastapi", req_text)
        self.assertIn("uvicorn", req_text)

    def test_02_all_valid_cases_q01_to_q14_discounts_and_rounding_preserved(self) -> None:
        """B2, HP-AC08: All Q01-Q14 line values, 0%/5%/10% tiers, and ROUND_HALF_UP stay identical to HP-V1."""
        for case_id in [f"Q{i:02d}" for i in range(1, 15)]:
            with self.subTest(case_id=case_id):
                case = self.valid_cases[case_id]
                result = calculate_quotation(case["input"]["items"])
                expected_lines = case["expected_lines"]

                self.assertEqual(len(result["lines"]), len(expected_lines))
                for actual_line, exp_line in zip(result["lines"], expected_lines):
                    for field in (
                        "sku",
                        "quantity",
                        "unit_price_cents",
                        "list_amount_cents",
                        "discount_percent",
                        "discount_cents",
                        "net_cents",
                    ):
                        self.assertIsInstance(
                            actual_line[field],
                            int if field != "sku" else str,
                            f"{case_id} field {field} must be integer cents/qty",
                        )
                        self.assertEqual(
                            actual_line[field],
                            exp_line[field],
                            f"Line regression in {case_id} for {field}: got {actual_line[field]}, expected {exp_line[field]}",
                        )

        # Explicit check on commercial half-cent ROUND_HALF_UP cases (Q04, Q13, Q14) and tier boundaries
        self.assertEqual(calculate_quotation(self.valid_cases["Q02"]["input"]["items"])["lines"][0]["discount_percent"], 0)
        self.assertEqual(calculate_quotation(self.valid_cases["Q03"]["input"]["items"])["lines"][0]["discount_cents"], 625)
        self.assertEqual(calculate_quotation(self.valid_cases["Q04"]["input"]["items"])["lines"][0]["discount_cents"], 1238)
        self.assertEqual(calculate_quotation(self.valid_cases["Q05"]["input"]["items"])["lines"][0]["discount_percent"], 10)
        self.assertEqual(calculate_quotation(self.valid_cases["Q13"]["input"]["items"])["lines"][0]["discount_cents"], 3188)
        self.assertEqual(calculate_quotation(self.valid_cases["Q14"]["input"]["items"])["lines"][0]["discount_cents"], 663)

    def test_03_all_valid_cases_q01_to_q14_shipping_and_totals_hp_v2(self) -> None:
        """B1, HP-AC08: All Q01-Q14 goods_net_cents, shipping_cents, and total_cents match HP-V2 (incl. Q06, Q08, Q10, Q11, Q12)."""
        for case_id in [f"Q{i:02d}" for i in range(1, 15)]:
            with self.subTest(case_id=case_id):
                case = self.valid_cases[case_id]
                result = calculate_quotation(case["input"]["items"])
                exp_v2 = case["expected"]["HP-V2"]

                self.assertEqual(result["currency"], "EUR")
                self.assertEqual(
                    result["rule_version"],
                    "HP-V2",
                    f"{case_id} rule_version mismatch: got {result['rule_version']!r}, expected 'HP-V2'",
                )
                self.assertEqual(result["course_notice"], COURSE_NOTICE)
                self.assertEqual(
                    result["goods_net_cents"],
                    exp_v2["goods_net_cents"],
                    f"{case_id} goods_net_cents mismatch",
                )
                self.assertEqual(
                    result["shipping_cents"],
                    exp_v2["shipping_cents"],
                    f"{case_id} HP-V2 shipping_cents mismatch: got {result['shipping_cents']}, expected {exp_v2['shipping_cents']}",
                )
                self.assertEqual(
                    result["total_cents"],
                    exp_v2["total_cents"],
                    f"{case_id} HP-V2 total_cents mismatch: got {result['total_cents']}, expected {exp_v2['total_cents']}",
                )

        # Q06 (HP-BOX x 200): list=50000, after 10% discount goods_net=45000 >= 40000 -> shipping=0, total=45000
        q06 = calculate_quotation(self.valid_cases["Q06"]["input"]["items"])
        self.assertEqual(q06["lines"][0]["list_amount_cents"], 50000)
        self.assertEqual(q06["goods_net_cents"], 45000)
        self.assertEqual(q06["shipping_cents"], 0)
        self.assertEqual(q06["total_cents"], 45000)

        # Q08 (HP-FILM x 39): goods_net=48750 >= 40000 -> shipping=0, total=48750
        q08 = calculate_quotation(self.valid_cases["Q08"]["input"]["items"])
        self.assertEqual(q08["goods_net_cents"], 48750)
        self.assertEqual(q08["shipping_cents"], 0)
        self.assertEqual(q08["total_cents"], 48750)

        # Q10 (HP-FILM x 32): exact inclusive threshold 40000 -> shipping=0, total=40000
        q10 = calculate_quotation(self.valid_cases["Q10"]["input"]["items"])
        self.assertEqual(q10["goods_net_cents"], 40000)
        self.assertEqual(q10["shipping_cents"], 0)
        self.assertEqual(q10["total_cents"], 40000)

        # Q11 (HP-FILM x 31): just below threshold 38750 < 40000 -> shipping=1500, total=40250
        q11 = calculate_quotation(self.valid_cases["Q11"]["input"]["items"])
        self.assertEqual(q11["goods_net_cents"], 38750)
        self.assertEqual(q11["shipping_cents"], 1500)
        self.assertEqual(q11["total_cents"], 40250)

        # Q12 (HP-BOX x 50 + HP-TAPE x 10): goods_net=15875 < 40000 -> shipping=1500, total=17375
        q12 = calculate_quotation(self.valid_cases["Q12"]["input"]["items"])
        self.assertEqual(q12["goods_net_cents"], 15875)
        self.assertEqual(q12["shipping_cents"], 1500)
        self.assertEqual(q12["total_cents"], 17375)

        # Additional post-discount threshold edge case: HP-BOX x 160 has list=40000 ct (400.00 EUR),
        # but after 10% discount goods_net=36000 ct (< 40000) -> HP-V2 shipping=1500, total=37500 ct.
        box_160 = calculate_quotation([{"sku": "HP-BOX", "quantity": 160}])
        self.assertEqual(box_160["lines"][0]["list_amount_cents"], 40000)
        self.assertEqual(box_160["lines"][0]["discount_percent"], 10)
        self.assertEqual(box_160["lines"][0]["discount_cents"], 4000)
        self.assertEqual(box_160["goods_net_cents"], 36000)
        self.assertEqual(box_160["shipping_cents"], 1500)
        self.assertEqual(box_160["total_cents"], 37500)

    def test_04_all_invalid_cases_e01_to_e10_rejected_in_python(self) -> None:
        """B2, HP-AC04, HP-AC08: All E01-E10 invalid cases raise QuotationValidationError without silent coercion."""
        for case_id in [f"E{i:02d}" for i in range(1, 11)]:
            with self.subTest(case_id=case_id):
                case = self.invalid_cases[case_id]
                with self.assertRaises(
                    QuotationValidationError,
                    msg=f"Invalid case {case_id} must raise QuotationValidationError",
                ) as ctx:
                    calculate_quotation(case["input"]["items"])
                self.assertEqual(ctx.exception.reason, case["expected_reason"])
                self.assertTrue(len(str(ctx.exception).strip()) >= 5)

        with self.assertRaises(QuotationValidationError) as ctx_bool:
            calculate_quotation([{"sku": "HP-BOX", "quantity": True}])
        self.assertEqual(ctx_bool.exception.reason, "quantity_wrong_type")

    def test_05_web_ui_displays_hp_v2_notice_and_validates_in_python_backend(self) -> None:
        """B3, HP-AC05, HP-AC08: Web UI displays HP-V2 & net notice, clears stale display on edit, validates E01-E10."""
        resp_html = self.client.get("/")
        self.assertEqual(resp_html.status_code, 200)
        html_text = resp_html.text
        self.assertIn(COURSE_NOTICE, html_text)
        self.assertIn("Rule Version: HP-V2", html_text)
        self.assertNotIn("Rule Version: HP-V1", html_text)
        self.assertNotIn('min="1"', html_text)
        self.assertIn("function markInputsModified()", html_text)
        self.assertIn('addEventListener("input", markInputsModified)', html_text)
        self.assertIn("renderQuotationResult(exportedData)", html_text)

        resp_cat = self.client.get("/api/catalogue")
        self.assertEqual(resp_cat.status_code, 200)
        cat_json = resp_cat.json()
        self.assertEqual(cat_json["rule_version"], "HP-V2")
        self.assertEqual(len(cat_json["products"]), 3)

        # Multi-line case Q12 via Web API under HP-V2
        resp_q12 = self.client.post("/api/quotation", json=self.valid_cases["Q12"]["input"])
        self.assertEqual(resp_q12.status_code, 200)
        q12_data = resp_q12.json()
        self.assertEqual(q12_data["rule_version"], "HP-V2")
        self.assertEqual(q12_data["goods_net_cents"], 15875)
        self.assertEqual(q12_data["shipping_cents"], 1500)
        self.assertEqual(q12_data["total_cents"], 17375)
        self.assertEqual(q12_data["course_notice"], COURSE_NOTICE)

        # All E01-E10 invalid inputs reach Python and return HTTP 400
        for case_id in [f"E{i:02d}" for i in range(1, 11)]:
            with self.subTest(web_invalid_case=case_id):
                case = self.invalid_cases[case_id]
                resp_err = self.client.post("/api/quotation", json=case["input"])
                self.assertEqual(resp_err.status_code, 400)
                err_body = resp_err.json()
                self.assertIs(err_body["valid"], False)
                self.assertEqual(err_body["reason"], case["expected_reason"])
                self.assertNotIn("total_cents", err_body)

    def test_06_json_export_and_cli_match_hp_v2_display_and_calculation(self) -> None:
        """B3, B4, HP-AC06, HP-AC08: JSON export & standalone CLI match HP-V2 calculation and display 100%."""
        for case_id in ("Q01", "Q03", "Q06", "Q08", "Q10", "Q11", "Q12", "Q14"):
            with self.subTest(export_case=case_id):
                items = self.valid_cases[case_id]["input"]["items"]
                calc_direct = calculate_quotation(items)
                export_dict = export_quotation_dict(items)
                export_payload = build_quotation_export_payload(calc_direct)
                exported_json_str = export_quotation_json(items)
                self.assertEqual(json.loads(exported_json_str), export_payload)

                resp_display = self.client.post("/api/quotation", json={"items": items})
                resp_export = self.client.post("/api/quotation/export", json={"items": items})
                self.assertEqual(resp_display.status_code, 200)
                self.assertEqual(resp_export.status_code, 200)
                self.assertIn(
                    "hansepack-quotation.json",
                    resp_export.headers.get("content-disposition", ""),
                )

                downloaded_json = json.loads(resp_export.content.decode("utf-8"))
                display_json = resp_display.json()
                self.assertEqual(downloaded_json, export_dict)
                self.assertEqual(display_json, calc_direct)
                self.assertEqual(downloaded_json["rule_version"], "HP-V2")
                self.assertNotIn("calculation_note", downloaded_json)
                for top_key in (
                    "currency",
                    "rule_version",
                    "course_notice",
                    "lines",
                    "goods_net_cents",
                    "shipping_cents",
                    "total_cents",
                ):
                    self.assertEqual(downloaded_json[top_key], display_json[top_key])
                self.assertIsInstance(downloaded_json["goods_net_cents"], int)
                self.assertIsInstance(downloaded_json["shipping_cents"], int)
                self.assertIsInstance(downloaded_json["total_cents"], int)

        # Standalone CLI check on Q10 (40000 -> free shipping under HP-V2) and Q11 (38750 -> 1500 shipping)
        proc_q10 = subprocess.run(
            [sys.executable, "main.py", "--sku", "HP-FILM", "--quantity", "32"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc_q10.returncode, 0, msg=proc_q10.stderr)
        cli_q10 = json.loads(proc_q10.stdout)
        self.assertEqual(cli_q10["rule_version"], "HP-V2")
        self.assertEqual(cli_q10["shipping_cents"], 0)
        self.assertEqual(cli_q10["total_cents"], 40000)

        proc_q11 = subprocess.run(
            [sys.executable, "main.py", "--sku", "HP-FILM", "--quantity", "31"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc_q11.returncode, 0, msg=proc_q11.stderr)
        cli_q11 = json.loads(proc_q11.stdout)
        self.assertEqual(cli_q11["rule_version"], "HP-V2")
        self.assertEqual(cli_q11["shipping_cents"], 1500)
        self.assertEqual(cli_q11["total_cents"], 40250)


if __name__ == "__main__":
    unittest.main()
