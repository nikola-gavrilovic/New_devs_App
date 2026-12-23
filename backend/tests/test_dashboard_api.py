from types import SimpleNamespace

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
