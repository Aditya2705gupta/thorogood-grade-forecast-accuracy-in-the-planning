-- Every query starts with "-- name: <query_name>". helpers.py runs them by name.
-- Postgres (Neon). helpers.py sets the search_path to this project's schema, so use bare table names.
-- pct_error = (forecast - actual) / actual. MAPE = average of |pct_error|. Bias = average of pct_error (+ = over-forecast).
-- "Last 6 cycles" = target months Jun to Nov 2026. A month with 0 actual units has no pct_error and is left out of MAPE.

-- name: line_errors
SELECT s.line_id, s.sku, s.family, s.retailer, s.planner, s.unit_cost_inr, s.unit_price_inr,
       f.target_month::date AS target_month, f.horizon, f.forecast_units, a.actual_units,
       ROUND((f.forecast_units - a.actual_units)::numeric / NULLIF(a.actual_units, 0), 4) AS pct_error
FROM forecasts f
JOIN actuals a ON a.line_id = f.line_id AND a.month = f.target_month
JOIN skus s ON s.line_id = f.line_id
ORDER BY s.line_id, f.target_month, f.horizon;

-- name: family_accuracy
WITH fa AS (
  SELECT s.family, f.forecast_units - a.actual_units AS err, a.actual_units AS act,
         (f.forecast_units - a.actual_units)::numeric / NULLIF(a.actual_units, 0) AS pe
  FROM forecasts f JOIN actuals a ON a.line_id = f.line_id AND a.month = f.target_month
  JOIN skus s ON s.line_id = f.line_id
  WHERE f.horizon = 1 AND f.target_month::date >= DATE '2026-06-01'
)
SELECT family, COUNT(*) AS forecasts,
       ROUND(100 * AVG(ABS(pe)), 1) AS mape_pct,
       ROUND(100 * AVG(pe), 1) AS bias_pct,
       ROUND(100.0 * SUM(ABS(err)) / SUM(act), 1) AS wape_pct
FROM fa GROUP BY family ORDER BY mape_pct DESC;

-- name: accuracy_by_horizon
WITH fa AS (
  SELECT s.family, f.horizon, (f.forecast_units - a.actual_units)::numeric / NULLIF(a.actual_units, 0) AS pe
  FROM forecasts f JOIN actuals a ON a.line_id = f.line_id AND a.month = f.target_month
  JOIN skus s ON s.line_id = f.line_id
  WHERE f.target_month::date >= DATE '2026-06-01'
)
SELECT family, horizon, ROUND(100 * AVG(ABS(pe)), 1) AS mape_pct, ROUND(100 * AVG(pe), 1) AS bias_pct
FROM fa GROUP BY family, horizon ORDER BY family, horizon;

-- name: monthly_trend
WITH m AS (
  SELECT s.family, f.target_month::date AS month,
         ROUND(100 * AVG(ABS((f.forecast_units - a.actual_units)::numeric / NULLIF(a.actual_units, 0))), 1) AS mape_pct
  FROM forecasts f JOIN actuals a ON a.line_id = f.line_id AND a.month = f.target_month
  JOIN skus s ON s.line_id = f.line_id
  WHERE f.horizon = 1
  GROUP BY s.family, f.target_month
)
SELECT family, month, mape_pct,
       mape_pct - LAG(mape_pct) OVER (PARTITION BY family ORDER BY month) AS change_vs_last_month
FROM m ORDER BY family, month;

-- name: most_biased_lines
WITH line AS (
  SELECT s.line_id, s.sku, s.family, s.retailer, s.planner,
         ROUND(100 * AVG((f.forecast_units - a.actual_units)::numeric / NULLIF(a.actual_units, 0)), 1) AS bias_pct,
         ROUND(100 * AVG(ABS((f.forecast_units - a.actual_units)::numeric / NULLIF(a.actual_units, 0))), 1) AS mape_pct,
         SUM(GREATEST(f.forecast_units - a.actual_units, 0) * s.unit_cost_inr) AS excess_stock_inr,
         SUM(GREATEST(a.actual_units - f.forecast_units, 0) * s.unit_price_inr) AS sales_at_risk_inr
  FROM forecasts f JOIN actuals a ON a.line_id = f.line_id AND a.month = f.target_month
  JOIN skus s ON s.line_id = f.line_id
  WHERE f.horizon = 1 AND f.target_month::date >= DATE '2026-06-01'
  GROUP BY s.line_id, s.sku, s.family, s.retailer, s.planner
), ranked AS (
  SELECT *, RANK() OVER (ORDER BY ABS(bias_pct) DESC, line_id) AS bias_rank FROM line
)
SELECT * FROM ranked WHERE bias_rank <= 3 ORDER BY bias_rank;

-- name: planner_bias
-- Planner codes, not names, sorted by code: this is for coaching, not a league table.
SELECT s.planner, s.family, COUNT(*) AS forecasts,
       ROUND(100 * AVG((f.forecast_units - a.actual_units)::numeric / NULLIF(a.actual_units, 0)), 1) AS bias_pct,
       ROUND(100 * AVG(ABS((f.forecast_units - a.actual_units)::numeric / NULLIF(a.actual_units, 0))), 1) AS mape_pct
FROM forecasts f JOIN actuals a ON a.line_id = f.line_id AND a.month = f.target_month
JOIN skus s ON s.line_id = f.line_id
WHERE f.horizon = 1 AND f.target_month::date >= DATE '2026-06-01'
GROUP BY s.planner, s.family ORDER BY s.planner, s.family;

-- name: retailer_family_heatmap
SELECT s.retailer, s.family,
       ROUND(100 * AVG(ABS((f.forecast_units - a.actual_units)::numeric / NULLIF(a.actual_units, 0))), 1) AS mape_pct,
       ROUND(100 * AVG((f.forecast_units - a.actual_units)::numeric / NULLIF(a.actual_units, 0)), 1) AS bias_pct
FROM forecasts f JOIN actuals a ON a.line_id = f.line_id AND a.month = f.target_month
JOIN skus s ON s.line_id = f.line_id
WHERE f.horizon = 1 AND f.target_month::date >= DATE '2026-06-01'
GROUP BY s.retailer, s.family ORDER BY s.retailer, s.family;

-- name: worst_line_running_excess
WITH worst AS (
  SELECT f.line_id
  FROM forecasts f JOIN actuals a ON a.line_id = f.line_id AND a.month = f.target_month
  WHERE f.horizon = 1 AND f.target_month::date >= DATE '2026-06-01'
  GROUP BY f.line_id
  ORDER BY ABS(AVG((f.forecast_units - a.actual_units)::numeric / NULLIF(a.actual_units, 0))) DESC, f.line_id
  LIMIT 1
)
SELECT f.line_id, f.target_month::date AS month,
       GREATEST(f.forecast_units - a.actual_units, 0) * s.unit_cost_inr AS excess_stock_inr,
       SUM(GREATEST(f.forecast_units - a.actual_units, 0) * s.unit_cost_inr) OVER (ORDER BY f.target_month) AS running_excess_inr
FROM forecasts f JOIN worst w ON w.line_id = f.line_id
JOIN actuals a ON a.line_id = f.line_id AND a.month = f.target_month
JOIN skus s ON s.line_id = f.line_id
WHERE f.horizon = 1 AND f.target_month::date >= DATE '2026-06-01'
ORDER BY month;

-- name: model_check
-- Written by model/bias_check.py: learned bias per family and horizon, and test MAPE before and after correcting it.
SELECT * FROM bias_model ORDER BY family, horizon;
