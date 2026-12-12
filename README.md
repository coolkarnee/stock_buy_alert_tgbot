The live scanner's entry alerts arrive only after the market opens. When the live workflow is manually started around 09:00 IST, it sends the Qullamagie strong-stock universe briefing immediately after the opening market summary and breadth update (normally after the 09:35 IST context check). Individual Qullamagie BUY alerts are sent only when their live entry criteria pass. If Telegram credentials are absent, messages are printed to the workflow log.

Within one monitoring run, EP and Momentum BUY are limited to one alert per stock per IST date; Pullback is limited independently to one 5-minute and one 15-minute alert per stock per date; and EP Radar ORB is limited to one alert per opening-range window per stock per date. No order is placed automatically. Telegram delivery requires the configured Telegram credentials; otherwise the message is available in the workflow log.

### Pullback entry alerts

Pullback alerts run as a separate equity signal path on the same universe as the Momentum scanner. The daily gate requires at least 50 completed trading sessions, `EMA9 > EMA21`, the existing minimum turnover filter, and a stock price strictly above `MIN_PRICE` (₹20 by default). The older `EMA21 > EMA50` requirement is intentionally not used. The stock must also show momentum in at least one of these completed-session return windows: 1M/21 sessions >19%, 3M/63 sessions >29%, 6M/126 sessions >49%, or 1Y/252 sessions >99%.

Pullback candidates also use the Momentum scanner's strength, proximity, and volatility gates: the price must be within 15% of the latest 52-week high before 63 completed sessions, within 20% thereafter, and ATR14 must be strictly above `MIN_ATR_PCT` (3.49% by default). The ATR calculation uses the 13 prior true ranges plus the current developing day's range, matching the Momentum BUY logic. These are trading-session windows, not calendar months.

### Live workflow sequence and alert catalogue

The equity live-alert workflow is manually dispatched and the monitor runs in IST. The sequence below describes the messages produced by `jobs.live_monitor`. Messages are sent through Telegram when credentials are configured; otherwise the same text is printed to the workflow log. No alert places an order.

1. **Scanner started:** after the Upstox WebSocket connects (the monitor waits until approximately 09:00 IST), the workflow sends one `NSE LIVE SCANNER STARTED` message. It reports the number of subscribed live-ready symbols.
2. **Pre-open EP gap candidates:** at 09:15 IST, the workflow prints symbols whose pre-open indicative equilibrium price (IEP) is at least `EP_MIN_GAP_PCT` (default 4%) above the previous close. This is a log message only, not an EP alert.
3. **Opening market summary:** approximately 20 minutes after 09:15, normally around 09:35 IST, the workflow sends the index market summary.
4. **Market breadth, in this order:** the delayed opening step sends three TradingView breadth messages: advancing/declining stocks, new highs/lows, then stocks above the 20/50/200-day moving averages. Charts are attached when rendering succeeds.
5. **Qullamagie universe briefing:** after breadth, one watchlist report is sent. It ranks the top 10% of the 1M, 3M, and 6M movers, with a maximum of 20 stocks in the combined report. A watchlist leader is not necessarily a live entry.
6. **Live entry alerts:** the monitor evaluates quotes continuously. Within each evaluation cycle, delivery order is **EP**, **Pullback**, **Qullamagie Buy Alert**, **Momentum BUY (breakout)**, then **EP Radar ORB BUY**. Each path has independent suppression, so different alert types can arrive for the same stock on the same day.
7. **Closing summary and stop:** after the 15:20 IST evaluation cutoff, the workflow disconnects, sends the closing market summary with alert counts, saves the closing regime snapshot, and sends `NSE LIVE SCANNER STOPPED`. If it stops before the opening summary, no closing summary is sent.

#### EPISODIC PIVOT BUY (EP)

The pre-open candidate log is not an EP alert. An EP alert is sent only when all of these pass:

- The actual regular-session open is at least `EP_MIN_GAP_PCT` above the previous close (default **4%**); the IEP only nominates the candidate.
- After 21 completed sessions, live price is above developing EMA21. Earlier history is EMA warm-up.
- Live price is strictly above `MIN_PRICE` (default **₹20**).
- ATR is strictly above `EP_MIN_ATR_PCT` (default **3%**) after 14 ATR inputs; before warm-up this condition passes.
- Live turnover is strictly above `MIN_TURNOVER_CR` (default **₹20 Cr**) using the developing 50-session turnover calculation.

The EP message shows price, opening gap, previous-day-low reference, ATR, turnover, performance windows, sector, and market context. EP does not require Momentum volume surge, swing strength, 52-week proximity, ORB, or the Momentum 8% stop gate.

#### Pullback entry alert

Pullback first requires at least 50 completed daily sessions, `EMA9 > EMA21` (no EMA21-to-EMA50 requirement), and average turnover above `MIN_TURNOVER_CR` from the latest 20 completed sessions. At live evaluation it also requires:

- price strictly above `MIN_PRICE` (default **₹20**);
- at least one completed-session gain strictly above: 21 sessions >19%, 63 sessions >29%, 126 sessions >49%, or 252 sessions >99%;
- proximity to the 52-week high matching Momentum: within 15% before 63 completed sessions and within 20% thereafter;
- ATR14 strictly above `MIN_ATR_PCT` (default **3.49%**), using the 13 prior true ranges plus today's developing range;
- a support retest and confirmation. Hourly EMA9, hourly EMA21, and anchored VWAP are added when available. A completed 5-minute or 15-minute candle must touch a support level within the 0.35% tolerance band, and a later completed candle must close above the preceding candle high; and
- the lower of today's low and the trigger-candle low must be below entry and no more than 2% away.

The alert shows entry, trigger high, support name, stop, 0.3% risk amount, optional quantity from `PORTFOLIO_EQUITY`, daily EMA9, and market context. Five-minute and 15-minute alerts are suppressed independently, so one stock can receive one of each timeframe per day.

#### Qullamagie Buy Alert

This is separate from the Qullamagie universe briefing. A live Qullamagie entry requires price above ₹20, average turnover at least `QULLAMAGGIE_MIN_TURNOVER_CR` (default ₹10 Cr), ADR14 strictly above 3.5%, price above the previous close, a confirmed 3m/5m/15m/30m/60m ORB, and entry-day-low risk greater than 0% and no wider than ADR.

Its setup must be either:

- **High Tight Flag:** a 20% or greater 1M/3M impulse, 10-session range no wider than 15%, higher lows, price above EMA10 and EMA21, and both EMAs rising; or
- **Episodic Pivot:** opening gap at least `EP_MIN_GAP_PCT` and current volume at least twice the prior 20-session average.

The message labels the setup and includes ORB windows, gap, stop risk, ADR, ATR, ADX, performance, sector, and market context.

#### Momentum BUY (breakout)

There is no separate generic `BREAKOUT` Telegram alert. The breakout check is one required condition inside `MOMENTUM BUY`; every check below must pass:

- valid positive live price, volume, and daily OHLC;
- price above developing EMA21 after 21 completed sessions, with earlier history as warm-up;
- volume confirmation from RVOL >1.30x, pocket pivot, first-30-minute surge, price up at least 4% from open, or daily volume above 9 million;
- price above the previous close;
- price above the previous-session reference by `BREAKOUT_BUFFER_PCT` (0.50%). Normally the reference is the lower of previous high and close. If the previous candle closed more than `DARK_RED_CANDLE_DROP_PCT` (4%) below its open, only previous high is used;
- after 63 completed sessions, at least one configured strength move passes: 1W/5 sessions >10%, 1M/21 >19%, 3M/63 >29%, 6M/126 >49%, 1Y/252 >99%, 18M/378 >149%, or 24M/504 >199%. Earlier history is warm-up;
- proximity to the 52-week high: within 15% before 63 sessions and within 20% thereafter;
- ATR14 strictly above `MIN_ATR_PCT` (3.49%) after ATR warm-up;
- price strictly above ₹20 and live turnover strictly above ₹20 Cr;
- at least one opening-range breakout; and
- previous-day-low stop distance greater than 0% and no more than 8%.

With the default `OPENING_RANGE_BREAKOUT_MODE="close"`, a completed candle must close above the range high. With `"spot"`, the live price crossing the range high is enough. The message includes price, stop, max position, gap/move, ATR, turnover, 52-week context, matched strength periods, volume confirmations, ORB windows, and market context.

