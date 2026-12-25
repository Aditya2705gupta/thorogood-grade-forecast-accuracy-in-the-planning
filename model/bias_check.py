"""ML check: is the forecast error systematic (predictable from family, horizon and planner) or just noise?

Time split: train on the first 6 target months, test on the last 6 (Jun to Nov 2026), so the model never sees
the months it is graded on. Baseline: "no bias", i.e. predict a 0% error. If a linear model on family × horizon and
planner × family beats the baseline on the test months, the bias is systematic and a correction can remove it.
Writes data/bias_model.csv (one row per family × horizon), which helpers.py loads like the other CSVs.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

ROOT = Path(__file__).resolve().parent.parent
TEST_FROM = "2026-06-01"


def pct_errors(forecast, actual) -> np.ndarray:
    """(forecast - actual) / actual; NaN where actual is 0, so those months drop out of MAPE."""
    f, a = np.asarray(forecast, float), np.asarray(actual, float)
    return np.divide(f - a, a, out=np.full_like(a, np.nan), where=a != 0)


def mape(forecast, actual) -> float:
    return float(np.nanmean(np.abs(pct_errors(forecast, actual))))


def bias(forecast, actual) -> float:
    return float(np.nanmean(pct_errors(forecast, actual)))


def frame() -> pd.DataFrame:
    d = ROOT / "data"
    df = pd.read_csv(d / "forecasts.csv").merge(pd.read_csv(d / "actuals.csv"), left_on=["line_id", "target_month"],
                                                 right_on=["line_id", "month"]).merge(pd.read_csv(d / "skus.csv"), on="line_id")
    df["pe"] = pct_errors(df.forecast_units, df.actual_units)
    return df.dropna(subset=["pe"])


def features(df: pd.DataFrame) -> pd.DataFrame:
    return pd.get_dummies(df.family + " h" + df.horizon.astype(str)).join(pd.get_dummies(df.planner + " " + df.family)).astype(float)


def run() -> pd.DataFrame:
    df = frame()
    X = features(df)
    train, test = df.target_month < TEST_FROM, df.target_month >= TEST_FROM
    model = LinearRegression().fit(X[train], df.pe[train])
    df["pred"] = model.predict(X)
    df["corrected"] = df.forecast_units / (1 + df.pred)
    rows = []
    for (family, h), g in df[test].groupby(["family", "horizon"]):
        rows.append({
            "family": family, "horizon": h,
            "learned_bias_pct": round(100 * df[train & (df.family == family) & (df.horizon == h)].pred.mean(), 1),
            "test_bias_pct": round(100 * g.pe.mean(), 1),
            "baseline_mae_pct": round(100 * g.pe.abs().mean(), 1),          # predict 0% error
            "model_mae_pct": round(100 * (g.pe - g.pred).abs().mean(), 1),  # predict the learned bias
            "test_mape_pct": round(100 * mape(g.forecast_units, g.actual_units), 1),
            "corrected_mape_pct": round(100 * mape(g.corrected, g.actual_units), 1),
        })
    out = pd.DataFrame(rows)
    out.to_csv(ROOT / "data" / "bias_model.csv", index=False)
    return out


if __name__ == "__main__":
    print(run().to_string(index=False))
