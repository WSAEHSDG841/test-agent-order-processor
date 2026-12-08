"""Baseline-2: manual white-box suite from week7 lab (behavior cases only, no bug oracles).

This mirrors the course assignment workflow: students inspect CFG/coverage gaps
and hand-write cases. Spec-oracle bug cases are intentionally excluded so the
baseline represents traditional coverage-oriented white-box testing.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sut"))
from order_processor import process_order

test_cases = [
    (
        "Initial_Cover",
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
    (
        "Invalid_Order_Format",
        "not_a_dict",
        {"status": "Error", "message": "Invalid order format."},
    ),
    (
        "Missing_Required_Fields",
        {"customer_id": "C001", "is_member": False, "items": [("P002", 1)]},
        {"status": "Error", "message": "Invalid order format."},
    ),
    (
        "Is_Weekday_Not_Boolean",
        {
            "customer_id": "C001",
            "is_member": False,
            "items": [("P002", 1)],
            "coupon_code": None,
            "shipping_address": {"city": "Beijing"},
            "is_weekday": "yes",
        },
        {"status": "Error", "message": "is_weekday must be a boolean."},
    ),
    (
        "Empty_Items_List",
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
    (
        "Invalid_Item_Quantity",
        {
            "customer_id": "C001",
            "is_member": False,
            "items": [("P002", 0)],
            "coupon_code": None,
            "shipping_address": {"city": "Beijing"},
            "is_weekday": True,
        },
        {"status": "Error", "message": "Invalid item data for product 'P002'."},
    ),
    (
        "Product_Not_Found",
        {
            "customer_id": "C001",
            "is_member": False,
            "items": [("P999", 1)],
            "coupon_code": None,
            "shipping_address": {"city": "Beijing"},
            "is_weekday": True,
        },
        {"status": "Error", "message": "Product 'P999' not found."},
    ),
    (
        "Insufficient_Stock",
        {
            "customer_id": "C001",
            "is_member": False,
            "items": [("P003", 1)],
            "coupon_code": None,
            "shipping_address": {"city": "Beijing"},
            "is_weekday": True,
        },
        {"status": "Error", "message": "Insufficient stock for Keyboard."},
    ),
    (
        "Fixed_Coupon_And_Pay_Shipping",
        {
            "customer_id": "C001",
            "is_member": False,
            "items": [("P002", 2)],
            "coupon_code": "SAVE10",
            "shipping_address": {"city": "Beijing"},
            "is_weekday": False,
        },
        {
            "status": "Success",
            "subtotal": 50.0,
            "discount": 10.0,
            "shipping_cost": 10.0,
            "final_total": 50.0,
        },
    ),
    (
        "Member_Exclusive_Discount",
        {
            "customer_id": "C_VIP",
            "is_member": True,
            "items": [("P001", 1)],
            "coupon_code": None,
            "shipping_address": {"city": "Beijing"},
            "is_weekday": True,
        },
        {
            "status": "Success",
            "subtotal": 1200.0,
            "discount": 5.0,
            "shipping_cost": 0.0,
            "final_total": 1195.0,
        },
    ),
    (
        "Free_Shipping_Shenzhen",
        {
            "customer_id": "C001",
            "is_member": False,
            "items": [("P002", 1)],
            "coupon_code": None,
            "shipping_address": {"city": "Shenzhen"},
            "is_weekday": False,
        },
        {
            "status": "Success",
            "subtotal": 25.0,
            "discount": 0.0,
            "shipping_cost": 0.0,
            "final_total": 25.0,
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