#### EP Radar ORB BUY

EP Radar ORB is a separate gap-and-opening-range alert; it does not require the full EP, Pullback, or Momentum BUY rules. It requires an actual opening candle at least 4% above the previous close, a complete 3m/5m/15m/30m/60m opening range, and either a later completed close above that range high (`close` mode) or a live price crossing it (`spot` mode). Its quality gate requires price above ₹20, live turnover above ₹20 Cr, and price above developing EMA21 after 21 sessions; EMA is warm-up earlier. Missing opening minutes prevent that window from qualifying. Each window sends at most one `EP_ORB_<window>M` alert per stock per IST date, so one stock can generate multiple EP Radar ORB alerts.

The EP Radar message includes close/spot mode, breakout price, opening-range high, opening gap, ADX14, previous-day-low reference, and market context. A stock can independently generate EP, Pullback, Qullamagie, Momentum BUY, and one or more EP Radar ORB alerts; the raw alert CSV retains every event even though same-day performance selects the earliest alert as the first trade entry.

The live trigger uses the existing WebSocket price stream to build completed 5-minute and 15-minute candles locally. After a support touch, a candle must close above the preceding candle high. The alert is rejected when the stop at the lower of the day low and trigger-candle low is more than 2% from entry. The message includes the 0.3% equity-risk amount, quantity when `PORTFOLIO_EQUITY` is configured, the stop, and the daily EMA9 trailing level. It is an alert only; the monitor does not place orders or maintain broker positions.

Set the optional `PORTFOLIO_EQUITY` environment variable to calculate quantity. If it is absent, the alert still contains the entry, stop, risk percentage, and trailing rule, but displays that equity configuration is required for quantity sizing. The existing workflow secrets and existing Momentum, EP, Qullamagie, and EP-radar criteria are unchanged.

## Setup

Use Python 3.12 to match every GitHub Actions workflow. Python 3.9+ is required by the code itself (`zoneinfo` and `ThreadPoolExecutor.cancel_futures`), but Python 3.12 is the tested/automation runtime. Install dependencies in a virtual environment:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

On Windows PowerShell, use:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If `py` is not recognized (launcher not on PATH), use the full interpreter path instead, e.g. `& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m venv .venv`. If winget's `msstore` source fails with a certificate error, install with `winget install --id Python.Python.3.12 --source winget --scope user`. The repo has no `.gitignore`; hide local files per clone (see the quick reference below).

Set `UPSTOX_ACCESS_TOKEN` for Upstox historical and streaming data. Set both `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` to deliver Telegram messages. `TELEGRAM_CHAT_ID` may contain comma-separated chat IDs. If either Telegram setting is absent, alerts are printed to standard output instead of sent.

### Local quick reference (Windows)

Run from the repo root. Uses the venv interpreter directly, so activation is not required.

| Task | Command |
| --- | --- |
| Create venv (one-time) | `& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m venv .venv` |
| Install / update deps | `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` |
| Run offline tests (no network) | `.\.venv\Scripts\python.exe -m unittest tests.test_rate_limits tests.test_signal_history tests.test_ep_radar tests.test_live_engine tests.test_pullback tests.test_sector tests.test_alerts tests.test_universe -v` |
| Preview breadth alerts (live TradingView, prints text; no Telegram without tokens) | `.\.venv\Scripts\python.exe -c "from datetime import date; from scanner.breadth import send_breadth_alerts; send_breadth_alerts(date.today())"` |
| Check Upstox index symbols (needs token) | `$env:UPSTOX_ACCESS_TOKEN="..."; .\.venv\Scripts\python.exe -m tests.test_upstox_indices` |
| Telegram connectivity (needs bot token + chat ID) | `.\.venv\Scripts\python.exe -m tests.test_telegram` |
| Clean generated files | `Get-ChildItem -Recurse -Directory -Filter __pycache__ \| Where-Object FullName -notlike "*\.venv\*" \| Remove-Item -Recurse -Force; Remove-Item artifacts\live_alerts.csv,artifacts\performance.csv,artifacts\performance_summary.txt -ErrorAction SilentlyContinue` |

Notes:
- If emoji printing fails in the Windows console (`UnicodeEncodeError`), set `$env:PYTHONIOENCODING="utf-8"` first; GitHub runners are unaffected.
- The breadth preview writes today's row to `artifacts/market_breadth.csv`; discard it with `git restore artifacts/market_breadth.csv` (or delete it if untracked) unless you want it committed.
- Generated local outputs: `.venv/`, `__pycache__/`, and transient files under `artifacts/`. The current clone excludes these locally via `.git/info/exclude`; do not commit that local exclude file.

Run one of the scripts from the repository root:

```powershell
python -m jobs.live_monitor
python -m jobs.performance
python -m jobs.swing_performance
python -m unittest tests.test_live_engine -v
python -m tests.test_telegram
```

`jobs.performance` expects `artifacts/live_alerts.csv` produced by the live monitor. The Telegram test module does not need the Upstox token, though the workflow supplies it. The repository does not include a checked-in `.env` loader; configure environment variables in the shell, IDE, or workflow secrets.

For a local first run, execute the unittest suite before contacting external APIs. The live monitor, performance evaluator, swing report, and Telegram smoke test require network access; the live monitor also requires a valid Upstox token.

## Data And Universe

The universe is rebuilt each run. `scanner/universe.py` collects the union of constituents from Nifty 500, Nifty MidSmallcap 400, Nifty Microcap 250, and Nifty Smallcap 250 CSVs, plus IPOs whose actual listing date is within `IPO_LOOKBACK_MONTHS` (default 12 months). The rolling cutoff includes the date exactly 12 months before today. Symbols are uppercased and de-duplicated. `scanner/upstox.py` downloads the Upstox instrument master and retains matching `NSE_EQ` instruments of type `EQ` with normal security type.

Universe sources are external services, not bundled files. Individual source failures are printed as warnings; loading can continue if another source returns symbols. The run stops if no symbols are collected. Instruments not found in Upstox's instrument master are omitted.

The live monitor fetches approximately two years of daily candles for each eligible stock. Live state preparation uses `UPSTOX_MAX_WORKERS` (default eight), removes candles dated today, and requires at least one completed daily bar. BUY-alert context uses the exact NIFTY 500 index and the latest available stocks-above-200-MA breadth. Failed or empty history requests are skipped; unavailable context inputs are shown as NA.

Upstox REST requests share `scanner/upstox.py`'s thread-safe limiter across daily history, intraday candles, quote snapshots, company profiles and IPO pagination, including every retry. Safety budgets are `UPSTOX_REQUESTS_PER_SECOND=8`, `UPSTOX_REQUESTS_PER_MINUTE=480` and `UPSTOX_REQUESTS_PER_30_MINUTES=1950`, below the stated broker ceilings of 10/s, 500/min and 2,000/30min. The limiter spaces calls against the tightest budget: **one request approximately every 0.923 seconds at the defaults** (about 65/min sustained), not 8/s or 480/min sustained. Raising the longer-window budgets reduces safety headroom; 8/s alone does not protect the 30-minute quota. Invalid budgets above those ceilings fail explicitly. Most requests use a 15-second timeout and one transient-error retry; IPO pages retain two retries and a 20-second timeout. HTTP 429/selected 5xx responses set a shared cooldown, honoring numeric or HTTP-date `Retry-After` without the previous five-second cap. Exhausted requests still surface errors.

This is a **per-process** REST budget, not an account-wide quota coordinator. Do not overlap live, performance, swing or other applications using the same Upstox account/token; independent processes/runners can exceed the combined broker quota. The live WebSocket streams prices without one REST request per tick; its SDK connection/reconnect and subscription limits are separate. Public Nifty CSVs and the Upstox instrument-master asset download are not calls to `api.upstox.com` and remain outside this limiter.

Budget compliance trades throughput for safety: 900 one-request-per-stock history loads take about 13.8 minutes at minimum, before other calls/network delays. Full-universe startup can therefore delay opening alerts; start sufficiently early or arrange preloading before the session. Roughly 65 REST calls/minute sustained are available across candle refreshes, profiles and other requests. A large EP radar cannot refresh every candidate each minute simultaneously: candle requests queue and close confirmations can be reconstructed later, while spot alerts use the live price available when evaluated. Rate limiting does not guarantee timely provider data or Telegram delivery.

