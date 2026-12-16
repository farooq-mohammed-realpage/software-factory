# Spec: PAY-88 Invoice summary per tenant, with CSV export
status: pending
revision: 1

## Goal
Finance can see a per-tenant summary of outstanding invoices and export the outstanding list as CSV.

## Acceptance criteria
- AC1: Given a tenant with unpaid invoices, when the summary is requested, then it returns count, total_cents and oldest_due of that tenant's unpaid invoices. (source: ticket)
- AC2: Given a tenant with no unpaid invoices, when the summary is requested, then it returns count 0, total_cents 0, oldest_due None. (source: ticket)
- AC3: Given outstanding invoices, when exported, then the CSV has header `id,amount_cents,due` and one row per unpaid invoice of the tenant, ordered by due date. (source: ticket)
- AC4: Given invoices of other tenants, when summary or export runs, then they are excluded. (source: derived — confirm)

## Out of scope
- HTTP endpoint / UI
- Currency formatting

## Phases
### Phase 1: Summary
- changes: add `summary(invoices, tenant_id)` to billing/invoices.py returning a frozen `Summary` dataclass, reusing `outstanding()`
- tests first: tests/test_invoices.py::test_summary_counts_and_totals (AC1, AC4), ::test_summary_empty_tenant (AC2)
- done when: `python -m pytest -q` passes and AC1, AC2, AC4 are covered

### Phase 2: CSV export
- changes: add billing/export.py with `to_csv(invoices, tenant_id) -> str` using the stdlib csv module, reusing `outstanding()`
- tests first: tests/test_export.py::test_csv_header_and_rows (AC3), ::test_csv_excludes_other_tenants (AC4)
- done when: `python -m pytest -q` passes and AC3 is covered

## Profile deviations (ADR)
None.

## Risks and open questions
- Q1: Should the CSV include paid invoices too? (blocking: no — ticket says outstanding)
