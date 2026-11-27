#!/usr/bin/env python3
"""
02_build_forecast.py
====================
Cost / workload forecast for the IT-procurement demo using Prophet. Addresses a
common pain point: "spend forecasts per business unit and in total are still built
manually in spreadsheets".

Input : data/gold/gold_spend_monthly.csv   (produced by 01_generate_synthetic_data.py)
Output: data/gold/gold_spend_forecast.csv  (monthly forecast, 18 months ahead)

For every series we forecast we emit both the fitted history and the future so the
frontend can draw one continuous line with a confidence band:
    group_type  : 'total' | 'category' | 'business_unit'
    group_value : e.g. 'IT Hosting', 'Payments & Cards', '<Company> (total)'
    ds          : month (first of month)
    y           : actual spend (null for future months)
    yhat, yhat_lower, yhat_upper : forecast + 80% interval
    is_forecast : bool

The output CSV is committed to the repo and loaded into Unity Catalog by the bundle's
setup job, so Prophet is only needed locally when you regenerate the data.
"""
from __future__ import annotations

import warnings
from pathlib import Path

import pandas as pd

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from procurement.persona import TOTAL_LABEL  # noqa: E402

warnings.simplefilter("ignore")  # silence cmdstan / pandas future warnings for a clean demo run

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
GOLD = DATA_DIR / "gold"
HORIZON_MONTHS = 18
MIN_HISTORY_POINTS = 12  # guard: don't fit Prophet on tiny series


def _fit_one(history: pd.DataFrame, group_type: str, group_value: str) -> pd.DataFrame:
    """Fit Prophet on a single monthly series and return history+future rows."""
    from prophet import Prophet

    history = history.sort_values("ds")
    m = Prophet(
        yearly_seasonality=True,
        weekly_seasonality=False,
        daily_seasonality=False,
        interval_width=0.80,
        seasonality_mode="multiplicative",
    )
    m.fit(history[["ds", "y"]])
    future = m.make_future_dataframe(periods=HORIZON_MONTHS, freq="MS")
    fc = m.predict(future)[["ds", "yhat", "yhat_lower", "yhat_upper"]]

    out = fc.merge(history[["ds", "y"]], on="ds", how="left")
    out["group_type"] = group_type
    out["group_value"] = group_value
    out["is_forecast"] = out["y"].isna()
    # clip negatives that Prophet's interval can produce on noisy tails
    for c in ("yhat", "yhat_lower", "yhat_upper"):
        out[c] = out[c].clip(lower=0).round(2)
    return out[["group_type", "group_value", "ds", "y", "yhat", "yhat_lower", "yhat_upper", "is_forecast"]]


def _series(df: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    """Aggregate the long monthly table to a ds/y series for the given grouping."""
    g = df.groupby(keys, as_index=False)["spend_eur"].sum()
    return g.rename(columns={"transaction_date": "ds", "spend_eur": "y"})


def main() -> None:
    src = GOLD / "gold_spend_monthly.csv"
    if not src.exists():
        raise SystemExit(f"Missing {src}. Run 01_generate_synthetic_data.py first.")

    monthly = pd.read_csv(src, parse_dates=["transaction_date"])
    frames: list[pd.DataFrame] = []

    # 1) group total
    total = _series(monthly, ["transaction_date"])
    if len(total) >= MIN_HISTORY_POINTS:
        print(f"Forecasting: {TOTAL_LABEL}")
        frames.append(_fit_one(total, "total", TOTAL_LABEL))

    # 2) per category
    for cat, part in monthly.groupby("category"):
        s = _series(part, ["transaction_date"])
        if len(s) >= MIN_HISTORY_POINTS:
            print(f"Forecasting: category = {cat}")
            frames.append(_fit_one(s, "category", cat))

    # 3) per business unit
    for bu, part in monthly.groupby("business_unit_name"):
        s = _series(part, ["transaction_date"])
        if len(s) < MIN_HISTORY_POINTS:
            print(f"  skip BU (insufficient history): {bu}")
            continue
        print(f"Forecasting: business_unit = {bu}")
        frames.append(_fit_one(s, "business_unit", bu))

    result = pd.concat(frames, ignore_index=True)
    out = GOLD / "gold_spend_forecast.csv"
    result.to_csv(out, index=False)

    n_fc = int(result["is_forecast"].sum())
    print(f"\nWrote {out.relative_to(DATA_DIR.parent)}  "
          f"({len(result):,} rows across {result['group_value'].nunique()} series, "
          f"{n_fc:,} forecast rows, {HORIZON_MONTHS}-month horizon)")


if __name__ == "__main__":
    main()
