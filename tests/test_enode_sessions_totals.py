"""Tests for the account-wide Enode Smart Charging session totals."""

from unittest.mock import patch

import pytest

from python_frank_energie import FrankEnergie
from python_frank_energie.exceptions import AuthRequiredException, RequestException
from python_frank_energie.models import EnodeCongestionCompensation, EnodeSessionsTotals

pytestmark = pytest.mark.asyncio

# Synthetic values in the observed response shape.
SESSIONS: dict[str, object] = {
    "totalChargedEnergy": 1234.5,
    "totalSavings": 12.3456,
    "totalSmartChargingBonus": 7,
    "totalCongestionCompensation": {"amount": 1.2345, "isProvisional": True},
}


async def _fetch(response: object) -> EnodeSessionsTotals | None:
    """Fetch the totals from a mocked GraphQL response."""
    client = FrankEnergie(auth_token="test_token")
    with patch.object(client, "_query", return_value=response) as query:
        result = await client.enode_sessions_totals()
    assert query.await_args.args[0].operation_name == "EnodeSessions"
    return result


async def test_complete_response() -> None:
    """All selected totals are parsed; integers become floats."""
    totals = await _fetch({"data": {"enodeSessions": SESSIONS}})

    assert totals == EnodeSessionsTotals(
        total_charged_energy=1234.5,
        total_savings=12.3456,
        total_smart_charging_bonus=7.0,
        total_congestion_compensation=EnodeCongestionCompensation(amount=1.2345, is_provisional=True),
    )
    assert totals["totalSavings"] == pytest.approx(12.3456)


async def test_explicit_nulls_are_kept() -> None:
    """Explicitly null totals stay None instead of becoming zero."""
    sessions = dict.fromkeys(SESSIONS)
    totals = await _fetch({"data": {"enodeSessions": sessions}})

    assert totals == EnodeSessionsTotals(None, None, None, None)


async def test_null_compensation_fields() -> None:
    """A compensation object with null fields keeps them as None."""
    sessions = {**SESSIONS, "totalCongestionCompensation": {"amount": None, "isProvisional": None}}
    totals = await _fetch({"data": {"enodeSessions": sessions}})

    assert totals is not None
    assert totals.total_congestion_compensation == EnodeCongestionCompensation(amount=None, is_provisional=None)


async def test_null_enode_sessions() -> None:
    """An explicitly null root object is returned as None."""
    assert await _fetch({"data": {"enodeSessions": None}}) is None


@pytest.mark.parametrize(
    "response",
    [
        None,
        {},
        {"data": None},
        {"data": {}},
        {"data": {"enodeSessions": []}},
        {"data": {"enodeSessions": {k: v for k, v in SESSIONS.items() if k != "totalSavings"}}},
        {"data": {"enodeSessions": {**SESSIONS, "totalSavings": "12.3"}}},
        {"data": {"enodeSessions": {**SESSIONS, "totalSavings": True}}},
        {"data": {"enodeSessions": {**SESSIONS, "totalSavings": float("nan")}}},
        {"data": {"enodeSessions": {k: v for k, v in SESSIONS.items() if k != "totalCongestionCompensation"}}},
        {"data": {"enodeSessions": {**SESSIONS, "totalCongestionCompensation": 1.2}}},
        {"data": {"enodeSessions": {**SESSIONS, "totalCongestionCompensation": {"amount": 1.2}}}},
        {
            "data": {
                "enodeSessions": {**SESSIONS, "totalCongestionCompensation": {"amount": 1.2, "isProvisional": "yes"}}
            }
        },
    ],
)
async def test_malformed_response_raises(response: object) -> None:
    """Missing or malformed selections raise instead of being reported as totals."""
    with pytest.raises(RequestException):
        await _fetch(response)


async def test_requires_authentication() -> None:
    """The totals are account data and need a signed-in client."""
    client = FrankEnergie()
    with patch.object(client, "_query") as query, pytest.raises(AuthRequiredException):
        await client.enode_sessions_totals()
    query.assert_not_called()