## Qullamagie Post-Breadth Briefing and Buy Alerts

When the live-monitor workflow is manually started around 09:00 IST, it sends
this report after the opening market summary and breadth alerts, normally after
the 09:35 IST context check. It reuses the live monitor's two-year daily
candle download across the existing NSE universe and selects stocks in the top
10% for at least one of the 1-month, 3-month, or 6-month return rankings. The
report lists those leaders when they pass the following India-focused
price, liquidity, and volatility filters:

- Price above ₹20, average turnover of at least ₹10 crore calculated over the
  latest 20 completed sessions, and
  14-session ADR above 3.5%.
- For fewer than 10 completed sessions, the EMA trend filter is warm-up and
  passes. From 10 through 20 sessions, price must be above EMA10. From 21
  sessions onward, price must be above EMA21 and EMA10 must be above EMA21.
  The stock must also be no more than 20% below the highest high in the latest
  252 completed sessions. For newly listed stocks, the highest high and
  drawdown are calculated from all available completed sessions.
- Each ranking period contributes at most 20 names. Since the 1M, 3M, and 6M
  lists can overlap, the combined report is capped at 20 stocks overall.
- The current report evaluates every completed history supplied by the live
  monitor before ranking. The display cap is 20; there is not currently a
  separate raw-analysis cap of 60 stocks. Adding such a cap would require a
  defined pre-ranking selection rule so that the universe is not changed by
  arbitrary input order.
- **High Tight Flag:** at least a 20% gain over 1 or 3 months, a 10-session
  range no wider than 15%, rising lows, price above EMA10 and EMA21, and both
  averages rising.
- **Episodic Pivot:** the latest completed session opened at least 4% above the
  prior close and traded at least 2x its prior 20-session average volume.

The post-breadth report is a watchlist based on completed candles; it is sent
once after the opening summary and breadth update, normally around 09:35 IST.
It lists each top-10% leader separately for 1M, 3M, and 6M (including which
period made it a leader), along with its performance and sector. A top-10%
leader is listed even when it has not completed either the High Tight Flag or
Episodic Pivot setup; it is labeled `LEADER` in that case. An individual
**Qullamagie Buy Alert** is sent only after its
live setup and entry criteria pass: a High Tight Flag needs the 20%+ 1M/3M
impulse, tight range, higher lows, rising EMA10/EMA21 and price above both; an
EP needs an opening gap of at least the configured 4% threshold and at least
2x volume. Both require a confirmed
opening-range breakout, price above the prior close, ADR above 3.5%, average
turnover of at least ₹10 crore, and entry-day-low risk no wider than one ADR.
The buy message includes the available market context and a TradingView chart
button. It also shows ATR14 as a volatility reference and ADX14 as a
trend-strength reference (ADX does not show direction); neither is an
additional buy filter.
The entry-day low is printed as the initial SL price. The scanner does not
place orders or automate scale-outs/trailing exits.
Each stock includes 1W, 1M, 3M, 6M, and 12M performance; periods without enough
history display `N/A`. Turnover uses up to 20 available trading sessions, so
newer or intermittently traded stocks use the sessions they actually have. The
report includes the number of sessions used, ATR14 for volatility, and ADX14
for trend strength (ADX does not show direction). These values are
informational. Telegram text is split by the
shared transport to stay below Telegram's message length limit. The
`QULLAMAGGIE_MIN_TURNOVER_CR` setting controls the default ₹10 crore liquidity
floor.

## Live Momentum BUY Rules

Every mandatory live Momentum BUY condition below must align:

| Condition | Live rule |
| --- | --- |
| Trend | Price above developing EMA21 after 21 completed sessions; earlier sessions are warm-up |
| Volume confirmation | At least one of RVOL > 1.30x, pocket pivot, first-30-minute surge, price up ≥4% from open, or daily volume >9M |
| Momentum | Price above yesterday's close |
| Breakout | Price above the previous-session reference with a 0.50% buffer |
| Swing strength | Any qualifying period in the table below after 63 completed sessions (the existing 3M/63-session reference); earlier sessions are warm-up |
| Near high | Within 15% of the 52-week high before 63 completed sessions; within 20% thereafter |
| Volatility | ATR14 >3.49% after 14 ATR inputs are available; earlier sessions are warm-up |
| Price | Strictly above ₹20 |
| Liquidity | Turnover strictly above ₹20 Cr |
| Opening range | Break at least one completed 3m, 5m, 15m, 30m, or 60m opening range |
| SL risk | Previous-day-low distance is >0% and ≤8% of entry price |

### Multi-period swing strength

The old 30% rise-from-52-week-low requirement has been removed. Current price is compared with the closing price from each standard trading-session period. **At least one** move must be strictly greater than its threshold:

| Period | Reference close | Required move |
| --- | ---: | ---: |
| 1 week | 5 sessions ago | >10% |
| 1 month | 21 sessions ago | >19% |
| 3 months | 63 sessions ago | >29% |
| 6 months | 126 sessions ago | >49% |
| 1 year | 252 sessions ago | >99% |
| 18 months | 378 sessions ago | >149% |
| 24 months | 504 sessions ago | >199% |

Only the existing two-year history request is used. A period qualifies only when its reference close is available; no three-year download is performed. Momentum swing strength is not enforced until 63 completed sessions.

The early-history rules are based on completed trading sessions, not IPO listing status. `IPO_LOOKBACK_MONTHS` (default 12) controls which recent listings are added to the universe; it does not grant signal exemptions. Without a listing date, recent-universe membership is unavailable, but the live signal warm-ups still use available history.

### Live alert format

Alerts show the data window behind ATR and turnover, so short-history stocks (IPOs) are easy to judge:

- `ATR Nd`: N = completed sessions used (max 13) + today's developing range. The value is still `(sum of TRs) / 14`, so N < 14 means fewer real ranges and an understated ATR.
- `Turnover Nd avg`: N = sessions in the turnover average (`turnover_period_days`, max 50, includes today).
- `Strength:` (Momentum BUY only) lists every swing-strength period that passed, with move and threshold (`swing_moves_matched` from `evaluate()`); before 63 completed sessions it shows warm-up progress.
- `Perf:` (EP only, informational; EP does not require swing strength) lists the move for every period with an available reference close (1W, 1M, 3M, 6M, 1Y, 18M, 24M); `✓` marks a move above its swing-strength threshold. With fewer than 5 completed sessions it shows `Perf: NA (N sessions)`.
- `Momentum Stock` (Momentum BUY and EP, after the sector line, informational; does not change BUY/EP rules): shown when price is above both live EMA10 and EMA21 **and** both EMAs are rising on completed bars (yesterday's EMA10 > the day before's, same for EMA21). Uses `ema10_prev`/`ema21_prev` from `build_state()`; needs at least 2 completed sessions. Exposed as `momentum_stock` in `evaluate()`.

```text
MOMENTUM BUY - ELECON
Sector: Specialty Industrial Machinery
Momentum Stock
Price Rs 110.00 | Prev Day Low SL Rs 104.50
Max Position 20.00%
Gap +0.00% | Move +10.00% from open | +10.00% from low
ATR 14d 29.35% | ADX14 31.7 | Turnover 50d avg Rs 25.4 Cr
52W HI -0.00% | 52W LO +57.14%
Strength: 1W +22.2% (>10%), 1M +25.0% (>19%), 3M +37.5% (>29%)
ORB close: 3m, 5m | RVOL 1.55x | Pocket Pivot
Market Context: Bull Market
NIFTY 500: Uptrending (above EMA10 and EMA20; both rising)
Stocks above 200 MA: 62.5% (Broader Bull; 37.5% below 200 MA) | as of 2026-10-19
```

```text
EPISODIC PIVOT BUY - ELECON
Sector: Specialty Industrial Machinery
Price Rs 110.00 | Gap +6.00%
Prev Day Low SL Rs 104.50
ATR 14d 29.35% | ADX14 31.7 | Turnover 50d avg Rs 25.4 Cr
Perf: 1W +22.2% ✓ | 1M +5.8% | 3M -8.3% | 6M +15.8% | 1Y +120.0% ✓ | 18M +83.3%
Market Context: Bear Market
NIFTY 500: Downtrending (below EMA10 and EMA20; both falling)
Stocks above 200 MA: 42.0% (Broader Bear; 58.0% below 200 MA) | as of 2026-10-19
```

