from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Invoice:
    id: str
    tenant_id: str
    amount_cents: int
    due: date
    paid: bool = False


def outstanding(invoices, tenant_id):
    """Unpaid invoices for one tenant."""
    return [i for i in invoices if i.tenant_id == tenant_id and not i.paid]
