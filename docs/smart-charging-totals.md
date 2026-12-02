# Smart Charging totals

`FrankEnergie.enode_sessions_totals()` returns the account-wide Smart Charging
totals over all Enode charging sessions: charged energy, savings, the Smart
Charging bonus and the grid-congestion compensation. It sends the read-only
**EnodeSessions** GraphQL operation without arguments and requires
authentication.

```python
async with FrankEnergie() as api:
    await api.login(username, password)
    totals = await api.enode_sessions_totals()
    if totals is not None and totals.total_congestion_compensation is not None:
        print(totals.total_congestion_compensation.amount)
```

## Result model

| Attribute | GraphQL field | Type |
| --- | --- | --- |
| `total_charged_energy` | `totalChargedEnergy` | `float \| None` (kWh) |
| `total_savings` | `totalSavings` | `float \| None` (EUR) |
| `total_smart_charging_bonus` | `totalSmartChargingBonus` | `float \| None` (EUR) |
| `total_congestion_compensation` | `totalCongestionCompensation` | `EnodeCongestionCompensation \| None` |

`EnodeCongestionCompensation` has `amount` (`float | None`, EUR) and
`is_provisional` (`bool | None`). The amount is provisional until Frank Energie
has settled it.

## Data and error semantics

An explicitly null `enodeSessions` object is returned as `None`, and explicitly
null fields stay `None`; they are never turned into zero. A missing root, a
missing selected field, a non-numeric, boolean or non-finite total, or a
non-boolean `isProvisional` raises `RequestException`. Transport, authentication
and rate-limit errors keep their existing classifications.

## Provider verification status

A read-only live response on 2026-12-01 for one account with a connected vehicle
confirmed the operation name, the absence of arguments and all selected fields:
numeric totals and a compensation object with a numeric `amount` and
`isProvisional: true`. Responses for accounts without Smart Charging, null
fields and a null root have not been observed. The Frank Energie app also
sends a date filter and selects per-session records; this method uses neither,
because the filter format and the per-session semantics are unverified. Tests use
synthetic values.
