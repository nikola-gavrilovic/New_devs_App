import asyncio
from datetime import datetime, timezone

from app.services import cache, reservations
from app.services.reservations import get_month_range


def test_february_evening_in_utc_is_already_march_in_paris():
    check_in = datetime(2024, 2, 29, 23, 30, tzinfo=timezone.utc)

    start, end = get_month_range(3, 2024, "Europe/Paris")

    assert start <= check_in < end


def test_december_ends_on_the_first_of_january():
    start, end = get_month_range(12, 2024, "America/New_York")

    assert (end.year, end.month, end.day) == (2025, 1, 1)


def test_month_and_all_time_have_separate_cached_numbers(monkeypatch):
    async def fake_month(property_id, tenant_id, month, year):
        return {"total": "100.00"}

    async def fake_total(property_id, tenant_id):
        return {"total": "900.00"}

    monkeypatch.setattr(reservations, "calculate_monthly_revenue", fake_month)
    monkeypatch.setattr(reservations, "calculate_total_revenue", fake_total)

    async def march_then_all_time():
        march = await cache.get_revenue_summary("prop-001", "tenant-a", month=3, year=2024)
        all_time = await cache.get_revenue_summary("prop-001", "tenant-a")
        return march["total"], all_time["total"]

    assert asyncio.run(march_then_all_time()) == ("100.00", "900.00")
