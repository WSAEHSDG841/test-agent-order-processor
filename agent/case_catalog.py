"""Catalog of candidate tests mapped to source lines / bug oracles.

The local planner selects from this catalog according to missing coverage
and current goals. This keeps the agent autonomous while remaining
reproducible without an external LLM API.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CandidateCase:
    case_id: str
    covers_lines: tuple[int, ...]
    purpose: str
    order: Any
    expected: dict[str, Any]
    mode: str  # "behavior" (match actual) or "spec" (oracle for bug finding)
    related_bug: str | None = None


def _order(
    customer_id="C001",
    is_member=False,
    items=None,
    coupon_code=None,
    city="Beijing",
    is_weekday=True,
):
    if items is None:
        items = [("P002", 1)]
    return {
        "customer_id": customer_id,
        "is_member": is_member,
        "items": items,
        "coupon_code": coupon_code,
        "shipping_address": {"city": city},
        "is_weekday": is_weekday,
    }


# Line mapping is based on sut/order_processor.py
CANDIDATES: list[CandidateCase] = [
    CandidateCase(
        case_id="Init_MultiItem_HalfPrice_Guangzhou",
        covers_lines=(68, 82, 84, 101, 105, 107, 114, 127, 128, 137, 139),
        purpose="多商品+百分比券+广州包邮，建立基础成功路径",
        order=_order(
            customer_id="C_Multi",
            items=[("P002", 2), ("P002", 1)],
            coupon_code="HALFPRICE",
            city="Guangzhou",
            is_weekday=True,
            is_member=False,
        ),
        expected={
            "status": "Success",
            "subtotal": 75.0,
            "discount": 37.5,
            "shipping_cost": 0.0,
            "final_total": 37.5,
        },
        mode="behavior",
    ),
    CandidateCase(
        case_id="Invalid_Order_NotDict",
        covers_lines=(45, 47),
        purpose="覆盖订单格式非法分支",
        order="not_a_dict",
        expected={"status": "Error", "message": "Invalid order format."},
        mode="behavior",
    ),
    CandidateCase(
        case_id="Missing_Required_Fields",
        covers_lines=(45, 47),
        purpose="缺少必需字段",
        order={"customer_id": "C001", "is_member": False, "items": [("P002", 1)]},
        expected={"status": "Error", "message": "Invalid order format."},
        mode="behavior",
    ),
    CandidateCase(
        case_id="Is_Weekday_Not_Boolean",
        covers_lines=(48, 49),
        purpose="is_weekday 类型错误",
        order=_order(is_weekday="yes"),  # type: ignore[arg-type]
        expected={"status": "Error", "message": "is_weekday must be a boolean."},
        mode="behavior",
    ),
    CandidateCase(
        case_id="Empty_Items_List",
        covers_lines=(52, 53),
        purpose="空商品列表",
        order=_order(items=[]),
        expected={"status": "Error", "message": "Order must contain at least one item."},
        mode="behavior",
    ),
    CandidateCase(
        case_id="Invalid_Item_Quantity",
        covers_lines=(70, 71),
        purpose="数量非法",
        order=_order(items=[("P002", 0)]),
        expected={"status": "Error", "message": "Invalid item data for product 'P002'."},
        mode="behavior",
    ),
    CandidateCase(
        case_id="Product_Not_Found",
        covers_lines=(75, 76, 86, 87),
        purpose="商品不存在",
        order=_order(items=[("P999", 1)]),
        expected={"status": "Error", "message": "Product 'P999' not found."},
        mode="behavior",
    ),
    CandidateCase(
        case_id="Insufficient_Stock",
        covers_lines=(78, 79, 80, 86, 87),
        purpose="库存不足",
        order=_order(items=[("P003", 1)]),
        expected={"status": "Error", "message": "Insufficient stock for Keyboard."},
        mode="behavior",
    ),
    CandidateCase(
        case_id="Fixed_Coupon_Pay_Shipping",
        covers_lines=(103, 104, 125, 137),
        purpose="固定券 + 非包邮城市收运费",
        order=_order(items=[("P002", 2)], coupon_code="SAVE10", city="Beijing", is_weekday=False),
        expected={
            "status": "Success",
            "subtotal": 50.0,
            "discount": 10.0,
            "shipping_cost": 10.0,
            "final_total": 50.0,
        },
        mode="behavior",
    ),
    CandidateCase(
        case_id="Member_Exclusive_Discount",
        covers_lines=(111, 112, 127, 128),
        purpose="会员专属折扣与满额包邮",
        order=_order(
            customer_id="C_VIP",
            is_member=True,
            items=[("P001", 1)],
            coupon_code=None,
            city="Beijing",
            is_weekday=True,
        ),
        expected={
            "status": "Success",
            "subtotal": 1200.0,
            "discount": 5.0,
            "shipping_cost": 0.0,
            "final_total": 1195.0,
        },
        mode="behavior",
    ),
    CandidateCase(
        case_id="Free_Shipping_Shenzhen",
        covers_lines=(127, 128),
        purpose="深圳免运费",
        order=_order(items=[("P002", 1)], city="Shenzhen", is_weekday=False),
        expected={
            "status": "Success",
            "subtotal": 25.0,
            "discount": 0.0,
            "shipping_cost": 0.0,
            "final_total": 25.0,
        },
        mode="behavior",
    ),
    # NOTE: line 116 (total_after_discount < 0 clamp) is unreachable with the
    # current PRODUCT/COUPON databases (max fixed discount is 10, cheapest item 25).
    # Spec oracles for known implanted bugs (from course lab)
    CandidateCase(
        case_id="Bug1_Percent_Coupon_Single_Item",
        covers_lines=(105, 106, 107),
        purpose="规格预言：单商品也应享受百分比券（暴露 Bug1）",
        order=_order(
            items=[("P001", 1)],
            coupon_code="HALFPRICE",
            city="Beijing",
            is_weekday=False,
        ),
        expected={
            "status": "Success",
            "subtotal": 1200.0,
            "discount": 600.0,
            "shipping_cost": 0.0,
            "final_total": 600.0,
        },
        mode="spec",
        related_bug="Bug1_percent_requires_multi_item",
    ),
    CandidateCase(
        case_id="Bug2_Member_Overwrites_Coupon",
        covers_lines=(111, 112),
        purpose="规格预言：会员折扣应累加而非覆盖优惠券（暴露 Bug2）",
        order=_order(
            customer_id="C_VIP",
            is_member=True,
            items=[("P001", 1)],
            coupon_code="SAVE10",
            city="Beijing",
            is_weekday=True,
        ),
        expected={
            "status": "Success",
            "subtotal": 1200.0,
            "discount": 15.0,
            "shipping_cost": 0.0,
            "final_total": 1185.0,
        },
        mode="spec",
        related_bug="Bug2_member_overwrites_coupon",
    ),
]


def cases_to_python(cases: list[CandidateCase]) -> str:
    """Serialize selected cases into a pytest test_cases list + harness."""
    lines = ["test_cases = ["]
    for c in cases:
        lines.append(f"    ({c.case_id!r},")
        lines.append(f"     {repr(c.order)},")
        lines.append(f"     {repr(c.expected)}),")
        lines.append("")
    lines.append("]")
    lines.append("")
    lines.append("")
    lines.append("@pytest.mark.parametrize('case_id, order_details, expected_result', test_cases)")
    lines.append("def test_order_processing_scenarios(case_id, order_details, expected_result):")
    lines.append("    actual = process_order(order_details)")
    lines.append("    assert actual['status'] == expected_result['status'], case_id")
    lines.append("    if expected_result['status'] == 'Success':")
    lines.append("        assert actual['subtotal'] == pytest.approx(expected_result['subtotal'])")
    lines.append("        assert actual['discount'] == pytest.approx(expected_result['discount'])")
    lines.append("        assert actual['shipping_cost'] == pytest.approx(expected_result['shipping_cost'])")
    lines.append("        assert actual['final_total'] == pytest.approx(expected_result['final_total'])")
    lines.append("    else:")
    lines.append("        assert expected_result['message'] in actual.get('message', '')")
    lines.append("")
    return "\n".join(lines)
