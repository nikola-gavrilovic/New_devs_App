from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1 import dashboard
from app.services import reservations


def get_summary(query="property_id=prop-001", tenant_id="tenant-a"):
    app = FastAPI()
    app.include_router(dashboard.router)
    app.dependency_overrides[dashboard.get_current_user] = lambda: SimpleNamespace(tenant_id=tenant_id)
    return TestClient(app).get(f"/dashboard/summary?{query}")


def test_database_failure_is_an_error_not_a_made_up_number(monkeypatch, fake_redis):
    def database_is_down():
        raise ConnectionRefusedError("database is down")

    monkeypatch.setattr(reservations.db_pool, "get_session", database_is_down)

    assert get_summary().status_code == 503
    assert fake_redis.store == {}


def test_user_without_a_company_is_refused():
    assert get_summary(tenant_id=None).status_code == 403


def test_property_of_another_client_is_not_found(monkeypatch):
    async def not_theirs(property_id, tenant_id):
        return None

    monkeypatch.setattr(reservations, "calculate_total_revenue", not_theirs)

    assert get_summary().status_code == 404


@pytest.mark.parametrize("period", ["month=13&year=2024", "month=march&year=2024", "month=3", "year=2024"])
def test_invalid_month_is_rejected(period):
    assert get_summary(f"property_id=prop-001&{period}").status_code == 422


def test_total_is_sent_as_exact_text(monkeypatch):
    async def one_booking(property_id, tenant_id):
        return {"property_id": property_id, "total": "1.01", "currency": "USD", "count": 1}

    monkeypatch.setattr(reservations, "calculate_total_revenue", one_booking)

    assert get_summary().json()["total_revenue"] == "1.01"
