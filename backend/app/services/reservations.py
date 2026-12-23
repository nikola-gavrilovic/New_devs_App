from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, Any, Optional, Tuple
from zoneinfo import ZoneInfo

from sqlalchemy import text

from app.core.database_pool import db_pool

def get_month_range(month: int, year: int, timezone: str) -> Tuple[datetime, datetime]:
    """
    Start of the month and start of the next one, at midnight in the property's time zone.
    """
    tz = ZoneInfo(timezone)
    start_date = datetime(year, month, 1, tzinfo=tz)
    if month < 12:
        end_date = datetime(year, month + 1, 1, tzinfo=tz)
    else:
        end_date = datetime(year + 1, 1, 1, tzinfo=tz)
    return start_date, end_date

def round_to_cents(amount: Decimal) -> Decimal:
    """
    Half a cent rounds up. Use it once, on the final sum.
    """
    return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def build_summary(property_id: str, tenant_id: str, row) -> Dict[str, Any]:
    return {
        "property_id": property_id,
        "tenant_id": tenant_id,
        "total": str(round_to_cents(row.total_revenue or Decimal("0"))),
        "currency": "USD",
        "count": row.reservation_count
    }

async def get_property(session, property_id: str, tenant_id: str):
    """
    Returns the property, or None if it does not belong to this tenant.
    """
    query = text("""
        SELECT id, timezone
        FROM properties
        WHERE id = :property_id AND tenant_id = :tenant_id
    """)
    result = await session.execute(query, {"property_id": property_id, "tenant_id": tenant_id})
    return result.one_or_none()

async def calculate_monthly_revenue(property_id: str, tenant_id: str, month: int, year: int) -> Optional[Dict[str, Any]]:
    """
    Calculates revenue for a specific month. A reservation counts in the month of its check-in.
    """
    query = text("""
        SELECT
            SUM(total_amount) as total_revenue,
            COUNT(*) as reservation_count
        FROM reservations
        WHERE property_id = :property_id
        AND tenant_id = :tenant_id
        AND check_in_date >= :start_date
        AND check_in_date < :end_date
    """)

    async with db_pool.get_session() as session:
        property_row = await get_property(session, property_id, tenant_id)
        if not property_row:
            return None

        start_date, end_date = get_month_range(month, year, property_row.timezone)
        result = await session.execute(query, {
            "property_id": property_id,
            "tenant_id": tenant_id,
            "start_date": start_date,
            "end_date": end_date
        })
        row = result.one()

    return build_summary(property_id, tenant_id, row)

async def calculate_total_revenue(property_id: str, tenant_id: str) -> Optional[Dict[str, Any]]:
    """
    Aggregates revenue from database. Returns None if the property is not this tenant's.
    """
    query = text("""
        SELECT
            SUM(total_amount) as total_revenue,
            COUNT(*) as reservation_count
        FROM reservations
        WHERE property_id = :property_id AND tenant_id = :tenant_id
    """)

    async with db_pool.get_session() as session:
        if not await get_property(session, property_id, tenant_id):
            return None

        result = await session.execute(query, {
            "property_id": property_id,
            "tenant_id": tenant_id
        })
        row = result.one()

    return build_summary(property_id, tenant_id, row)
