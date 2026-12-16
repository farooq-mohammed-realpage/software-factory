# PAY-88: Invoice summary per tenant, with CSV export
- source: jira — https://realpage.atlassian.net/browse/PAY-88
- type / state: Story / In Progress
- parent: PAY-80

## Description
Finance wants a per-tenant summary of outstanding invoices (count, total, oldest due date) and the ability to export that list as CSV.

## Acceptance criteria (from ticket)
- Summary shows count, total in cents and oldest due date of unpaid invoices for a tenant.
- Summary for a tenant with no unpaid invoices returns count 0, total 0, oldest due date empty.
- Outstanding invoices can be exported as CSV with columns id, amount_cents, due.

## Comments worth knowing
none
