"""Baseline-1: course-provided initial single success case (week7 start state)."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sut"))
from order_processor import process_order

test_cases = [
    (
        "Initial_Cover_Bug1_But_Pass",
        {
            "customer_id": "C_Multi_Item",
            "is_member": False,
            "items": [("P002", 2), ("P002", 1)],
            "coupon_code": "HALFPRICE",
            "shipping_address": {"city": "Guangzhou"},
            "is_weekday": True,
        },
        {
            "status": "Success",
            "subtotal": 75.0,
            "discount": 37.5,
            "shipping_cost": 0.0,
            "final_total": 37.50,
        },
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
