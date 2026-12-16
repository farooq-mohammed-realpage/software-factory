# Spec: PRICE-12 Support coupon codes at checkout
status: pending
revision: 1

## Goal
Checkout can apply a known coupon code to a total in cents.

## Acceptance criteria
- AC1: Given total 1000 and code SAVE10, when applied, then result is 900. Given SAVE25, then 750. (source: ticket)
- AC2: Given code " save10 ", when applied, then it is treated as SAVE10. (source: ticket)
- AC3: Given an unknown code, when applied, then ValueError is raised. (source: ticket)
- AC4: Given an empty or None code, when applied, then the total is returned unchanged. (source: derived — confirm)

## Out of scope
- Storing coupons in a database; expiry dates; stacking coupons.

## Phases
### Phase 1: apply_coupon
- changes: add `COUPONS = {"SAVE10": 10, "SAVE25": 25}` and `apply_coupon(total_cents: int, code: str | None) -> int` to pricing/discount.py, reusing `percent_off`
- tests first: tests/test_discount.py::test_apply_coupon_known_codes (AC1), ::test_apply_coupon_normalises_code (AC2), ::test_apply_coupon_unknown_raises (AC3), ::test_apply_coupon_empty_code (AC4)
- done when: `python -m pytest -q` passes and AC1-AC4 are covered

## Profile deviations (ADR)
None.

## Risks and open questions
none
