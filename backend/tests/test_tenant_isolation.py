import asyncio

from app.core.tenant_resolver import TenantResolver
from app.services import cache, reservations


def test_clients_sharing_a_property_id_get_their_own_numbers(monkeypatch):
    totals = {"tenant-a": "2250.00", "tenant-b": "0.00"}

    async def fake_total(property_id, tenant_id):
        return {"property_id": property_id, "total": totals[tenant_id]}

    monkeypatch.setattr(reservations, "calculate_total_revenue", fake_total)

    async def sunset_then_ocean():
        sunset = await cache.get_revenue_summary("prop-001", "tenant-a")
        ocean = await cache.get_revenue_summary("prop-001", "tenant-b")
        return sunset["total"], ocean["total"]

    assert asyncio.run(sunset_then_ocean()) == ("2250.00", "0.00")


def test_unknown_user_does_not_become_another_client():
    tenant_id = asyncio.run(
        TenantResolver.resolve_tenant_id(user_id="user-x", user_email="stranger@example.com")
    )

    assert tenant_id is None
