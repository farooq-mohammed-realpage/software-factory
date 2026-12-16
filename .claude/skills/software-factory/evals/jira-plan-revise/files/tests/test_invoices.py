from datetime import date

from billing.invoices import Invoice, outstanding


def test_outstanding_filters_tenant_and_paid():
    inv = [Invoice("1", "t1", 100, date(2026, 1, 1)), Invoice("2", "t1", 50, date(2026, 1, 2), paid=True),
           Invoice("3", "t2", 70, date(2026, 1, 3))]
    assert [i.id for i in outstanding(inv, "t1")] == ["1"]
