#!/usr/bin/env python3
"""Tide Table — Solana hourly bars bot (make.fun bars-replay/v1).

Original strategy, written for this entry. The idea is a tide table,
not a forecast: only swim when the tide is coming in.

- Track every symbol's hourly closes (warm-up bars included).
- Every 6 bars, score each symbol by blended momentum
  (12h and 24h log returns, the shorter weighted double) divided by
  its recent hourly volatility, so calm climbers outrank jumpy ones.
- Hold at most the top 3 symbols whose 12h AND 24h momentum are both
  positive; if none qualify, hold cash. Cash is a position: in a
  falling tape it beats buy-and-hold by simply not participating.
- Size each holding near an equal share of equity, capped by the
  competition weight cap; rebalance only when a holding leaves the
  qualifying set or drifts far from target, to keep fees small.
- A hard stop: any holding down 8% from its average cost is sold at
  the next decision bar regardless of momentum.

Deterministic: no clock, no environment, no randomness; the same
bars always produce the same orders. Simulation only — this bot
trades inside the make.fun replay, never real funds.
"""

import math
import os
import sys

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor")
)
import makefun_bars

REBALANCE_EVERY = 6        # bars between rotation decisions
TOP_N = 3                  # max simultaneous holdings
FAST = 12                  # short momentum lookback (hours)
SLOW = 24                  # long momentum lookback (hours)
STOP_LOSS = -0.08          # exit a holding down this much from cost
SLIPPAGE_BPS = 150         # generous but bounded fill tolerance
DRIFT = 0.35               # rebalance a holding this far off target

history = {}               # symbol -> [close, ...] as floats
bar_index = -1


def momentum(closes, lookback):
    if len(closes) <= lookback or closes[-1 - lookback] <= 0:
        return None
    return math.log(closes[-1] / closes[-1 - lookback])


def volatility(closes, lookback=SLOW):
    window = closes[-(lookback + 1):]
    if len(window) < 3:
        return None
    rets = [math.log(b / a) for a, b in zip(window, window[1:]) if a > 0]
    if len(rets) < 2:
        return None
    mean = sum(rets) / len(rets)
    var = sum((r - mean) ** 2 for r in rets) / len(rets)
    return math.sqrt(var)


def qualifying(state):
    """Symbols with the tide coming in, best score first."""
    scored = []
    for info in state.hello["symbols"]:
        symbol = info["symbol"]
        closes = history.get(symbol, [])
        fast = momentum(closes, FAST)
        slow = momentum(closes, SLOW)
        if fast is None or slow is None:
            continue
        if fast <= 0 or slow <= 0:
            continue
        vol = volatility(closes) or 0.01
        if vol > 0.03:
            continue  # too jumpy for an hourly tide; skip the storm
        score = (2.0 * fast + slow) / (vol + 0.002)
        scored.append((score, symbol))
    scored.sort(reverse=True)
    return [symbol for _, symbol in scored[:TOP_N]]


def on_batch(state, batch):
    global bar_index
    bar_index += 1
    for info in state.hello["symbols"]:
        symbol = info["symbol"]
        close = state.close(symbol)
        if close is not None:
            history.setdefault(symbol, []).append(float(close))

    if state.warming_up:
        return []

    caps = state.hello["caps"]
    fees = state.hello["fees"]
    min_notional = int(fees["min_notional_quote_units"])
    orders = []

    # Hard stop first: cut any holding down STOP_LOSS from its cost.
    stopped = set()
    for symbol, holding in sorted(state.positions.items()):
        value = state.value(symbol, holding.qty)
        if holding.cost > 0 and value <= holding.cost * (1 + STOP_LOSS):
            orders.append({
                "side": "sell",
                "symbol": symbol,
                "qty": holding.qty,
                "max_slippage_bps": SLIPPAGE_BPS,
            })
            stopped.add(symbol)

    if bar_index % REBALANCE_EVERY != 0:
        return orders

    wanted = [s for s in qualifying(state) if s not in stopped]
    wanted_set = set(wanted)

    # Sell holdings that no longer qualify.
    for symbol, holding in sorted(state.positions.items()):
        if symbol not in wanted_set and symbol not in stopped:
            orders.append({
                "side": "sell",
                "symbol": symbol,
                "qty": holding.qty,
                "max_slippage_bps": SLIPPAGE_BPS,
            })

    if not wanted:
        return orders

    # Equal-weight targets, respecting the weight cap.
    weight_cap = caps["max_weight_bps"] / 10000.0
    target_frac = min(1.0 / len(wanted), weight_cap) * 0.98
    cash = state.cash
    for symbol in wanted:
        target = int(state.equity * target_frac)
        held = state.positions.get(symbol)
        held_value = state.value(symbol, held.qty) if held else 0
        gap = target - held_value
        if gap <= 0:
            continue
        if held_value > 0 and gap < target * DRIFT:
            continue  # close enough; save the fee
        spend = min(gap, cash)
        room = state.weight_room(symbol)
        spend = min(spend, room)
        if spend < min_notional:
            continue
        orders.append({
            "side": "buy",
            "symbol": symbol,
            "notional_quote_units": spend,
            "max_slippage_bps": SLIPPAGE_BPS,
        })
        cash -= spend
    return orders[: caps["max_orders_per_bar"]]


if __name__ == "__main__":
    makefun_bars.run(on_batch)