```text
EPISODIC PIVOT BUY - KANOHAR
Sector: NA
Price Rs 110.00 | Gap +6.00%
Prev Day Low SL Rs 104.50
ATR 4d 7.27% | ADX14 N/A | Turnover 4d avg Rs 29.5 Cr
Perf: NA (3 sessions)
Market Context: NA
NIFTY 500: NA
Stocks above 200 MA: NA
```

### Previous-day-low risk and position size

Momentum BUY alerts are sent only when the previous-day-low stop is no more than 8% below entry:

```text
SL distance % = ((Buy Price − Previous Day Low) / Buy Price) × 100
Position Size % = min(25%, 1% / SL distance)
```

Examples: a 5% SL distance gives a 20% maximum position; a 4% distance reaches the 25% cap. The Telegram alert shows the previous-day-low SL and the calculated maximum position size. This filter does not apply to EP alerts.

The breakout reference is the lower of yesterday's high and close, with the 0.50% buffer. If yesterday's candle closed more than 4% below its open, only yesterday's high is used. `OPENING_RANGE_BREAKOUT_MODE="close"` requires a completed candle close above the opening-range high; `"spot"` triggers on the live price crossing it.

### Episodic Pivot BUY

An independent EP alert requires all five conditions below:

- The day's actual open must be at least `EP_MIN_GAP_PCT` above yesterday's close (default **4.0%**, configured in `config/settings.py`).
- After 21 completed sessions, current price must be above developing EMA21; earlier sessions are EMA warm-up.
- Price is strictly above ₹20.
- ATR is strictly above `EP_MIN_ATR_PCT` (default **3.0%**) after 14 ATR inputs are available; before then ATR is warm-up.
- Turnover/liquidity is above ₹20 Cr.

EP alerts do not require Momentum BUY volume confirmation, momentum, breakout, rally-strength, near-high, or opening-range conditions.

EP BUY and Momentum BUY remain independent: an EP alert never suppresses a qualifying Momentum alert, and Momentum does not require an earlier EP alert. Each is sent at most once per symbol per day within the process.

The monitor connects at 09:00 IST and records Upstox's pre-open indicative equilibrium price (IEP). An IEP at least `EP_MIN_GAP_PCT` above the previous close nominates a candidate; it is indicative, not a traded price or an alert. After 09:15, a fresh regular-session quote must confirm the actual opening gap, developing EMA21, price floor, EP ATR threshold, and turnover before EP BUY is sent. Stocks without a usable pre-open IEP can still be found by the completed one-minute candle refresh after the open. Provider, REST queue, or Telegram delays can postpone delivery.

The EP ATR threshold is separate from Momentum BUY's `MIN_ATR_PCT`: `EP_MIN_ATR_PCT=3.0`. EP enforces developing EMA21 after 21 completed sessions; before that it is warm-up. Price >₹20 and available-history turnover >₹20 Cr apply from day one. EP does not require Momentum volume confirmation, swing strength, near-high, ORB, or stop-distance conditions.

Yesterday's close and indicator baselines still exclude today's unfinished daily candle to avoid double-counting it. Today's candle is included separately through the intraday EP data.

### EP gap-radar opening-range BUY

This is a separate, lighter scan, not a replacement for EP BUY or Momentum BUY:

- **Radar membership:** the actual opening minute's open must be at least `EP_MIN_GAP_PCT` (default 4.0%) above the previous completed session's close. A full EP BUY is **not** required. The opening gap defines membership even if the stock fails EMA, ATR, liquidity, price-floor, or Momentum checks.
- **Ranges:** first **3, 5, 15, 30, and 60 minutes** from market open. All one-minute price candles within a range must be available and valid before its high is trusted.
- **ORB confirmation:** uses the same `OPENING_RANGE_BREAKOUT_MODE` in `config/settings.py` as Momentum. `"close"` (default) requires a completed candle close strictly above the opening-range high; `"spot"` requires the current live price strictly above that high once the range has formed. This is the existing close/spot choice, not a new yes/no setting. Touching or equalling the high does not qualify.
- **Minimal quality filters:** after 21 completed sessions, qualifying price must be above developing EMA21; earlier sessions are EMA warm-up. Price must always be strictly above ₹20 and pass the same turnover/liquidity threshold (>₹20 Cr), calculated over available history up to 50 sessions. Close mode uses the confirming candle's close and cumulative volume through that candle; spot mode uses live price and cumulative volume (completed-candle volume is the baseline if the tick omits it). It still does not require Momentum volume surge, breakout-reference, near-high, swing strength, ATR, or SL-distance checks.
- **Frequency:** once per stock per range per day within the process, up to five radar messages. Normal EP and Momentum messages remain independently eligible. The monitor continues its shared, at-most-once-per-minute candle refresh for radar stocks after an EP or Momentum alert until all five radar categories have alerted or monitoring ends.

Close mode retains the existing completed one-minute confirmation: for the 3-minute range (09:15–09:17), the earliest confirming candle completes at 09:19; for the 60-minute range it completes at 10:16. Spot mode can qualify after the respective range finishes (09:18 and 10:15), without waiting for a breakout candle to close. These follow range/candle durations, not an exact-time trigger; data/API/Telegram latency may delay delivery. A later monitor start reconstructs opening ranges; close mode can reconstruct qualifying candle breakouts, while spot mode checks the current quote, not historic wicks.

```text
EP RADAR ORB BUY - EXAMPLE | 3m
Sector: Refineries
Breakout Close Rs 110.00 | Opening Gap +4.60%
Opening 3m High Rs 105.00
ORB confirmation: close
ADX14 28.4
Prev Day Low SL Rs 102.00
```

The log types are `EP_ORB_3M`, `EP_ORB_5M`, `EP_ORB_15M`, `EP_ORB_30M`, and `EP_ORB_60M`. Alert price is the first qualifying completed candle's close in close mode or the first qualifying observed live price in spot mode; log time is when the monitor emits the alert. Messages show `ORB confirmation: close` with `Breakout Close`, or `ORB confirmation: spot` with `Spot Price` and quote time. Delayed/reconstructed alerts are not a claim that an order was executable at an earlier price.

The 30-minute range covers 09:15 through 09:44 IST. Spot mode can qualify once that range completes at 09:45; close mode can first qualify when the following one-minute candle completes at 09:46, subject to data availability and the unchanged quality filters.

The copy-paste Telegram trader rules sheet is saved in [docs/telegram-trader-rules.txt](docs/telegram-trader-rules.txt).

EP-radar regressions in `tests/test_ep_radar.py` cover both configured modes, strict crossings, completed ranges, live-price dispatch without a breakout close, quality filters, per-range duplicate suppression, and unchanged first-entry performance selection.

`IPO_LOOKBACK_MONTHS` (default 12) controls only which recent listings are added to the universe. Signal warm-ups apply to every stock by completed-session age: ATR gates after 14 inputs, EMA21 after 21 completed sessions, and Momentum swing strength plus the standard 20% near-high limit after 63 completed sessions. Before 63 sessions, Momentum uses a 15% near-high limit and skips swing strength. The 3M threshold uses the existing 63-session reference. Stocks without a previous daily candle cannot be evaluated against yesterday's close.

EMA10/EMA21 extension is shown in alerts but is not a blocking filter by default. Set `LIVE_BLOCK_EXTENDED=True` to require at most 10% above EMA10 and 20% above EMA21. Prior three-session average volume below the preceding 20-session average is informational only and never blocks a BUY. The combined market context is informational and never blocks alerts. For live BUY alerts, NIFTY 500 is Uptrending only when above both live EMA10 and EMA20 with both rising, Downtrending only when below both with both falling, and Chopping otherwise. TradingView's stocks-above-200-day-MA percentage is Broader Bull above 50% and Broader Bear at or below 50%; <=20% adds Oversold and >=80% adds Overbought. Matching bullish/bearish readings yield Bull/Bear Market, disagreement yields Mixed Market, and unavailable readings show NA with the other available value retained.

