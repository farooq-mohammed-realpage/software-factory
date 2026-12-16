# PRICE-12: Support coupon codes at checkout
- source: pasted — no live link
- type / state: Story / Ready

## Description
Checkout should accept a coupon code. SAVE10 gives 10% off, SAVE25 gives 25% off. Codes are case-insensitive.

## Acceptance criteria (from ticket)
- SAVE10 and SAVE25 apply 10% and 25% off.
- Codes are case-insensitive and surrounding whitespace is ignored.
- Unknown codes raise an error.
