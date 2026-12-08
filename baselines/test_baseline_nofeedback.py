"""Baseline-3: one-shot template generation without feedback loop.

Selects a fixed subset of candidates in a single write (no iterative
coverage feedback). Represents 'LLM/tool one-pass generation' without agent loop.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sut"))
from order_processor import process_order

# Intentionally incomplete / non-adaptive selection (no coverage feedback)
test_cases = [
    (
        "Happy_Path_Only",
        {
            "customer_id": "C001",
            "is_member": False,
            "items": [("P002", 1)],
            "coupon_code": None,
            "shipping_address": {"city": "Beijing"},
            "is_weekday": True,
        },
        {
            "status": "Success",
            "subtotal": 25.0,
            "discount": 0.0,
            "shipping_cost": 10.0,
            "final_total": 35.0,
        },
    ),
    (
        "Another_Success",
        {
            "customer_id": "C002",
            "is_member": False,
            "items": [("P001", 1)],
            "coupon_code": None,
            "shipping_address": {"city": "Shanghai"},
            "is_weekday": False,
        },
        {
            "status": "Success",
            "subtotal": 1200.0,
            "discount": 0.0,
            "shipping_cost": 0.0,
            "final_total": 1200.0,
        },
    ),
    (
        "Invalid_Format",
        "bad",
        {"status": "Error", "message": "Invalid order format."},
    ),
    (
        "Empty_Items",
        {
            "customer_id": "C001",
            "is_member": False,
            "items": [],
            "coupon_code": None,
            "shipping_address": {"city": "Beijing"},
            "is_weekday": True,
        },
        {"status": "Error", "message": "Order must contain at least one item."},
    ),
]


@pytest.mark.parametrize("case_id, order_details, expected_result", test_cases)
def test_order_processing_scenarios(case_id, order_details, expected_result):
    actual = process_order(order_details)
    assert actual["status"] == expected_result["status"]
    if expected_result["status"] == "Success":
        assert actual["subtotal"] == pytest.approx(expected_result["subtotal"])
        assert actual["discount"] == pytest.approx(expected_result["discount"])
        assert actual["shipping_cost"] == pytest.approx(expected_result["shipping_cost"])
        assert actual["final_total"] == pytest.approx(expected_result["final_total"])
    else:
        assert expected_result["message"] in actual.get("message", "")