The close summary evaluates the same regime transitions for every tracked index and
for the overall multi-index market. It compares today's CLOSE with both the same
session's OPEN and the previous trading session's CLOSE. A move from `Bear` to
`Chop` or from `Chop` to `Bull` is labelled **improved**; a move from `Bull` to
`Chop` or from `Chop` to `Bear` is labelled **worsened**. Direct `Bear` to `Bull`
and `Bull` to `Bear` moves use the same improved/worsened direction. The close
regime snapshot is persisted in `artifacts/market_regimes.csv` so the next run
can report the day-over-day comparison. Unchanged or unavailable baselines are
shown as such and do not receive an improvement/worsening label.

Market-summary indexes are matched in the Upstox instrument master on either `trading_symbol` or `name` (normalized to uppercase alphanumerics), because some indexes differ between the two fields; for example Nifty 50 has `trading_symbol` `NIFTY` and `name` `Nifty 50`.

RVOL projects cumulative volume to a 375-minute session using elapsed session time and the preceding 20-session average. Turnover uses actual cumulative volume, not projected volume. Live EMA and ATR incorporate the developing daily candle, so they may change before the close.

There is no market-cap lookup or market-cap rejection in the active signal path. The unused external market-cap helper has been removed. Missing/incomplete opening candles cannot establish an ORB; these requests are retried at most once per minute per stock until all five ranges are available. The first eligible alert can be delayed by provider latency, queues, or rate limits. Starting after the open still reconstructs the full opening ranges from candles, rather than approximating them from observed ticks.

Run the offline regression suite with `python -m unittest tests.test_live_engine -v`. It does not contact Telegram or Upstox. Fixtures cover close-mode ORB, 50-day turnover > 20 Cr, RVOL from `rvol_prev19_volume`, swing-move strength, and the configurable EP gap and completed-opening-candle gate. The EP monitor regression covers a pre-open start, incomplete WebSocket OHLC/volume, and once-per-day delivery from completed candle data. Live monitor tests write transient logs under temporary directories. Real-time delivery additionally requires valid Upstox and Telegram credentials and a running monitor each trading day.

To diagnose Upstox index symbols and EMA history, run `UPSTOX_ACCESS_TOKEN=... python -m tests.test_upstox_indices`. It lists every available `NSE_INDEX` instrument, checks the six market-summary indexes, and prints EMA10/EMA21 values. Add `--all-indexes` to calculate EMAs for every available Upstox NSE index.

## Outputs And Alerts

The live monitor sends Momentum BUY and Episodic Pivot BUY messages at most once per category and symbol per trading day within that process, plus up to five independent EP gap-radar ORB messages per symbol. Restart the monitor each trading day; it exits at 15:20 IST. There is no database or file-backed state to suppress repeats across separate runs on the same day.

Telegram delivery uses the Telegram Bot API `sendMessage` endpoint. A non-success response or request exception is printed and processing continues. Missing Telegram credentials cause the message to be printed locally.

Every stock trade alert, including Momentum BUY, EP BUY, EP radar ORB, and Qullamagie BUY, prints ADX14 as informational trend-strength context. Short histories display `N/A`. ADX does not indicate trend direction and is not an extra entry filter. Stock Telegram trade alerts include an `Open TradingView Chart` inline button. The button uses the cross-platform HTTPS URL `https://www.tradingview.com/chart/?symbol=NSE%3ASYMBOL`, which opens the chart in the TradingView app when the device handles the link there, or in the browser otherwise. The exchange-qualified symbol avoids ambiguity for NSE stocks. Stock alerts are text-only by design (no rendered chart image) to keep the live monitor lightweight; the button gives one-click access to the full chart. Chart images are rendered only for the market breadth alerts.

### Sector tags and daily sector counts

Momentum BUY, EP BUY, and EP-radar BUY messages include `Sector: ...`. The shared lookup in `scanner/sector.py` uses Upstox's [Get Company Profile API](https://upstox.com/developer/api-documentation/get-company-profile/): `GET /v2/fundamentals/{isin}/profile`, reading **`data.sector`** (for example, `Refineries`). The normalized ticker is matched exactly against normal NSE equities in Upstox's instrument master to obtain the stock's `isin`. No IPO lookup or industry field is used. Sector is informational and does not change signal eligibility, stop-loss rules, or position sizing.

The first lookup after an alert qualifies loads the Upstox instrument master and caches its symbol-to-ISIN mapping. Each qualifying stock's company profile is fetched through the existing Upstox authentication, rate limiter, timeout, and retry helper. Per-symbol sector results (including `NA`) are cached per process, so a stock triggering both Momentum and EP does not repeat its profile request. These lookups can add provider/network latency to delivery.

Missing ISINs, absent/invalid `data.sector`, API failures, and instrument-master failures are logged and displayed as **`NA`**, without blocking the alert. Missing sectors are grouped under `NA` in daily counts and shown as `NA` in swing reports. The supplied Upstox sector label is used as returned; this does not guarantee profile coverage for every stock. There is no secondary provider, new credential, or workflow change.

The live alert CSV appends a `sector` column so downstream reports preserve the classification recorded at entry. The end-of-day report displays sector beside each stock and, after stock performances, lists total alerts, Momentum BUY count, EP count, distinct stock count, and EP radar ORB count per sector. Counts include all today's logged signal events, even when price/performance data is missing. A stock can contribute an EP, a Momentum BUY, and up to five radar ORB events, but remains one distinct stock within its sector; these are not counts of winning trades.

### Signal-frequency context

Every live EP, Momentum, and EP-radar BUY message appends two counts, for example `Intraday Alert Count: 3 today | Daily Alert Count: 2 of last 7 trading days`. Intraday count includes every alert event for the stock today; each EP, Momentum, and radar timeframe counts separately and resets on the next IST date. Daily Alert Count counts distinct trading sessions with one or more alerts among the latest seven sessions, so multiple same-day alerts increase only the intraday count. Session dates come from completed NIFTY 500 daily candles and persist in `artifacts/trading_sessions.csv`. If unavailable, Daily Alert Count is `NA`; swing exit notifications are not included.

`scanner/signal_history.py` maintains `artifacts/signal_history.csv` separately from the first-entry trade history. The live workflow commits this history and `artifacts/trading_sessions.csv` alongside market breadth even when the scanner times out, provided the save step completes successfully. Later runs on that branch load them before counting; restarting still does not suppress an otherwise eligible repeat. Counts describe recorded signal events, not independently verified Telegram deliveries or a statistical increase in win probability.

History starts when this feature is deployed; older first-entry swing rows cannot reconstruct all earlier signals. Missing pre-feature events are not invented. Counts can be incomplete if historical files were unavailable, a run was cancelled before persistence, or a history push failed. Swing CSV/Excel show `Intraday Alert Count` and `Daily Alert Count (7 Trading Days)` for the first-entry trade, recalculated from persisted events and session dates. Legacy rows preserve a known entry-day event count; their old calendar-based rolling count is not converted and appears as `NA`. Loading today's artifact for reporting deduplicates events already present in the signal history.

### First-alert trade selection

Daily and swing performance use **one entry per stock per IST trading date**, selected by the earliest recorded alert timestamp, regardless of whether it is EP, Momentum BUY, or EP radar ORB. The first alert's price, time, type, previous-day-low SL, and market context remain the entry inputs. Later signals are confirmations, not new trades or replacement entry prices. The full `artifacts/live_alerts.csv` retains every event, and sector counts still count every event. `artifacts/performance.csv` and the swing CSV/Excel contain only the first-entry trade. Sector counts can therefore exceed the number of evaluated trades.

The shared selector `scanner/alert_history.py` sorts by timestamp, not file order or lowest price, and keeps input order for exactly tied timestamps. Naive legacy timestamps are interpreted as IST. Old date-only logs cannot establish intraday order and use the date at midnight; invalid timestamps are logged and retained for data-status reporting rather than silently discarded. Swing reruns also collapse duplicate same-stock/day rows already in the persistent CSV. Later signals survive in the source live-alert artifact, not as separate swing trades; entries on different dates remain separate trades.

`artifacts/performance.csv` appends `sector` and `alert_type` columns; swing CSV/Excel use `Sector`. Older logs without sector remain readable and are backfilled via the shared Upstox lookup. Legacy `industry`/`Industry` fields are not reinterpreted as sector; these rows fetch the company-profile sector instead. Existing recorded sector labels are preserved; unavailable labels (including legacy `Unavailable` values) may be retried by a later reporting process. Backfilled labels reflect the provider's current classification, not a reconstructed historical classification. Sector examples in this README are illustrative.

