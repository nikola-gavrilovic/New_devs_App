from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.services.reservations import build_summary, round_to_cents


@pytest.mark.parametrize("amount, expected", [
    ("1.005", "1.01"),
    ("999.994", "999.99"),
    ("2250.000", "2250.00"),
])
def test_half_a_cent_rounds_up(amount, expected):
    assert str(round_to_cents(Decimal(amount))) == expected


def test_only_the_final_sum_is_rounded():
    bookings = [Decimal("333.335")] * 3
    row = SimpleNamespace(total_revenue=sum(bookings), reservation_count=3)

    assert build_summary("prop-001", "tenant-a", row)["total"] == "1000.01"
