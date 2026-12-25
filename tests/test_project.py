import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from generate_dataset import generate  # noqa: E402
from helpers import load, queries, run  # noqa: E402
from model.bias_check import bias, frame, mape, run as run_model  # noqa: E402

needs_db = pytest.mark.skipif(not os.environ.get("DATABASE_URL") and not (Path(__file__).parent.parent / ".env").exists(),
                              reason="needs DATABASE_URL (Neon)")


def test_data_reproduces():
    assert generate().read_text() == generate().read_text()


def test_queries_are_named():
    assert queries(), "sql/queries.sql has no '-- name:' queries"


# The three test scenarios in PLAN.md, each different from the main data.
def test_perfect_forecasts_score_zero():
    assert mape([100, 250, 80], [100, 250, 80]) == 0 and bias([100, 250, 80], [100, 250, 80]) == 0


def test_uniform_over_forecast_is_bias_not_noise():
    actual = [100, 250, 80, 1200]
    assert mape([a * 1.2 for a in actual], actual) == pytest.approx(0.2)
    assert bias([a * 1.2 for a in actual], actual) == pytest.approx(0.2)
    assert bias([a * 0.8 for a in actual], actual) == pytest.approx(-0.2)


def test_zero_actual_month_is_left_out():
    assert mape([50, 110], [0, 100]) == pytest.approx(0.1)
    assert bias([50, 110], [0, 100]) == pytest.approx(0.1)


def test_correction_helps_only_where_bias_is_systematic():
    generate()
    m = run_model().set_index(["family", "horizon"])
    promo = m.loc[("Promotional pack", 1)]
    assert promo.corrected_mape_pct < promo.test_mape_pct - 3   # promotional over-forecast is predictable
    assert promo.model_mae_pct < promo.baseline_mae_pct
    assert m.loc[("Bulk pack", 1)].corrected_mape_pct == pytest.approx(m.loc[("Bulk pack", 1)].test_mape_pct, abs=1)


@needs_db
def test_every_query_runs_on_neon():
    generate()
    run_model()
    load()
    for name in queries():
        assert len(run(name)), f"{name} returned no rows"


@needs_db
def test_sql_mape_matches_python():
    generate()
    load()
    df = frame()
    recent = df[(df.horizon == 1) & (df.target_month >= "2026-06-01")]
    for _, row in run("family_accuracy").iterrows():
        g = recent[recent.family == row.family]
        assert float(row.mape_pct) == pytest.approx(100 * mape(g.forecast_units, g.actual_units), abs=0.05)
        assert float(row.bias_pct) == pytest.approx(100 * bias(g.forecast_units, g.actual_units), abs=0.05)