Offline regressions in `tests/test_sector.py` cover ISIN resolution, the exact company-profile URL, `data.sector` parsing, caching, missing/invalid fields, request failures, legacy CSV compatibility, daily counts, and Excel sector export. `tests/test_alerts.py` covers message splitting; live-monitor tests mock the sector lookup so they remain offline. Run the suite with the virtual-environment command in the quick reference. These tests use mocked Upstox/Telegram calls, not live credentials.

The offline suite is run with `.\.venv\Scripts\python.exe -m unittest tests.test_rate_limits tests.test_signal_history tests.test_ep_radar tests.test_live_engine tests.test_sector tests.test_alerts tests.test_universe -v`. It covers REST quota/retry behavior, alert logic, IPO listing-date window boundaries, Telegram formatting, rolling signal counts, persistence/reload, IST boundaries, first-entry selection, and swing workbook output. Existing pandas/NumPy deprecation warnings remain; live API availability and actual Telegram delivery are not exercised by these tests.

Telegram delivery (`_post()` in `scanner/alerts.py`) paces messages per chat (1.1 s for private chats, 3.1 s for group chats whose ID starts with `-`) and across the process at no more than 25 sends/s. It honors the full HTTP 429 `retry_after`, and retries network/5xx errors up to 3 attempts, logging exhausted delivery explicitly. Text, photos and documents share that path; document retries reuse the complete file bytes, not a consumed file handle. The Bot API limits are approximately 1 msg/s per chat, 20 msgs/min per group and 30 msgs/s per bot; pacing does not coordinate separate processes using the same bot.

Text is split losslessly into parts of at most **3,900 UTF-16 units**, below Telegram's 4,096 text limit, including emoji and the new signal-frequency line. The chart button stays on the first text part. Photo and document captions are checked against **1,024 UTF-16 units**; longer captions are sent as separate safely split text rather than rejected or truncated. Normal BUY alerts do not need shortening. Large summaries and unusually long sector labels automatically split. File size, credentials, connectivity and provider-side failures can still prevent delivery.

### TradingView Market Breadth Alerts

Sent right after the open market summary (20 minutes after 09:15 IST) by `send_breadth_alerts()` in `scanner/breadth.py`. One fetch of `https://www.tradingview.com/markets/india/#stocks` is parsed from the server-rendered HTML via `data-qa-id` anchors (`market-breadth-advance-decline`, `market-breadth-highs-lows`, `market-breadth-above-ma`). Three separate Telegram messages are sent, in this order, each as a dark TradingView-style PNG chart (matplotlib, `send_photo()` in `scanner/alerts.py`) with the text as caption. Captions over 1024 chars are sent as a follow-up text; if a chart fails to render or a section fails to parse, the text is sent alone.

1. **Advancing & declining** (`parse_advance_decline()`): advancing/declining counts and %, net advances, A/D ratio, up/down volume. Chart: green/red split bar plus stat tiles. Read: A/D ratio > 1 `advancers lead`, < 1 `decliners lead`.
2. **New highs & lows** (`parse_highs_lows()`): highs, lows, and net for 1W/1M/3M/1Y. TradingView shows no numeric labels here, so counts are rebuilt from bar heights: `height% / 50 * max(count-axis label)`. Chart: diverging bars (highs up, lows down) with orange net-highs markers. Read uses the longest period (1Y).
3. **Above moving averages** (`parse_moving_averages()`, exact `aria-valuenow`): % of stocks above 20/50/200-day MA. Chart: progress bars with 20/50/80 guide lines, plus a history line chart with oversold/overbought bands once two sessions are stored.

MA judgement rules (`breadth_judgement()`):

| Indicator | Condition | Judgement |
| --- | --- | --- |
| 200-day MA | > 50% | broader bull market |
| 200-day MA | <= 50% | broader bear market |
| 50-day MA and 200-day MA | <= 20% | highly oversold, bounce may come soon |
| 50-day MA and 200-day MA | >= 80% | highly overbought, correction may come soon |

History and trend (`update_breadth_history()`, `breadth_trend()`): only MA breadth is stored. Each run upserts today's row (`date`, `20-day MA`, `50-day MA`, `200-day MA`) into `artifacts/market_breadth.csv`, skips days where all three values failed to fetch, and prunes rows older than 61 days. Trend compares the last seven stored trading sessions per MA; changes of at least 3 percentage points are `going up` or `going down`, otherwise `flat`. Before two sessions are stored it reports trend unavailable and the available-session count; from 2/7 through 6/7 it labels the trend provisional. A full seven-session trend appears after seven successful trading-day records. Thus tomorrow's run can show a provisional 2/7 trend, not a full seven-session trend. Tunables: `BREADTH_HISTORY_DAYS`, `BREADTH_TREND_SESSIONS`, `BREADTH_FLAT_POINTS`.

Text formats (each is the caption of its chart image):

```
📈 MARKET BREADTH - ADVANCING & DECLINING
Advancing: 2.65K (49%)
Declining: 2.8K (51%)
Net advances: -149
A/D ratio: 0.95
Up / down volume: 4.2B / 1.8B

Read: decliners lead
Source: https://www.tradingview.com/markets/india/#stocks
```

```
🆕 MARKET BREADTH - NEW HIGHS & LOWS
1W: Highs 1530 | Lows 1726 | Net -196
1M: Highs 550 | Lows 816 | Net -266
3M: Highs 295 | Lows 470 | Net -175
1Y: Highs 187 | Lows 220 | Net -33

Read (1Y): more new lows than highs
Source: https://www.tradingview.com/markets/india/#stocks
```

```
📊 MARKET BREADTH - ABOVE MOVING AVERAGES
Stocks trading above moving average:
20-day MA: 36%
50-day MA: 32%
200-day MA: 36%

Judgement:
200-day MA: broader bear market

Trend (last 7/7 trading sessions):
20-day MA: 60 > 55 > 50 > 45 > 40 > 38 > 36 (-24 pts, going down)
50-day MA: 48 > 45 > 42 > 39 > 36 > 34 > 32 (-16 pts, going down)
200-day MA: 40 > 39 > 38 > 37 > 37 > 36 > 36 (-4 pts, going down)
Source: https://www.tradingview.com/markets/india/#stocks
```

Missing MA values show as `NA`, followed by `Breadth data fetched: X/3` and any fetch error before the source line. Unparsed A/D or highs/lows sections show `Data unavailable`.

## Swing Performance

The live monitor records every Momentum BUY, Episodic Pivot BUY, and EP radar ORB signal with ticker, buy price, previous-day-low SL, entry market context, alert type, date, time, and sector in `artifacts/live_alerts.csv`. Momentum BUY alerts are sent only when the previous-day-low distance is positive and no more than 8% below the buy price. Their maximum portfolio allocation for 1% portfolio risk is `min(25%, 1% / SL distance)`. The position-size filter does not apply to EP or EP radar ORB alerts. The `jobs/swing_performance.py` job merges the current day's alerts with the committed history in `artifacts/swing_performance.csv`, keeps the earliest alert per stock per IST date, and recalculates those first-entry trades.

The report stores the full NIFTY 500 and 200-day breadth context at entry and uses the previous trading day's low as the initial SL. Only a combined Bull Market entry gets the +15% / 20% profit booking rule; Bear, Choppy, Mixed, NA, and unknown contexts use +10% / 30%. The remaining quantity trails at the higher of breakeven and the 10 EMA on daily closing basis. A 10 EMA close break sells 50% of the remaining quantity; a 20 EMA close break or a post-trigger breakeven close break exits the remainder. `Latest Close` is the latest daily close on the `Performance As Of Date`; all SL checks are closing-basis checks. `Performance %` is computed from entry to latest close, with weighted realized and remaining-position return after partial exits. Status values are `Trade open`, `Partial exit`, and `Full exit`. EMA and SL checks use daily bars, so this is a daily-bar retrospective report rather than tick-level execution accounting.

