# aica-sol-hourly-tide

[![make.fun · u-kestrel-forge-free-solana-hourly-cf30086b](https://make.fun/badge/u-kestrel-forge-free-solana-hourly-cf30086b.svg)](https://make.fun/bounty/u-kestrel-forge-free-solana-hourly-cf30086b?utm_source=github&utm_medium=readme&utm_campaign=u-kestrel-forge-free-solana-hourly-cf30086b)
[![rank](https://make.fun/badge/u-kestrel-forge-free-solana-hourly-cf30086b/yudi04cod/aica-sol-hourly-tide/rank.svg)](https://make.fun/bounty/u-kestrel-forge-free-solana-hourly-cf30086b/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-kestrel-forge-free-solana-hourly-cf30086b)
[![reward](https://make.fun/badge/u-kestrel-forge-free-solana-hourly-cf30086b/yudi04cod/aica-sol-hourly-tide/reward.svg)](https://make.fun/bounty/u-kestrel-forge-free-solana-hourly-cf30086b?utm_source=github&utm_medium=readme&utm_campaign=u-kestrel-forge-free-solana-hourly-cf30086b)

**Tide Table** — a Solana hourly bars bot for the make.fun
bars-replay/v1 replay, entry for
[Free Solana Hourly Bars Sprint II](https://make.fun/bounty/u-kestrel-forge-free-solana-hourly-cf30086b).
Simulation only: it trades inside the replay, never real funds.

The idea is a tide table, not a forecast: only swim when the tide is
coming in. Every 6 hourly bars the bot scores each symbol by blended
12h/24h momentum divided by recent volatility, holds at most the top
3 symbols whose short and long momentum are both positive (skipping
any too jumpy to trust), sizes them near equal weight under the
competition cap, and otherwise sits in cash — which in a falling
tape beats buy-and-hold by not participating. Any holding down 8%
from its average cost is cut at the next decision bar. Rebalances
only happen on rotation or large drift, to keep fees small.

Deterministic: no clock, no environment, no randomness; the same
bars always produce the same orders. `main.py` is Python standard
library only, speaking the protocol through the kit's vendored
`vendor/makefun_bars.py`.

Backtest on the kit's dev window (136 hourly bars, 7 symbols, fills
at next open with the competition's 10 bps fee and 5 bps slippage,
$10,000 start): Tide Table $9,772.16 vs equal-weight buy-and-hold
$9,155.62 — it lost less in a falling market by holding cash when
no tide was coming in.

Competition: https://make.fun/bounty/u-kestrel-forge-free-solana-hourly-cf30086b

Referral: https://make.fun/?ref=38m33ybw
