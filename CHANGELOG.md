# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## [Unreleased]

- Docs: new project site at https://mattbusel.github.io/fin-primitives/ ("One RSI. Everywhere."), with install box, linked proof numbers and structured data; new social preview card.
## [4.0.4] - 2026-12-14

Python package only (the Rust crate is unchanged).

### Added
- `fin_primitives.pro`: `Client.optimize` (HRP, risk parity, minimum variance, maximum Sharpe),
  `benchmark` and `monte_carlo` on `backtest`, `oos_fraction` and `walk_forward` on `sweep`, and
  `Client.run_csv` for any stored run.

## [4.0.3] - 2026-12-14

Python package only (the Rust crate is unchanged).

### Added
- `fin_primitives.pro`: an optional client for fin-primitives Pro (https://fin.tensorust.com),
  hosted compute on your own data with the same indicators: universe backtests, parameter
  sweeps with probabilistic and deflated Sharpe ratios, portfolio VaR/CVaR (historical,
  parametric, Cornish-Fisher, component) and factor betas, signal monitors with webhook alerts,
  and run history. Pass a dict of DataFrames, a long DataFrame, CSV text or an https URL you
  control; no market data is sold or bundled. Standard library only, imported only when you
  use it; needs `FIN_PRIMITIVES_PRO_KEY` (free and paid plans at https://fin.tensorust.com/#pricing).
  Nothing else in the package changes.

## [4.0.2] - 2026-12-12

### Security
- Python bindings: an oversized integer parameter no longer aborts the interpreter. Indicator
  constructors pre-allocate buffers sized by their periods, so a period such as `2**40` made the
  allocation fail and Rust aborted the whole Python process ("memory allocation of N bytes
  failed"), which no `try`/`except` can catch; with one integer parameter at `2**40`, 553 of 743
  indicators did this, including `sma`, `atr` and `PySMA`. Near `2**63` the same path raised
  pyo3's `PanicException` ("capacity overflow"), a `BaseException` that `except Exception`
  misses. Period, window and count parameters are now capped at `2**24` (`MAX_INT_PARAM`) and
  raise `ValueError` above it; `u32` scale factors (percentage thresholds, `annualization`) only
  have to fit in `u32`.
- Python bindings: accepted but extreme inputs (a bar of 1e18 after one of 1e-18, or 0 then 1e20)
  overflowed exact decimal arithmetic in 57 indicators and surfaced as `PanicException`. Indicator
  updates now run under `catch_unwind` and raise `ValueError("row i: ...")` like any other bad row.

### Changed
- SECURITY.md: the supported line is 4.0.x.
- Cargo.lock: serde_json 1.0.151 -> 1.0.157 (dev-dependency; RUSTSEC-2026-0649, -0650, -0659).
- Dependabot (cargo, pip, github-actions) and a CodeQL workflow (rust, python, actions).

## [4.0.1] - 2026-11-20 (Rust crate)

### Changed
- README answers why it exists, why this instead of TA-Lib or pandas-ta (pandas-ta on PyPI is 0.4.x betas only, Python 3.12+, numba==0.61.2 pinned), why today, who it is for and the trade-offs. No code change; the Python wheel stays at 4.0.0.

## [4.0.0] - 2026-11-19

### Why this is a major version
One RSI, one ATR. Up to 3.9, `Atr::new` (and so `fin_primitives.atr()`, `Indicator("atr")`,
`Atrp` and `Natr`) was a simple moving average of the true range, while `Atr::wilder`,
`fin_primitives.fast.atr`, `df.fp.atr` and `fin_primitives.ta.atr` were Wilder's ATR. The
same crate gave two ATRs. On the indicator-diff standard series the simple average is 0.13
(5.4 %) above Wilder's on the last bar and never converges to it, so a stop or a position
size taken from it is a different number from the one TA-Lib, pandas-ta and every charting
platform show. We had the bug we test other projects for, so we fixed it, and since it
changes values it is a major version.

### Changed (breaking)
- `Atr::new` is Wilder's ATR (TA-Lib's `ATR`): the mean true range of bars 1..n seeds it,
  then `atr = (prev * (n - 1) + tr) / n`. Equal to TA-Lib `ATR` to 8.4e-15 on the 100,000
  bar comparison data. `Atr::new_f64` / `AtrF64::new` follow.
- `Natr` and `Atrp` use it: both equal TA-Lib `NATR` to 6.4e-15 (they were
  `SMA(TRANGE) / close * 100`).
- Python: `fin_primitives.atr()`, `Indicator("atr")`, `Indicator("natr")` and
  `Indicator("atrp")` change with them, in exact and float mode.

### Added
- `fin_primitives.indicator_diff` and the `indicator-diff` command: runs one price series
  through every RSI, ATR and MACD on the machine (TA-Lib, pandas-ta and pandas-ta-classic
  with and without TA-Lib, bukosabino `ta`, the hand-rolled versions that get copied
  between projects, and your own functions via `candidates=` or `--load`/`--expr`) and
  reports, per implementation and output, the largest difference from the textbook value,
  the difference on the last bar, the first bar with a value, how many bars change verdict
  (RSI zone, MACD sign), the bar from which it agrees to 0.01, what it does after one
  missing price, and the reason: the formula it was identified as (Cutler's SMA RSI,
  `ewm(span=n)` smoothing, Wilder seeded on the first change or on zero, pandas'
  `adjust=True`, TradingView's ATR seed, TA-Lib's MACD seeding, simple-average ATR or
  MACD...), found by comparing the output with a catalogue of 21 known variants.
  `standard_series()` is a fixed 500-bar series (pure Python, same on every machine).
  The command fails closed: exit status 1 when anything disagrees (so it can gate CI),
  2 on bad input, and it refuses missing prices unless `--allow-nan`. Importing pandas-ta
  for the comparison does not swap the caller's `df.ta` accessor.
- `Atr::sma`, `Atr::sma_f64`, `AtrF64::sma`: the simple-average ATR, for code that has to
  reproduce it.

### Fixed
- `fin_primitives.fast.macd`'s docstring said it matched TA-Lib's `MACD`; it matches
  pandas-ta-classic. TA-Lib seeds the fast EMA on the slow EMA's first bar, so its signal
  differs by up to 0.084 in warm-up and converges by bar 71 (indicator-diff names this).

### Migration
- Need the old numbers? `Atr::sma(name, n)` in Rust. In Python, a 14-bar rolling mean of
  `fin_primitives.fast.true_range(high, low, close)`.
- `Atr::wilder` and `Atr::wilder_f64` still work and are now the same as `Atr::new`.

## [3.9.0] - 2026-11-18

### Added
- Python: `kdj`, `fisher`, `bias` and `slope` on `df.fp`, the Polars `.fp` namespaces and
  `fin_primitives.ta`, with pandas-ta's names, parameters, defaults and columns
  (`K_9_3`/`D_9_3`/`J_9_3`, `FISHERT_9_1`/`FISHERTs_9_1`, `BIAS_SMA_26`, `SLOPE_1`,
  `ANGLEr_1`/`ANGLEd_1`), matching pandas-ta-classic 0.9.0. `bias` takes `mamode` `"sma"`
  (the default), `"ema"`, `"rma"` or `"wma"`. `fisher` skips rows where `high` or `low` is
  not finite, as pandas-ta-classic does, and its recursion runs in Rust
  (`signals::batch_f64::fisher_loop`, `fast_fisher_loop`). `df.fp.strategy("momentum")`
  includes the four.
- `fin_primitives.ta.ichimoku`: returns one DataFrame, as pandas-ta-classic 0.9.0 does
  (`append_span=True` raises `TypeError`). `fin_primitives.ta` now has 68 functions, every
  `df.fp` indicator.
- Tests against pandas-ta-classic 0.9.0 for the new functions: default and one other
  setting, every `bias` `mamode`, positional calls, leading and interior NaNs, flat ranges.
- CI: `mypy --strict` on a caller of `fin_primitives.ta` (`python/tests/typing/ta_usage.py`)
  against the installed wheel.
- `SECURITY.md` (GitHub private vulnerability reporting is on) and a "Maintenance and
  provenance" section in `docs/INTEGRATION.md`: release history, how the wheels are built and
  attested, the reference data behind the tests, and how to remove the dependency.

### Fixed
- `docs/INTEGRATION.md`, `docs/python.md` and the 3.8.0 notes said `fin_primitives.ta` had
  65 functions; it had 63. The ichimoku note described the original pandas-ta's tuple
  return, which pandas-ta-classic 0.9.0 no longer has.

## [3.8.0] - 2026-11-17

### Added
- Python: `fin_primitives.ta`, pandas-ta's function API (`ta.rsi(df["close"], length=14)`,
  `ta.macd(close)`, `ta.atr(high, low, close)`, ...). 65 functions, every `df.fp` indicator
  except `ichimoku` (pandas-ta's function returns a tuple with a forward span frame), with
  pandas-ta's names, input order, parameter names, defaults and column names, so code that
  calls pandas-ta's functions moves over by changing `import pandas_ta as ta` to
  `from fin_primitives import ta`. Typed signatures (checked with `mypy --strict`). Where
  pandas-ta takes a formula-changing parameter positionally (`open_` in `cmf` and `adosc`,
  `ln` in `chop`) it is in the signature and accepted only at its default; `kc`'s `tr` and
  `zscore`'s `ddof` are keyword-only, as in pandas-ta. Input series with different indexes
  raise `ValueError`; numpy arrays and lists are accepted. Generated by
  `python/tools/gen_ta.py` (`--check` runs in CI).
- `python/tests/test_ta.py`: every function equals `df.fp` exactly, and against
  pandas-ta-classic 0.9.0's functions of the same name: positional signatures line up and
  the results match (same columns, values within 1e-12 of the value or price level).
- `python/examples/pandas_ta_dropin.py`: six indicators over 100,000 bars, about 60 ms
  against about 880 ms for pandas-ta-classic, largest relative difference 3e-14.
- `docs/INTEGRATION.md`: depending on fin-primitives from another project (the
  indicators-only feature set and its four dependencies, MSRV, stability, pandas-ta as a
  fallback behind an optional extra).
- `examples/indicators_only.rs`: RSI with `default-features = false, features = ["indicators"]`.
- musllinux wheels (x86_64 and aarch64) for Alpine and other musl images, smoke-tested in
  `python:3.12-alpine`.
- CI on every push and pull request: `cargo clippy --all-targets --features full -D warnings`,
  `cargo test`, the indicators-only example, an MSRV job (Rust 1.81: default features, no
  features, indicators only), and the Python wheel build and test suite with
  pandas-ta-classic. Before this the Python tests ran only on release tags and the MSRV was
  not checked.
- `_fin_primitives.pyi`: the eleven `fast_*` kernels behind `df.fp` were missing.

### Fixed
- `docs/DETAILS.md` feature table: listed `async` as on by default (off since 3.0) and a
  `statrs` dependency the crate does not have, and left out the domain features and
  `ta-compat`. CONTRIBUTING: MSRV 1.81 (said 1.75) and the GitHub clone URL.
- Two `clippy::needless_late_init` warnings in `signals::batch_f64` (PSAR and Supertrend
  loops), no change in behavior.

## [3.7.0] - 2026-11-17

### Added
- Python: `df.fp.strategy(...)`, pandas-ta's `df.ta.strategy` over the `df.fp` methods.
  Runs `"all"` (the default), a pandas-ta category (`momentum`, `overlap`, `performance`,
  `statistics`, `trend`, `volatility`, `volume`) or a `Strategy` (`name`, `ta` list of
  `{"kind": ..., **params}` entries with pandas-ta's `params`, `prefix`, `suffix`,
  `delimiter` and `col_names`), appending every result under pandas-ta's column names.
  `Strategy`, `AllStrategy`, `CommonStrategy` and `CATEGORIES` are in
  `fin_primitives.pandas`; `df.fp.study` is the older alias, `df.fp.categories` and
  `df.fp.indicators()` list what runs, `exclude=`, `returns=`, `timed=`, `verbose=` and
  `cores=` behave as in pandas-ta-classic 0.9.0 (cores is accepted; the kernels run
  serially). `vwap` is left out without a DatetimeIndex and indicators needing a missing
  column are skipped, as in pandas-ta.
- `python/tests/test_strategy.py`: a custom Strategy, `CommonStrategy` and every category
  against pandas-ta-classic 0.9.0's `df.ta.strategy` (same columns, order and values), and
  `"all"` adding only pandas-ta's columns with pandas-ta's values.

## [3.6.2] - 2026-11-17

### Added
- Python: `kama` (Kaufman's Adaptive Moving Average, `KAMA_10_2_30`) and `eri` (Elder Ray
  Index, `BULLP_13` and `BEARP_13`) on `df.fp`, with pandas-ta's names, parameters,
  defaults and columns. `kama` also runs as a Polars expression
  (`pl.col("close").fp.kama()`), and both are on the Polars DataFrame namespace. `kama`
  follows pandas-ta-classic 0.9.0: an efficiency ratio of 1 on a window with no movement,
  rows where `close` is not finite skipped and read as NaN, all NaN when there are fewer
  finite closes than `max(length, fast, slow)`. pandas-ta has no `momentum` method (its
  momentum indicator is `mom`, already on `df.fp`), so there is no alias for it.
- Rust `signals::batch_f64::kama_loop` and its `fast_kama_loop` binding: the KAMA recursion
  behind `df.fp.kama`.
- `python/tests/test_accessors_more.py`: `kama` and `eri` against pandas-ta-classic 0.9.0's
  `df.ta` at the defaults and at one other setting, with a leading NaN run, with interior
  NaNs, on short input and on a flat run.

## [3.6.1] - 2026-11-16

### Fixed
- Decimal square root (Bollinger Bands `BollingerB`, `StdDev`, the `OhlcvSeries` volatility
  helpers and `SignalValue::sqrt`). Newton's method started at `max(n / 2, 1)` (or at `n`),
  ran at most 20 steps and stopped on an absolute change below 1e-10, so for prices near 1e-8
  the deviation came out around 1e-6 and the lower band went far below zero; very large
  variances could also stop before converging. One shared `sqrt` now seeds from the `f64`
  root and iterates Newton to a fixed point, accurate to Decimal precision from 1e-28 to
  `Decimal::MAX`. `SignalValue::sqrt` no longer rounds through `f64`. Tests at tiny and huge
  magnitudes, and a Bollinger test on 1e-8 closes. Reported against 3.1.0.

## [3.6.0] - 2026-11-16

### Added
- Python: 52 more pandas-ta indicators on `df.fp` (and `series.fp` for the close-only ones),
  with pandas-ta's names, parameters, defaults, column names and column order: `supertrend`,
  `vwap`, `qqe`, `stoch`, `stochrsi`, `adx`, `cci`, `willr`, `obv`, `mfi`, `roc`, `mom`, `kc`,
  `donchian`, `ichimoku`, `psar`, `hma`, `wma`, `dema`, `tema`, `t3`, `trima`, `zlma`, `vwma`,
  `cmf`, `ao`, `apo`, `aroon`, `cmo`, `trix`, `tsi`, `ppo`, `uo`, `bop`, `natr`, `zscore`,
  `mad`, `linreg`, `midpoint`, `midprice`, `hl2`, `hlc3`, `ohlc4`, `vortex`, `chop`, `dpo`,
  `ad`, `adosc`, `efi`, `pvt`, `log_return`, `percent_return`. 62 methods in all.
- Polars: every one of them on the DataFrame namespace (`df.fp.supertrend()`, except `vwap`),
  and the close-only, single-column ones as expressions (`pl.col("close").fp.hma(21)`), so they
  run per symbol with `.over()`.
- Rust `signals::batch_f64`: `rolling_sum`, `rolling_max`, `rolling_min` (O(n) deque), `wma`,
  `bars_since_extreme`, `wilder_sum`, and the PSAR, Supertrend, QQE and Chaikin A/D
  oscillator recursions, each following the pandas / pandas-ta-classic code it replaces, with
  `fast_*` bindings for Python.
- `python/tests/test_accessors_more.py`: every new method against pandas-ta-classic 0.9.0's
  `df.ta` on two fixed series (5,000 and 6,000 bars, with flat runs and jumps), at the defaults
  and at one other setting: column names, order, NaN positions and values (relative 1e-12, or
  1e-12 of the price or volume level for values near zero); the Polars namespaces against the
  pandas accessor; inputs with a leading NaN run.

## [3.5.0] - 2026-11-16

### Added
- Python: `fin_primitives.pandas` registers `df.fp` and `series.fp`, a pandas accessor with
  pandas-ta's method names, defaults and output column names, so `df.ta.rsi()` code moves
  over by changing `ta` to `fp`: `sma`, `ema`, `rma`, `rsi`, `atr`, `true_range`, `macd`
  (`MACD_12_26_9`, `MACDh_...`, `MACDs_...`), `bbands` (`BBL`, `BBM`, `BBU`, `BBB`, `BBP`),
  `stdev` and `variance`, with `append=True`, column lookup in any case and `close=` /
  `high=` / `low=` overrides. Arguments that change pandas-ta's formula (`talib`, `mamode`,
  `offset`, `drift`, `scalar`) raise `TypeError`. `df.fp.compute(kind, *params)` runs any
  of the 743 exact indicators.
- Python: `fin_primitives.polars` registers `pl.col(...).fp` (sma, ema, rma, rsi, stdev,
  variance, macd_line; per group with `.over()`) and `df.fp` (atr, true_range, macd,
  bbands, with_indicators).
- `tests/test_accessors.py`: every accessor method against pandas-ta-classic 0.9.0's `df.ta`
  on fixed series (names and values), and the Polars namespaces against the pandas accessor.
  On a zero-width band (a flat window) `BBP` is NaN, where pandas-ta's float residue gives an
  arbitrary number.
- `docs/benchmarks.md` and `bench/python/bench_fast.py`: `fin_primitives.fast` against TA-Lib,
  kand, pandas-ta-classic, polars-talib and talipp on 100,000 bars, timings and agreement
  with TA-Lib, with the command, machine and versions. TA-Lib is 2 to 5 times faster than
  `fast`; `fast` is 5 to 54 times faster than pandas-ta-classic.

The Rust crate has no change in this release beyond the version (the Python package takes
its version from the crate).

## [3.4.1] - 2026-11-16

### Added
- `ta_compat` (feature `ta-compat`): the indicators `ta` users asked for and `ta` 0.5 never
  shipped, in the same shape as the rest of the module (`new(period)`, `Next`, `Reset`,
  `Period`, `Default`, `Display`, `NaN` during warm-up):
  `AverageDirectionalIndex` (TA-Lib `ADX`), `DirectionalIndex` with
  `DirectionalIndexOutput { plus_di, minus_di, dx }` (TA-Lib `PLUS_DI`, `MINUS_DI`, `DX`),
  `DoubleExponentialMovingAverage` (TA-Lib `DEMA`), `WeightedMovingAverage` (TA-Lib `WMA`)
  and `HullMovingAverage` (`WMA(2 WMA(n/2) - WMA(n), floor(sqrt n))`). They match TA-Lib to
  1e-9: on the 120 reference bars against TA-Lib's Python wrapper (`tests/ta_compat.rs`) and
  on 20,000 bars with flat stretches against the `ta-lib` crate, periods 2 to 50
  (`tests/ta_compat_talib_long.rs`). A zero true-range sum is tested exactly, as current
  TA-Lib does (TA-Lib issue 253).
- Example: `examples/ta_migration.rs` (`cargo run --example ta_migration --features ta-compat`),
  code written for `ta` running on `ta_compat` after one `use` line, with the new indicators.

## [3.4.0] - 2026-11-16

### Added
- Python: `fin_primitives.fast`, whole-series float64 indicators for backtests. Each
  function borrows a numpy array without copying it, releases the GIL, runs one O(n) pass
  in Rust and returns numpy arrays (a pandas Series in gives a Series out): `sma`, `ema`,
  `rma`, `rsi`, `atr` (TA-Lib seed, or TradingView's with `seed="tradingview"`),
  `true_range`, `macd` returning `(line, signal, hist)`, `bbands` returning
  `(lower, mid, upper)`, and one-pass rolling `stdev` and `variance` with `ddof`. The
  results follow pandas-ta-classic 0.9.0: identical warm-up `NaN`s and seeding, values bit
  for bit equal for SMA, EMA, RSI, ATR and MACD and within 1e-12 relative for the rolling
  standard deviation. On 100,000 bars they run 4x (RSI) to 65x (MACD) faster than
  pandas-ta-classic. The decimal API is unchanged.
- Rust: `signals::batch_f64`, the slice-in, `Vec<f64>`-out kernels behind it.
- Python: a WebAssembly wheel for Pyodide on PyPI (PEP 783 platform tag
  `pyemscripten_2026_0_wasm32`, Python 3.14), so `await micropip.install("fin-primitives")`
  works in the browser: JupyterLite, marimo WASM notebooks, PyScript and Stlite. The wheel
  job builds with the Rust toolchain, Emscripten version and flags that `pyodide-build`
  reports for Pyodide 314, then runs the Python test suite inside Pyodide before upload.
  A manual run of the workflow can add that wheel to a release already on PyPI (3.3.0 got
  it this way).
- Example: `python/examples/marimo_wasm_rsi.py`, a marimo notebook (RSI with period and
  seed sliders, float and exact decimal side by side) that runs locally, on molab, or in
  the browser through `marimo export html-wasm`.

## [3.3.0] - 2026-11-15

### Added
- Test: RSI parity with TA-Lib (`ta-lib` crate, tests only) at periods 2, 14, 30 and 100.
- `PerformanceCalculator::lower_partial_moment(returns, threshold, n)`: per-period
  lower partial moment `mean(max(threshold - r, 0)^n)`.
- `PerformanceCalculator::kappa_ratio(returns, threshold, n)`: Kappa-n (Kaplan and
  Knowles, 2004), `(mean(r) - threshold) / LPM_n^(1/n)` with both sides per period.
  `n = 1` equals `omega_ratio - 1` and `n = 2` is the per-period Sortino ratio.
- `PerformanceCalculator::conditional_drawdown_at_risk(returns, confidence)`: CDaR
  (Chekhlov, Uryasev and Zabarankin, 2005), the mean of the worst `1 - confidence`
  share of drawdowns with fractional weighting at the boundary. `confidence = 0` is the
  mean drawdown and `confidence = 1` is `max_drawdown`.
- These three come from the srfm-lab risk measures (`lib/math/risk_measures.py`) and were
  re-derived from the papers. srfm-lab's `kappa_ratio` divides an annualized excess return
  by a per-period LPM; this version keeps both per period. Tests use hand-computed values.
- Python: `fin_primitives.validation`, a pure-Python module (numpy) with
  `CombinatorialPurgedKFold(n_groups, n_test_groups, purge, embargo)`, combinatorial purged
  cross-validation (Lopez de Prado, 2018, ch. 12) with scikit-learn's cross-validator
  protocol (`split(X, y=None, groups=None)`, `get_n_splits`), `path_assignment()`, and
  `walk_forward_paths(cv, X, fit_predict, metric=None)`, which assembles the
  `C(n_groups - 1, n_test_groups - 1)` out-of-sample backtest paths and a metric per path.
  Adapted from srfm-lab's `lib/validation/cpcv_walkforward.py` (MIT); the embargo now
  follows each test block and the lab's simplified "deflated Sharpe" was dropped. Tests
  enumerate the C(6,2) = 15 splits by hand and, when skfolio is installed, compare every
  split and path with skfolio's `CombinatorialPurgedCV`. Docs: `docs/python-validation.md`;
  example: `python/examples/cpcv_sharpe_paths.py`.

## [3.2.0] - 2026-11-14

### Added
- **`ta-compat` feature: `fin_primitives::ta_compat`, a drop-in replacement for the
  unmaintained `ta` crate's API.** Same traits (`Next<T>`, `Reset`, `Period`, `Open`,
  `High`, `Low`, `Close`, `Volume`), `DataItem` with the same builder checks,
  `errors::{TaError, Result}`, and the indicator structs with `ta`'s names,
  constructors, output structs, `Default`s and `Display` strings:
  `SimpleMovingAverage`, `ExponentialMovingAverage`, `RelativeStrengthIndex`,
  `MovingAverageConvergenceDivergence`, `PercentagePriceOscillator`, `BollingerBands`,
  `KeltnerChannel`, `AverageTrueRange`, `TrueRange`, `Maximum`, `Minimum`,
  `StandardDeviation`, `MeanAbsoluteDeviation`, `FastStochastic`, `SlowStochastic`,
  `RateOfChange`, `OnBalanceVolume`, `MoneyFlowIndex`, `CommodityChannelIndex`,
  `EfficiencyRatio`, `ChandelierExit`. Migrating is a dependency swap plus
  `use fin_primitives::ta_compat as ta;`. Values follow TA-Lib (Wilder RSI and ATR,
  SMA-seeded EMAs, TA-Lib MACD seeding) and are `NaN` during warm-up; the module docs
  list every place the numbers differ from `ta` and why. `OhlcvBar` and `BarInput`
  implement the input traits; with the `ta` feature also on, so does `ta::DataItem`.
  No new dependencies. Included in `full`.
- **`f64` fast path, `signals::float`**: native `f64` versions of the main
  indicators, with constructors on the `Decimal` types so float codebases skip the
  `Decimal` round trip: `Sma::new_f64`, `Ema::new_f64` / `Ema::wilder_f64`,
  `Rsi::new_f64`, `Macd::new_f64`, `BollingerB::new_f64` (upper / middle / lower /
  %B), `Atr::new_f64` / `Atr::wilder_f64`, `StdDev::new_f64`, `StochasticK::new_f64`,
  `Roc::new_f64`, `Obv::new_f64`, `Mfi::new_f64`, `Cci::new_f64`,
  `EfficiencyRatio::new_f64`, `Ppo::new_f64`, `RollingMAD::new_f64`. Each runs the same
  algorithm as its `Decimal` twin (`update` returns `None` during warm-up). Also
  `TrueRangeF64`, `MaxF64` / `MinF64` (monotonic deque, NaN skipped), and
  `MacdF64::talib` / `PpoF64::talib` for TA-Lib's MACD seeding and parameter rules.
- `Atr::wilder` (and `Atr::is_wilder`): Wilder's ATR in exact `Decimal`, matching
  TA-Lib's `ATR`. `Atr::new` is unchanged (simple average of the true range).
- Tests against TA-Lib 0.8.3: `tests/talib_reference/gen.py` writes TA-Lib's output for
  a fixed 120-bar series into `tests/talib_reference/mod.rs`; `tests/ta_compat.rs` and
  `tests/float_fast_path.rs` check every `ta_compat` indicator, every `f64` type and
  the `Decimal` RSI and Wilder ATR against it (1e-9 relative), every `f64` type against
  its `Decimal` twin, and, with the `ta` feature, the indicators documented as
  unchanged against the `ta` crate itself.

## [3.1.0] - 2026-11-14

### Added
- **Python package `fin-primitives`** (PyPI name checked free; built from `python/` with maturin, abi3 wheels for CPython 3.9+). Guide: `docs/python.md`.
  - `Indicator(kind, *params, mode="exact" | "float", **kwargs)` over the whole indicator library: all 743 `Signal` types in `signals::indicators` (every exported indicator; `IchimokuLines` is a value type, not an indicator). The catalogue (`src/python/registry.rs`) is generated from the Rust sources by `python/tools/gen_registry.py`, so new indicators show up by rerunning it. Keys are snake_case type names (`"bollinger_b"`), module names work as aliases (`"bollinger"`, `"psar"`); `catalogue()`, `aliases()`, `resolve()` and `DEFAULTS` (conventional parameters for 26 common indicators) are exported.
  - Exact mode takes `str`, `int`, `float` or `decimal.Decimal` and returns `decimal.Decimal`; float mode returns the nearest float to the same exact value (`float(Decimal)`), so the modes never disagree.
  - Streaming `update(close)` and `update_bar(close, high, low, open, volume)`; `batch(...)` and one-shot `compute()`, `sma`, `ema`, `rsi`, `macd`, `bollinger_b`, `atr` take lists, 1-D numpy arrays, pandas Series or polars Series and return the same type (pandas index kept). numpy, pandas and polars are optional and never imported unless passed in. The float batch path reads float64 buffers and releases the GIL.
  - Batch input checks: a numpy array that is not 1-D raises `ValueError` in both modes (it is never flattened); pandas columns with different indexes raise `ValueError` (columns are paired by position).
  - Exact-mode polars results are checked against the computed values: polars infers one `Decimal(38, scale)` for the whole column and turns values that do not fit into null without an error (28 decimal places in one row, 11 integer digits in another), so such results come back as an `Object` Series of `decimal.Decimal` instead. Nothing is ever replaced by null.
  - A non-zero input that would round to zero in a 28-decimal-place `Decimal` (`1e-30`, `"0.00000000000000000000000000001"`) raises `ValueError` instead of becoming `0`; `"0E-30"` (a zero) is accepted.
  - `catalogue()` returns independent copies; `Indicator` raises a clear `TypeError` on `pickle`, `copy.copy` and `copy.deepcopy` (it holds native state; rebuild it from `key`, `params` and `mode`).
  - The wheels ship the MIT license as `.dist-info/licenses/LICENSE` (`python/LICENSE` is a copy of `LICENSE`; CI checks they match). `.venv` and `.pytest_cache` next to `pyproject.toml` are excluded from wheels and the sdist.
  - Type stubs (`py.typed`, `_fin_primitives.pyi`).
  - Tests (`python/tests`, pytest): RSI, EMA, SMA, MACD, Bollinger %B and ATR match the Rust crate digit for digit on 120 seeded bars (fixture from the new example `indicator_reference`); every catalogue entry is built and run in both modes; numpy / pandas / polars round trips.
  - `.github/workflows/python-wheels.yml`: wheels for Linux x86_64 and aarch64, macOS x86_64 and arm64, Windows x86_64, plus an sdist; tests on CPython 3.13 and on the oldest supported version (3.9 on x86_64; 3.10 on the arm64 runners, where setup-python may have no 3.9 build); checks every wheel contains `LICENSE`; publishes to PyPI with trusted publishing on `py-v*` tags (run it once by hand with workflow_dispatch before pushing the tag).
- Cargo profile `release-python` (release with `panic = "unwind"`), selected by `python/pyproject.toml`, so a Rust panic inside the extension raises a Python exception instead of aborting the interpreter. Build with plain `maturin build` / `maturin develop`: `--release` selects the aborting `release` profile.

### Changed
- `python` feature: `PyPrice`, `PyQuantity`, `PyOrderBook.apply_delta` and `PySMA`/`PyEMA`/`PyRSI.update` accept `str`, `int`, `float` or `decimal.Decimal` from Python (floats still work); `PyPrice.decimal` and `PyQuantity.decimal` return the exact value. The Rust-side `new(f64)`, `update(f64)` and `apply_delta(.., f64, f64, ..)` methods are unchanged.
- The extension module is now `fin_primitives._fin_primitives` inside the `fin_primitives` package (it was a top-level `_fin_primitives`, never published). Everything it held is also re-exported from `fin_primitives`.
## [3.0.0] - Unreleased

The default build no longer pulls in a Tokio runtime, every domain module outside the
core sits behind its own Cargo feature, and `statrs` is gone. With
`default-features = false` the crate is now the core types, order book, candles and
the `Signal` trait on top of four dependencies (chrono, rust_decimal, thiserror, libm).
Measured `cargo check` times are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#feature-flags-and-compile-time).

### Migrating from 2.x

- **Using `async_signals`?** `async` is no longer a default feature. Add it:
  `fin-primitives = { version = "3", features = ["async"] }` (or `features = ["full"]`).
- **Using `default-features = false`?** That now means the core only. Add back the
  domains you use, for example `features = ["serde", "indicators", "options"]`. The
  table below maps modules to features.
- **Default features, no `async_signals`?** Nothing to do for the module layout; check
  the signature changes below.
- **Signature changes.** Eleven public `assert!`s became errors, so these now return
  `Result<_, FinError>` (`FinError::InvalidInput`) instead of panicking: add a `?`.
  - `clustering::KMeans::fit` (empty data, `k == 0`, `k > data.len()`, and now also
    ragged rows) and `clustering::CorrelationClusterer::cluster`
  - `credit::cds::HazardCurve::from_par_spreads` (length mismatch)
  - `crypto::FundingHistory::new` (`max_size == 0`)
  - `derivatives::swaps::DiscountCurve::new` (length mismatch)
  - `fixed_income::swaps::DiscountCurve::from_par_rates` (length mismatch)
  - `risk::stress_scenarios::portfolio_var_stressed` (vols/weights/correlation sizes)
  - `signals::composite::CompositeBuilder::build` (no constituents)
  - `yield_curve::YieldCurve::forward_rate` (`t2 <= t1` or NaN)

### Changed (breaking)
- `default = ["serde", "indicators", "options", "portfolio", "risk", "fixed-income",
  "derivatives", "crypto", "credit", "ml", "backtest", "tax", "yield-curve",
  "clustering", "montecarlo"]`: everything except `async`. New alias `full` adds `async`.
- Module features (all default on):

  | feature | modules |
  |---|---|
  | `indicators` | `signals::indicators`, `technical`, `regime`, `correlation`, `volatility` |
  | `options` | `greeks`, `options` |
  | `portfolio` | `portfolio`, `position`, `pnl`, `attribution`, `factor`, `rebalancing`, `performance` |
  | `risk` (implies `portfolio`) | `risk`, `scenario`, `cross_asset`, `liquidity` |
  | `backtest` (implies `portfolio`) | `backtest`, `execution`, `execution_cost`, `impact`, `latency`, `microstructure` |
  | `ml` | `ml`, `ml_features`, `alternative_data`, `pairs_trading`, `events` |
  | `crypto` | `crypto`, `funding`, `arbitrage` |
  | `fixed-income`, `yield-curve`, `derivatives`, `credit`, `tax`, `clustering`, `montecarlo` | the module of the same name |

  Always compiled: `types`, `tick`, `orderbook`, `ohlcv`, `signals` (the `Signal` trait,
  `BarInput`, `SignalValue`, pipeline, composition and warm-up tools), `normal`,
  `interop`, `error`.
- `python` now turns on `indicators` (the bindings expose SMA, EMA and RSI).
- docs.rs builds with `full`.

### Removed
- `statrs` dependency (and with it `approx`; `num-traits` and `arrayvec` stay, via chrono and rust_decimal).
  `normal::inv_cdf` is now Wichura's AS 241 (`PPND16`), about 1e-16 relative error.
  New tests: mpmath quantiles down to p = 1e-300, `|inv_cdf(cdf(x)) - x| < 1e-12` for
  x in [-37, 3] in steps of 0.01, and odd symmetry.

### Fixed
- `backtest::Backtester` no longer contains an `unreachable!()`; library code outside
  tests now has no `assert!`, `panic!` or `unreachable!`.

### Added
- `tests/core_only.rs`: Price/Quantity validation, the order book (sequence gaps,
  crossed-book rollback, VWAP), ticks to OHLCV and a user-defined `Signal`, run with
  `cargo test --no-default-features --test core_only`.
- Examples and integration tests declare `required-features`, and tests and doc
  examples that use the indicator library are gated on `indicators`, so
  `cargo test --no-default-features` builds and passes (532 unit, 105 integration,
  30 doc tests).

---

## [2.15.2] - 2026-10-21

### Changed
- Version bump only, published to crates.io from a tree whose `src/` is byte-identical
  to 2.15.1. The bump was not committed at the time; this entry records it. No code
  changes.

---

## [2.15.1] - 2026-10-17

### Changed
- `repository` now points at GitHub (GitLab stays as the mirror). README: CI and MSRV badges. No code changes.

---

## [2.15.0] - 2026-10-03

### Fixed
- **Normal distribution.** Nine copies of the Abramowitz-Stegun polynomial CDF (relative error 0.16% at x = -5 and 7% at x = -8; two copies returned exactly 0 below -8) and two probit approximations (error about 4e-4) are replaced by one `normal` module: `cdf` from `libm::erfc` (about 1e-15 relative error, tails included) and `inv_cdf` from `statrs`. A deep out-of-the-money put (S=100, K=60, 30% vol, 3 months) priced 0.00091894 before and 0.00092008 now (reference 0.000920079805, mpmath).
- `VarEngine::parametric_var` looked z up in a three-row table: 97.5% used 1.645 (true 1.960), 99.9% used 2.326 (3.090), 85% used 1.40 (1.036). It now uses the exact quantile. It also scaled the daily mean by `sqrt(h)` instead of `h` over an `h`-day horizon; fixed for VaR and expected shortfall.
- `LiquidityRiskEngine::portfolio_liquidity_var` used 1.645 for everything below 99%; now the exact quantile.
- `options::greeks::implied_vol` stopped at an absolute 1e-8 price error, which is coarse for options worth fractions of a cent. It is now a safeguarded Newton solver (Newton steps inside a shrinking bisection bracket): 6 times faster (1.22 us to 0.19 us) and exact to a 1e-12 vol step.
- `Timeframe::bucket_start` rounded timestamps before 1970 toward zero (into the wrong bucket); weekly bars started on Thursday (the epoch's weekday) and now start Monday 00:00 UTC; `Weeks(u32::MAX)` overflowed silently and is now `InvalidTimeframe`.
- `OhlcvAggregator::push_tick`: a tick older than the open bar closed that bar early and opened a bar back in time. Late ticks are now dropped and counted (`late_tick_count()`).
- `CusumPriceChange` never reset at zero crossings as documented (the check compared the new sum with itself).
- Deserializing `Price`, `Quantity` and `Symbol` skipped validation (a JSON `"-5"` became a negative `Price`). Deserialization now goes through `new`; the wire format is unchanged.
- `python` feature: did not compile (missing docs under `deny(missing_docs)`), `pyproject.toml` pointed maturin at a module folder that does not exist, and `PyPrice(0.1)` stored `0.1000000000000000055...`. All fixed; a smoke test builds the wheel and imports it.
- 252 `unwrap`/`expect` calls in library code are gone: invariant checks now return `FinError` (and `total_cmp` replaces `partial_cmp().unwrap()` where NaN input used to panic).
- The crate no longer forces `crate-type = ["cdylib"]` on every dependent (each one used to link an unused `fin_primitives.dll`/`.so`); maturin builds the extension itself.

### Added
- `normal` module: `cdf`, `pdf`, `inv_cdf`.
- Interop features, all off by default: `ta` (bars implement ta's `Open/High/Low/Close/Volume`, `BarInput::try_from(&ta::DataItem)`), `yata` (bars implement `yata::core::OHLCV`, `BarInput::try_from(&yata::core::Candle)`), `wickra` (`wickra_core::Candle` to and from bars), and `arrow` (`arrow::bars_to_record_batch` / `record_batch_to_bars` with exact `Decimal128` columns). New example: `with_ta`.
- `serde` and `async` cargo features (both on by default, so nothing changes unless you opt out). With `default-features = false` the crate builds without serde and tokio, and for `wasm32-unknown-unknown`.
- `TryFrom<Decimal>` for `Price` and `Quantity`, `From<Price>`/`From<Quantity>` for `Decimal`, `PartialEq` for `BarInput`.
- Example `value_at_risk`; property tests for the normal functions, implied vol, bucket alignment, the order book (never crossed under random deltas) and bar aggregation (ordered, volume conserved with late ticks).
- `bench/competitors`: criterion benchmarks and an agreement check against `ta`, `yata` and `black_scholes` on the same 100,000 closes. Honest result: the f64 crates are 40 to 160 times faster per indicator update; values agree to 1e-12 except `ta`'s RSI, which uses a different smoothing.

### Changed
- `Sma` keeps a running sum: 2 times faster, same values.
- `thiserror` 2, `pyo3` 0.29 (cargo-audit flagged RUSTSEC-2025-0020 and RUSTSEC-2026-0177 on 0.23), `rust_decimal` and `chrono` without default features. `rust_decimal_macros` is now only a dev-dependency.
- Clippy: the `pedantic` group is off (over 1,000 style warnings); the `unwrap_used`, `expect_used` and `panic` lints stay on, and `cargo clippy --all-targets -- -D warnings` is clean.
- CI runs clippy, docs with warnings denied, every feature combination, wasm32, MSRV 1.81, the Python wheel and the README code blocks.

---

## [2.14.3] - 2026-09-30

### Fixed
- All 5,541 unit tests pass (18 failed in 2.14.2) and CI now runs `cargo test --lib` and the integration tests. Real bugs found along the way:
  - `CorrelationClusterer::silhouette_score` returned NaN when a point had no other populated cluster; singleton points now score 0 (Rousseeuw's definition).
  - `EventStudy::significance` left the event-day abnormal return out of each event's CAR; it now uses the full-window CAR.
  - `DiscountCurve::from_par_rates` did not reprice its own input swaps when tenors had gaps (e.g. 3y then 5y): it now bootstraps each knot against the annual coupon schedule with the curve's own interpolation, so every input par swap has zero NPV.
  - `VaRCalculator::cornish_fisher_var` had the skewness term with the wrong sign, so negative skew lowered VaR instead of raising it (a fat left tail could give 0 VaR).
  - `Aroon::down()` broke ties toward the oldest low while `up()` used the newest high, so Aroon Down read 0 instead of 100 when the newest bar tied the window's oldest low. Found by the TA-Lib comparison below.
- 13 tests had wrong expectations and were corrected, not loosened: tolerance boundary (documented as inclusive), collinear factors in a regression test, ATM delta (N(0.35) = 0.637, not 0.5), a contradictory ADF assertion, sample vs population variance, Brinson-Fachler vs BHB totals (equal when weights sum to 1), Sharpe compared at two different risk-free rates, HMM emission likelihoods, Calmar with no drawdown, exact-zero volatility in floating point, a multi-timeframe test that fed a flat bar, and the duration of a single cash flow.

### Added
- `bench/talib_compare/`: a reproducible comparison with TA-Lib on 100,000 seeded bars (22 indicators): numerical agreement, definitional differences and per-bar throughput. Summary in the README under "Compared with TA-Lib".

---

## [2.14.2] - 2026-09-28

### Changed
- README cut from 85 KB to under 10 KB: install, animated "how it works" diagrams (ticks to bars to indicators, and a risk check), real example output, a 3-step first program. The module guides and API reference moved, unchanged, to `docs/REFERENCE.md`, `docs/ARCHITECTURE.md` and `docs/TESTING.md`.
- docs.rs front page shows the ticks-to-bars diagram. No code changes.
- Project site: How it works section, search title and description, canonical URL, Open Graph and Twitter cards, JSON-LD.
- Repaired garbled characters in older CHANGELOG entries.

---

## [2.14.1] - 2026-09-25

### Changed
- README and docs.rs front page lead with a one-sentence summary, a recorded demo GIF, an install table and a 3-step first program whose output is shown.
- Install line now adds `rust_decimal` too: the `dec!` macro does not compile without it.
- Package metadata: clearer description, keywords, categories and homepage.

### Fixed
- The library builds without compiler warnings (unused imports and variables removed, dead code in `CompositeSignal` Any mode dropped). No API changes.

---

## [2.13.0] - 2026-03-21

### Added
- `AvgUpReturn`: rolling mean of close-to-close returns on up bars only: typical gain magnitude per winning bar.
- `AvgDownReturn`: rolling mean of close-to-close returns on down bars only: typical loss magnitude per losing bar (negative).
- `TailAsymmetry`: EMA of `(high - close) / (close - low)`: upper shadow vs lower shadow ratio; > 1 = bearish close position, < 1 = bullish.
- `PrevHighBreakout`: rolling fraction of bars where `high > prev_high`: frequency of upside breakout attempts.

---

## [2.12.0] - 2026-03-21

### Added
- `CloseInRangePct`: rolling mean of `(close - low) / range * 100`: intrabar close bias on a 0-100 scale.
- `GapDirectionStreak`: streak of consecutive same-direction opening gaps: detects persistent overnight momentum.
- `VolumeCv`: rolling coefficient of variation of volume `std(vol) / mean(vol)`: measures volume erraticism.
- `BodyToWickRatio`: rolling mean of `body / total_wicks`: directional commitment vs rejection ratio.
- `GapVolatility`, `UpperWickStreak`, `SignedBodyRatio`, `VolumeDeltaEma`: previously registered in round-108 hook commit; tests all passing.
- `CloseMinusPrevHigh`, `HighMinusPrevClose`, `HigherTimeframeTrend`, `PriceSpreadRatio`, `VolumePriceTrend`, `OnBalanceVolumeMA`, `CloseToMidrange`, `LowMinusPrevClose`, `CloseAbovePrevLow`, `CloseSessionBias`: previously untracked files now committed (703+ indicators).

---

## [2.11.0] - 2026-03-21

### Added
- `CloseLocationEma`: EMA of the Close Location Value `(2*close - high - low) / range`: smoothed buy/sell pressure position.
- `HighLowPersistence`: rolling fraction of inside bars (bar range fully within prior bar): range compression detector.
- `RangeContractionIndex`: `current_range / min_range_in_window`: how far above the recent tightest range the market currently is.
- `OpenCloseBalance`: rolling `sum(close-open) / sum(|close-open|)`: directional body balance from -1 (bearish) to +1 (bullish).
- `PriceGapMomentum`, `CloseAboveOpenStreak`, `SwingPointDetector`, `VolumeSurgeDetector`, `CandleMomentumScore`, `ConsecutiveHigherHighs`, `RangePercentile`, `TrendExhaustion`, `PriceReversalIndex`: previously untracked files now registered (673+ indicators).

---

## [2.10.0] - 2026-03-21

### Added
- `HlMidpointDeviation`: EMA of `(close - bar_midpoint) / range`: measures persistent close bias above/below the bar midpoint.
- `TrendBiasIndex`: `mean(ret) / MAD(ret)`: signal-to-noise ratio for returns; high = trending, near 0 = choppy.
- `BodyCenterPosition`: EMA of body-centre position within the bar's range; near 1 = bullish commitment, near 0 = bearish.
- `PriceChangeMad`: rolling mean absolute deviation of raw close-to-close price changes in price units.
- `GapContinuationRatio`: rolling fraction of bars where the opening gap direction aligns with the intraday session direction.
- `BodyTrendStrength`, `DirectionalCandleRatio`, `KickingPattern`, `MomentumRegime`, `PriceActionIndex`, `RelativeRangeRank`, `ReturnConcentration`, `ShadowPressure`, `VolatilityAdjustedRange`, `VolumeTrendStrength`, `RangeToAtrRatio`, `TickMoveRatio`: previously untracked files now registered.

---

## [2.8.0] - 2026-03-20

### Added
- `OpenCloseVelocity`: rolling mean of `close - open` per bar: measures average intrabar directional conviction.
- `BarRangePercentile`: interpolated percentile rank of current bar range within the window.
- `VolumeMomentumRatio`: fast average volume / slow average volume: detects participation acceleration.
- `PriceReturnSkew`: rolling skewness of close-to-close returns: identifies tail risk asymmetry.
- `BarQualityScore`, `ThreeBlackCrows`, `ThreeWhiteSoldiers`, `TweezerBottom`, `TweezerTop`: previously untracked files now registered.

---

## [2.7.0] - 2026-03-20

### Added
- `BodyAcceleration`: average change in body size per bar: detects momentum building or fading.
- `HighLowSqueeze`: current range / max range in window * 100: measures compression toward breakout.
- `VolumeConsistency`: fraction of bars where volume increased vs prior bar: detects accumulation/distribution.
- `ReturnConsistency`: fraction of individual bar returns consistent with the N-period net direction: trend quality metric.
- `HighLowRatioMa`, `IntrabarMomentum`: previously untracked files now registered.

---

## [2.6.0] - 2026-03-20

### Added
- `RangeVolatilityRatio`: current bar range / rolling average range: measures single-bar volatility expansion/compression.
- `TrendStrengthIndex`: net displacement / total path * 100: measures directional efficiency (100 = straight trend, 0 = pure chop).
- `VolumePriceRank`: percentile rank of `volume * |close - open|`: identifies high-conviction moves vs volume-without-price-action.
- `PriceVolatilityRatio`: current return / rolling std dev of prior returns: a forward-looking return surprise metric.
- `MarubozuDetector`: committed (was untracked); fixed test with wrong bar wicks.

---

## [2.5.0] - 2026-03-20

### Added
- `CalmarRatio`: rolling cumulative return / max drawdown ratio.
- `RollingBeta`: serial autocorrelation beta (lagged OLS) for detecting momentum vs mean-reversion regimes.
- `OpenCloseGap`: rolling mean of percent gap between previous close and current open: measures overnight drift bias.
- `VolumeWeightedVolatility`: standard deviation of returns weighted by each bar's volume share.
- `VolumeZScore`: rolling z-score of volume (previously untracked, now registered).
- `BodyVolumeRatio`, `GapBodyRatio`: previously untracked files now committed.
- `Evwma` (Elastic Volume-Weighted MA), `FractalDimensionIndex`, `GarmanKlassVolatility`, `ParkinsonVolatility`, `RogersSatchellVolatility`, `YangZhangVolatility`: previously untracked files now registered and committed.
- Fixed `FractalDimensionIndex` test using price `0` (invalid): changed to start from 1.

---

## [2.4.0] - 2026-03-20

### Added
- `SharpeRatio`: rolling mean return / std dev of returns over `period` bars.
- `SortinoRatio`: rolling mean return / downside deviation (negative returns only) over `period` bars.
- `MaxFavorableExcursion`: rolling max % rally from the window's trough to any subsequent close: complement to `MaxAdverseExcursion`.
- `PercentRankRange`: percentile rank of the current bar's range (`high - low`) within the rolling `period`-bar range window.

---

## [1.1.0] - 2026-03-18

### Added
- `[profile.release]`: `opt-level = 3`, `lto = "thin"`, `codegen-units = 1`,
  `strip = "debuginfo"`, `panic = "abort"` for maximum release performance.
- `[profile.bench]`: dedicated bench profile with `lto = "thin"`.
- `[lints.clippy]`: crate-level lint configuration (`unwrap_used`, `expect_used`,
  `panic`, `todo` as `warn`; full `pedantic` group enabled; common false-positive
  pedantic lints explicitly `allow`ed).
- `rust-version = "1.75"` declared in `Cargo.toml` (MSRV).
- `include` field in `Cargo.toml` to control published crate contents.
- CI `bench` job split into its own dedicated job (compile + `--sample-size 10` run).
- README: complete rewrite with mathematical definitions for all indicators and
  types, OHLCV invariant table, precision/accuracy notes, full API reference with
  examples for every module, and custom `Signal`/`RiskRule` implementation guides.

### Changed
- Version bumped to `1.1.0`.
- CI `bench` step promoted from the `test` job to a dedicated `bench` job.
- README restructured with "What Is Included" table, mathematical definitions
  section, full API reference, and precision/accuracy section.
- Production-readiness pass: doc comments, error handling, CI, tests, and README reviewed.
  All existing tests continue to pass (341 total across unit, integration, and property suites).

---

### Added (originally [Unreleased])
- **RSI implementation**: `src/signals/indicators/rsi.rs` fully implemented with Wilder
  smoothing. Seed phase uses SMA over `period` changes; subsequent bars apply Wilder
  smoothing. Returns `Unavailable` until `period + 1` bars; value always in `[0, 100]`.
- **Safety attributes**: `#![forbid(unsafe_code)]` and `#![deny(missing_docs)]` added to
  `lib.rs`: enforced at compile time.
- **CI `bench` job**: runs `cargo bench -- --sample-size 10` on every push/PR so
  benchmark compilation is always validated.
- **Release workflow**: `.github/workflows/release.yml` triggers on `v*.*.*` tags,
  validates (fmt/clippy/test/doc), verifies Cargo.toml version matches the tag,
  publishes to crates.io, and creates a GitHub release with changelog notes.

## [1.0.0] - 2026-03-18

### Added
- `deny.toml` with license allow-list (MIT, Apache-2.0, ISC, Unicode-DFS-2016, BSD-2-Clause, BSD-3-Clause).
- CI test matrix extended to include Windows and macOS runners.
- `cargo-deny` check step added to CI.
- All public items verified to carry `///` doc comments; every `Result`-returning function documents a `# Errors` section.

### Changed
- Version bumped to `1.0.0` (stable public API).
- CI test job expanded to a matrix of `ubuntu-latest`, `windows-latest`, and `macos-latest`.

## [0.2.0] - 2026-03-17

### Added
- **Tests**: partial fill sequence tests for `vwap_for_qty` (single-level fill, multi-level sweep, exact exhaustion, insufficient liquidity error)
- **Tests**: order cancellation (cancel best bid, cancel non-best level, cancel all levels, re-book after cancel)
- **Tests**: book reconstruction from a sequential delta stream (snapshot followed by incremental updates)
- **Tests**: RSI overbought (>= 70) and oversold (<= 30) boundary assertions
- **Tests**: SMA, EMA, RSI with single data point (period 1) and all-same price values
- **Tests**: average-cost basis across two and three buys at different prices
- **Tests**: short position unrealized PnL (profit when price falls, loss when price rises)
- **Tests**: flat -> long -> flat -> short lifecycle, and direct long-to-short flip in one oversized fill
- **Tests**: SMA/EMA convergence rate (both converge to a stable price after 20 identical bars)
- **Tests**: `MaxDrawdownRule` and `MinEquityRule` exact-boundary assertions (at threshold = no breach; one unit over = breach)
- **Tests**: two-rule scenario where only one fires (equity between the two thresholds)
- **Tests**: three-rule scenario where all fire simultaneously
- **Property tests**: price arithmetic closure (sum of two positive prices is always positive)
- **Property tests**: OHLCV ordering invariant (H >= max(O,C) >= min(O,C) >= L for any valid bar)
- **Property tests**: position quantity non-negative after an arbitrary sequence of buy-only fills
- **CI**: `cargo test --release` step to verify numeric correctness at optimisation level
- **CI**: `PROPTEST_CASES=1000` environment variable for increased property test coverage
- **CI**: `cargo audit` security vulnerability scan
- **CI**: separate jobs for `rustfmt`, `clippy`, `test`, `doc`, and `coverage` (cargo-tarpaulin + Codecov upload)
- **Cargo.toml**: `description`, `authors`, `repository`, `documentation`, `readme`, `license`, `keywords`, `categories` metadata fields

### Changed
- Version bumped to `0.2.0`
- README expanded with code examples for price arithmetic, order book operations, and position tracking; performance characteristics; indicator formula notes; integration guide

---

## [0.1.0] - 2026-03-17

### Added

- `types` module: validated newtypes `Price`, `Quantity`, `Symbol`, `NanoTimestamp`, `Side`.
  - `Price`: strictly positive `Decimal`; rejects zero and negative values with `FinError::InvalidPrice`.
  - `Quantity`: non-negative `Decimal`; rejects negative values with `FinError::InvalidQuantity`.
  - `Symbol`: non-empty, whitespace-free string with `FinError::InvalidSymbol` on violation.
  - `NanoTimestamp`: nanosecond-resolution UTC epoch integer with `now()` and `to_datetime()`.
  - `Side`: `Bid` / `Ask` market-side enum.
- `orderbook` module: level-2 order book backed by `BTreeMap`.
  - `apply_delta` with strict sequence-number validation (`FinError::SequenceMismatch`).
  - Inverted-spread guard: deltas that would cross the book are rejected and fully rolled back.
  - `vwap_for_qty`: walks book from best to worst, returns `FinError::InsufficientLiquidity` on shortfall.
  - `best_bid`, `best_ask`, `mid_price`, `spread`, `top_bids(n)`, `top_asks(n)`, `bid_count`, `ask_count`.
- `tick` module: `Tick`, `TickFilter` (symbol/side/min-quantity predicates ANDed together), `TickReplayer` (timestamp-sorted replay with `reset` and `remaining`).
- `ohlcv` module: `OhlcvBar` with `validate()`, `typical_price()`, `range()`, `is_bullish()`; `Timeframe` (Seconds/Minutes/Hours/Days) with `to_nanos()` and `bucket_start()`; `OhlcvAggregator` with `push_tick` and `flush`; `OhlcvSeries` with `window`, `closes`, `volumes`.
- `signals` module: `Signal` trait with `update`, `is_ready`, `period`; `SignalValue` enum (`Scalar` / `Unavailable`).
  - `Sma`: rolling window simple moving average.
  - `Ema`: exponential moving average using SMA seed for first `period` bars, then Wilder multiplier `2/(period+1)`.
  - `Rsi`: Wilder-smoothed RSI; returns `Unavailable` until `period + 1` bars; always in `[0, 100]`.
  - `SignalPipeline`: applies multiple signals per bar and collects results into a `SignalMap`.
- `position` module: `Fill`, `Position` (average-cost tracking, realized P&L via average-cost method, unrealized P&L, `is_flat`), `PositionLedger` (cash-balanced multi-symbol ledger, `equity` computation).
- `risk` module: `DrawdownTracker` (peak-tracking, drawdown-percentage), `RiskBreach`, `RiskRule` trait, `MaxDrawdownRule`, `MinEquityRule`, `RiskMonitor` (builder pattern, `update` returns all breaches).
- `error` module: `FinError` enum with `thiserror`-derived `Display` and structured fields for all failure modes.
- 242 tests across unit, integration, and property suites.
- Benchmark harness via Criterion (`benches/tick_bench.rs`).

[Unreleased]: https://github.com/Mattbusel/fin-primitives/compare/v1.1.0...HEAD
[1.1.0]: https://github.com/Mattbusel/fin-primitives/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/Mattbusel/fin-primitives/compare/v0.2.0...v1.0.0
[0.2.0]: https://github.com/Mattbusel/fin-primitives/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/Mattbusel/fin-primitives/releases/tag/v0.1.0