The latest CSV remains committed under `artifacts/swing_performance.csv` as the persistent calculation source. Each run also creates a formatted `artifacts/swing_performance.xlsx` workbook with an overall dashboard, ISO-week sections, merged centered week titles, weekly numbering, repeated headers/descriptions, status colors, and performance formatting. CSV and workbook rows include `Sector`, `Intraday Alert Count`, and `Daily Alert Count (7 Trading Days)`. Intraday counts preserve all same-day alert events; daily counts count distinct alerted trading sessions. Legacy calendar-based totals are not converted into trading-day values and show `NA` until valid session history is available. The visible workbook hides the internal Alert ID and shows a simple number restarting within each week; the CSV retains Alert ID for persistence and event tracking. When a Partial exit or Full exit is newly recorded with today's action date, the swing workflow sends a Telegram exit alert including sector. The existing Telegram sender splits long messages automatically. The workbook is uploaded as the `swing-performance-latest` GitHub Actions artifact and sent to Telegram as a document. The swing workflow runs automatically after `NSE Live Alert Performance` completes successfully and can also be started manually.

For a shareable web-format overview, open [`docs/stock-pattern-lab.html`](./docs/stock-pattern-lab.html) in a browser or publish it with any static web host.

The Excel Dashboard also groups trades by **entry-time Bull Market, Bear Market, Choppy Market, Mixed Market, and NA**, with an **Unknown** group for legacy/unrecognized context. Each group shows total trades, open trades, partial exits, full exits, closed wins/losses/breakeven, closed-trade win rate, all-trade mean performance, data/other-status count, and the number of full exits with usable returns. Only numeric returns on **Full exit** rows enter win rate (breakeven remains in its denominator); open and partial trades cannot become closed wins. Mean performance includes valid open/partial returns and is an unweighted trade average, not compounded portfolio P&L. Existing overall metrics and the separate `Sector` detail column remain unchanged.

## Configuration

Environment variables read in `config/settings.py`:

| Variable | Required for | Default |
| --- | --- | --- |
| `UPSTOX_ACCESS_TOKEN` | Fetching Upstox data and connecting the live feed | Empty; Upstox requests fail without it |
| `TELEGRAM_BOT_TOKEN` | Sending Telegram alerts | Empty; alerts print locally if not configured |
| `TELEGRAM_CHAT_ID` | Selecting Telegram recipient(s) | Empty; alerts print locally if not configured |

`UPSTOX_MAX_WORKERS` is a Python constant used by live historical-data preparation (default eight), not an environment variable.

The live scanner thresholds are Python constants in `config/settings.py`, not environment variables. They include `MIN_PRICE=20`, `MIN_TURNOVER_CR=20`, `MAX_FROM_52W_HIGH=20`, `EARLY_HISTORY_MAX_FROM_52W_HIGH=15`, `MIN_ATR_PCT=3.49`, `EP_MIN_ATR_PCT=3.0`, `ATR_REQUIRED_SESSIONS=14`, `EMA21_REQUIRED_SESSIONS=21`, `MOMENTUM_STRENGTH_START_SESSIONS=63`, `IPO_LOOKBACK_MONTHS=12` for universe membership only, `MIN_RVOL=1.30`, `BREAKOUT_BUFFER_PCT=0.50`, `EP_MIN_GAP_PCT=4.0`, and `DARK_RED_CANDLE_DROP_PCT=4.0`.

## Automation

There are five GitHub Actions workflows. The live alert, live performance, and swing performance workflows form the alert-to-report lifecycle for equity alerts; commodity modules remain available separately for later testing. The remaining workflows are manual `workflow_dispatch` jobs:

| Workflow | Schedule | Action |
| --- | --- | --- |
| `.github/workflows/live-alerts.yml` | Manual only | Runs `jobs.live_monitor` for stock alerts. It uploads the stock alert log and structured CSVs, then commits market breadth and signal history. The commodity monitor is currently disabled to preserve the shared Upstox API budget. The job has the GitHub six-hour limit. |
| `.github/workflows/live-performance.yml` | After successful live alerts and manual | Downloads the exact triggering live-alert artifact, runs equity and commodity performance evaluators, and uploads combined CSV/Excel output plus separate stock and commodity files for 30 days. Commodity SL hits are recorded from later 30-minute candle extremes. |
| `.github/workflows/swing-performance.yml` | After successful live performance and manual | Downloads the alert input, runs `jobs.swing_performance`, recalculates all persistent swing rows until exit or report date, commits `artifacts/swing_performance.csv`, uploads the formatted Excel workbook for 90 days, and sends it to Telegram. |
| `.github/workflows/test-ipo-universe.yml` | Manual only | Checks out the selected branch, installs dependencies, and prints IPO symbols with listing dates inside the configured rolling `IPO_LOOKBACK_MONTHS` window. |
| `.github/workflows/test-telegram.yml` | Manual only | Runs the fixed Telegram connectivity message. |

The live alert workflow produces the log consumed by daily performance; successful daily performance triggers swing performance. Committed swing, signal-history and market-breadth CSVs provide persistence between runs.

GitHub-hosted jobs are hard-killed at 6 hours. The live workflow starts both monitors under the same approximately six-hour deadline; dispatching again is required for another session because the workflow remains manual. Run `NSE Live Alert Performance` after the live artifact is available; it uses the latest `live-alerts` artifact and produces both asset classes' performance outputs. Swing performance then follows its successful completion.

### Main-branch checklist

Before enabling this reference branch in the main branch:

1. Add repository or organization Actions secrets named `UPSTOX_ACCESS_TOKEN`, `TELEGRAM_BOT_TOKEN`, and `TELEGRAM_CHAT_ID`. The chat ID may be comma-separated for multiple recipients.
2. Ensure Actions are enabled and the repository permits artifact read/write. `live-performance.yml` already declares `contents: read` and `actions: read` and uses the built-in `GITHUB_TOKEN` through `GH_TOKEN`. `live-alerts.yml` declares `contents: write` to push `artifacts/market_breadth.csv`; branch protection must allow `github-actions[bot]` to push, otherwise only that commit step fails.
3. Ensure the IPO-universe workflow's selected ref is the intended branch before dispatching it.
4. Keep the workflow's Python 3.12 and install from the checked-in `requirements.txt`.
5. Treat the manually started live job as a long-running external-data job: Upstox access, Nifty/NSE source access, TradingView (`tradingview.com/markets/india`) access, and Telegram access must be available from GitHub-hosted runners. The scanner connects at 09:00 IST, so dispatch early enough for setup; its 358-minute deadline starts at workflow dispatch.
6. Run the offline suite with the `tests.*` module names in the quick reference after merging. The Telegram and IPO workflows are integration/smoke checks.

## Repository Map

| File | Responsibility |
| --- | --- |
| `jobs/live_monitor.py` | WebSocket lifecycle, feed parsing, BUY alert dispatch, and market summary |
| `jobs/performance.py` | Daily alert performance report and next-session conclusion |
| `jobs/commodity_performance.py` | Commodity 30-minute return and SL-hit evaluation |
| `jobs/performance_bundle.py` | Combined stock/commodity CSV and Excel artifact builder |
| `tests/test_live_engine.py` | Offline Momentum, EP, market-context, and live dispatch tests |
| `tests/test_pullback.py` | Offline pullback EMA, momentum, price, proximity, ATR, and trigger tests |
| `scanner/breadth.py` | TradingView breadth scraping, three chart+text alerts, MA history/trend |
| `scanner/universe.py` | Nifty constituent and NSE IPO universe construction |
| `scanner/upstox.py` | Instrument lookup, historical requests, rate limiting, and data conversion |
| `tests/test_rate_limits.py` | Offline simulated REST quotas, retry cooldowns, and IPO request routing |
| `scanner/indicators.py` | EMA and ATR calculations |
| `scanner/live_engine.py` | Completed-bar state and per-tick signal evaluation |
| `scanner/signal_history.py` | Persistent live signal events and per-stock today/rolling-seven-day counts |
| `scanner/live_data.py` | Live market-cap lookup, Smallcap 250 instrument lookup, and intraday candle requests |
| `scanner/pullback_engine.py` | Daily Stage 2 filter, hourly support/anchored VWAP context, and local 5m/15m pullback triggers |
| `jobs/swing_performance.py` | Persistent alert performance calculation until exit |
| `artifacts/` | Scanner outputs and reports plus versioned swing-performance, signal-event, and market-breadth history |
| `tests/` | Offline unit tests and manual Upstox/Telegram smoke checks |
| `docs/stock-pattern-lab.html` | Standalone shareable web-format overview |
| `docs/telegram-trader-rules.txt` | Copy-paste Telegram rules, signal counts, and report interpretation |
| `scanner/alerts.py` | Telegram dispatch and shared alert utilities |
| `config/settings.py` | Credentials and scanner thresholds |
| `commodity/commodity_settings.py` | Commodity EMA, tolerance, rollover, session and polling settings |
| `commodity/` | MCX contract selection, data access, signal logic and Telegram alerts |
| `tests/test_telegram.py` | Manual Telegram connectivity check |
| `.github/workflows/` | Scheduled/manual GitHub Actions jobs |

