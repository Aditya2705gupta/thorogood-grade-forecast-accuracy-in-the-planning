# Tableau dashboard spec: forecast accuracy review

Aditya publishes this on Tableau Public from the extracts in `data/` (synthetic).

## Data source
- `forecasts.csv` joined to `actuals.csv` on `line_id` = `line_id` and `target_month` = `month` (inner).
- Joined to `skus.csv` on `line_id`.
- Calculated fields:
  - `Pct error` = `([forecast_units] - [actual_units]) / IIF([actual_units] = 0, NULL, [actual_units])`
  - `Abs pct error` = `ABS([Pct error])`
  - `Excess stock ₹` = `MAX([forecast_units] - [actual_units], 0) * [unit_cost_inr]`
  - `Line` = `[sku] + ", " + [retailer]`
- Data source filter: `target_month` ≥ 1 Jun 2026 (last 6 cycles).

## Sheets
1. **Heatmap:** Rows `Line`, Columns `MONTH(target_month)`, Colour `AVG(Pct error)` (diverging red-blue, centred
   at 0, range ±40%), Label `AVG(Pct error)` as +0%. Filters: `family`, `horizon`.
2. **Family MAPE:** bar, Rows `family`, Columns `AVG(Abs pct error)`, sorted descending. Filter `horizon`.
3. **Horizon:** grouped bar, Columns `family` and `horizon`, Rows `AVG(Abs pct error)`.
4. **Most biased lines:** table, Rows `Line`, `planner`; Text `AVG(Pct error)`, `SUM(Excess stock ₹)`. Top 3 by
   `ABS(AVG(Pct error))`. Filter `horizon` = 1.

## Dashboard layout
- Top: one number, promotional pack MAPE (16.2% at 1 month ahead), with bulk (4.7%) beside it.
- Left two thirds: the heatmap. Right third: most biased lines, then family MAPE.
- Bottom: horizon chart. Filters `family` (default Promotional pack) and `horizon` (default 1) apply to all sheets.

## Click steps
1. Connect → Text file → `forecasts.csv`; drag in `actuals.csv` and `skus.csv` and set the joins above.
2. Create the four calculated fields; add the data source filter on `target_month`.
3. Build each sheet as listed; set the heatmap palette to Red-Blue Diverging, reversed, centre 0.
4. New dashboard 1200 × 800; place sheets as in the layout; use the `family` and `horizon` filters on all sheets.
5. Check: Promotional pack, horizon 1 shows MAPE 16.2%; Promo bundle, Retailer C shows +33.1% and ₹5,61,450.

## Published link
Not published yet.