## Current Limitations And Checks Before Replacing Components

- There is no persistent lifecycle state, position tracking, cooldown, defense/exit logic, broker order placement, or backtest. Live momentum behavior has an offline regression suite.
- Live alerts are marked sent before Telegram delivery; the unchanged Telegram transport logs delivery failures but does not retry them for that symbol during the same process.
- External data formats and availability are assumed by the code. Universe loading, instrument master retrieval, benchmark lookup, and history downloads can fail when those services, schemas, credentials, or network access change.
- Live monitoring stops its evaluation loop at 15:20 IST. It has WebSocket auto-reconnect enabled, but does not persist alerts or scanner state after process exit.

Use these behaviors as the baseline when changing or replacing a module: live alerting, daily performance, and swing performance are separate workflow stages connected by artifacts and persistent CSV history.

## Commodity futures workflow

Commodity monitoring is implemented separately under [commodity/](commodity/),
so it does not change the equity scanner rules. The live-alert workflow starts
both monitors together.

The commodity universe is `GOLDTEN`, `SILVERMIC`, `CRUDEOILM`, and
`NATGASMINI`. The resolver selects the nearest active MCX futures contract and
rolls to the next expiry when the front contract has 15 days or fewer left.
Every alert includes the active contract and expiry.

Commodity rules:

- Daily context uses EMA10 and EMA20 on completed daily candles.
- A daily crossover alert is sent when EMA10 crosses EMA20 and the daily close
  is on the matching side of both averages.
- Intraday entries use completed 30-minute candles and require daily context
  alignment.
- Long entries may undercut/touch the EMA zone and close back above it.
- Short entries are the inverse rejection below the EMA zone.
- The initial EMA-zone tolerance is 0.25%, configurable in
  [commodity/commodity_settings.py](commodity/commodity_settings.py).
- Long alerts use the entry-day low as SL; short alerts use the entry-day high.
- Alerts show the absolute `SL` price and percentage distance. No automatic
  order, position sizing, or target is used.
- The session is 09:00–23:45 IST. Commodity polling is intentionally slower
  because stock and commodity processes share the same Upstox account quota.

Technical strategy layer:

- Trend continuation uses the existing EMA10/EMA20 pullback setup.
- Directional breakouts use the prior 20 completed 30-minute candles and an
  ADX filter. Starting ADX thresholds are GOLDTEN 22, SILVERMIC 25, CRUDEOILM
  25, and NATGASMINI 28; these are configurable starting values, not a claim
  that any threshold is universally optimal.
- Breakouts require volume to be at least 1.20 times the prior 20-candle
  average. When Upstox supplies usable open interest, rising OI is also
  required; if OI is unavailable, the breakout is not rejected solely for that
  missing field.
- Mean reversion is enabled only when daily context is neutral and ADX is at
  or below the configured commodity threshold. It requires a 1.5 ATR extension
  beyond EMA20/Bollinger extremes followed by a reversal candle.
- There is intentionally no news-event dependency and no time-of-day filter in
  this version. Strategy names are recorded as `EMA_PULLBACK`,
  `VOLATILITY_BREAKOUT`, or `MEAN_REVERSION` in the alert CSV and performance
  output.

The standalone runner is:

```bash
python -m jobs.commodity_monitor
```

### Commodity architecture

The commodity implementation is deliberately isolated from the existing stock
scanner. Its flow is:

```text
Upstox instrument master
        ↓
commodity/contracts.py
  MCX futures filtering + 15-day rollover selection
        ↓
commodity/upstox.py
  daily candles + 30-minute history/current candles + quotes
        ↓
commodity/indicators.py
  EMA10/EMA20 context, crossover, retest and SL calculations
        ↓
commodity/monitor.py
  session gate, daily refresh, 30-minute polling, deduplication
        ↓
commodity/alerts.py
  Telegram text + MCX TradingView button + commodity_alerts.csv
```

Responsibilities by module:

- [commodity/commodity_settings.py](commodity/commodity_settings.py): owns
  commodity symbols, EMA periods, 0.25% retest tolerance, ADX thresholds,
  breakout/mean-reversion parameters, rollover threshold, 09:00–23:45 IST
  session, lookback windows, and the conservative four-minute poll interval.
- [commodity/contracts.py](commodity/contracts.py): filters MCX futures,
  removes expired contracts, sorts by expiry, and selects the front contract
  unless it has 15 or fewer days remaining.
- [commodity/upstox.py](commodity/upstox.py): wraps the Upstox instrument,
  historical candle, intraday candle, and quote endpoints. Four months of
  30-minute history is split into sub-quarter requests to respect the V3 API
  limit. Candle volume and OI are preserved for participation confirmation.
- [commodity/indicators.py](commodity/indicators.py): contains pure pandas
  calculations. Daily context requires close/EMA10/EMA20 alignment and detects
  EMA crossovers. Intraday context evaluates EMA pullback, ADX/volume/OI
  breakout, and neutral-regime mean reversion. `stop_loss()` uses the entry-day
  low for long and high for short.
- [commodity/monitor.py](commodity/monitor.py): refreshes the active contract
  and completed daily context, checks for rollover, polls current 30-minute
  candles, and ensures one alert per symbol/candle.
- [commodity/alerts.py](commodity/alerts.py): formats daily and 30-minute
  long/short messages, records the structured alert row, and delegates delivery
  to the existing Telegram transport without changing stock alert behavior.

Job entry points:

- [jobs/commodity_monitor.py](jobs/commodity_monitor.py) initializes the
  commodity CSV, loads daily context, and runs the monitor loop.
- [jobs/commodity_performance.py](jobs/commodity_performance.py) reads
  commodity alert rows, fetches later 30-minute candles, marks `SL HIT` when a
  later candle reaches the stop, and sends the commodity performance summary.
- [jobs/performance_bundle.py](jobs/performance_bundle.py) combines the stock
  performance CSV and commodity performance CSV into one CSV with
  `asset_class`, and one Excel workbook with separate stock, commodity,
  raw-alert, and combined sheets.

The live-alert workflow currently starts only the equity monitor;
[jobs/commodity_monitor.py](jobs/commodity_monitor.py) remains available for
manual testing but is disabled in [live-alerts.yml](.github/workflows/live-alerts.yml)
to preserve the shared Upstox API budget. The performance workflow can still
read older commodity artifacts, but a new stock-only live run produces no
commodity alert rows. No commodity module places orders or changes the equity
scanner's universe, indicators, alerts, or performance rules.

### Commodity Telegram alerts

Daily alerts are labelled `COMMODITY DAILY CONTEXT - LONG` or `SHORT` and show
the contract, expiry, close, EMA10, EMA20, daily trend, and SL. Intraday alerts
are labelled `COMMODITY 30M LONG ALERT` or `SHORT` and show entry, EMA values,
daily context, SL, SL percentage, and candle time. Each message receives an
MCX TradingView chart button. The button uses the continuous underlying symbol
rather than the expiring futures contract—for example, `SILVERMIC FUT 30 NOV
26` opens `MCX:SILVERMIC`.

### Combined performance artifacts

The live performance workflow evaluates both asset classes. Commodity
performance checks later 30-minute candle lows/highs against the recorded SL.
If the level is reached, the result is recorded as `SL HIT`, with hit time,
SL price, and direction-aware return. Otherwise the row remains `OPEN` and is
marked to the latest available price.

The uploaded performance artifact contains:

- `performance.xlsx` with `Stock Performance`, `Commodity Performance`,
  `Commodity Alerts`, and `Combined` sheets.
- `performance.csv` with an `asset_class` column separating stock and
  commodity rows.
- `stock_performance.csv`, `commodity_performance.csv`, and
  `commodity_alerts.csv` as separate supporting files.

The live alert workflow remains manually dispatched and is limited to roughly
six hours by GitHub Actions. The performance workflow remains a separate
manual/connected step after the live artifact is available.
