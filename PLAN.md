# Plan: grade forecast accuracy by planner and product

## Who uses it
- **Client side (customer view):** the client's finance manager in the monthly planning review. The Thorogood
  CPG case says finance must "quickly assess the financial viability of each order"; today nobody tells them
  how far off the forecast behind that order usually is.
- **Thorogood side (team view):** the planning delivery consultant who runs the Anaplan + Power BI model for the
  client and decides where to add a review step or a bias correction.

## The one question
Which product family's forecasts are least accurate, which forecast lines are most biased, and what does that
bias cost in stock?

## Data model (synthetic, fixed seed, shaped to the CPG case study)
- `skus.csv`: one row per forecast line = SKU × national retailer. Family (bulk, variety, promotional pack,
  the three pack types in the case), retailer (4 synthetic national retailers), planner code (P1–P6, no
  names), unit cost and unit order value in ₹.
- `forecasts.csv`: one row per line × planning cycle × horizon (1, 2, 3 months ahead). 12 monthly cycles.
- `actuals.csv`: units shipped per line per month.
- Planted patterns, so the analysis has something to find: promotional packs are over-forecast (optimism
  around promotions), and the bias grows with horizon; variety packs are noisy; bulk is steady; one planner
  code adds upward overrides on promotional lines.

## Analysis
- **SQL (8 named queries):** forecast/actual join by cycle; MAPE and bias by family; by horizon; monthly trend
  with LAG; top biased lines with RANK and the ₹ of excess stock; bias by planner (alphabetical, no ranking);
  retailer × family heatmap; running total of the worst line's excess stock.
- **Python / ML (`model/bias_check.py`):** a linear model predicts each forecast's signed % error from family,
  horizon and planner. Time split: train on the first 6 cycles, test on the last 6. Baseline: "no bias"
  (predict 0). If the model beats the baseline, the bias is systematic, so a correction can remove it. Report
  test MAPE before and after subtracting the learned bias.

## Prototype screen
One page. Customer view: the client's monthly forecast-accuracy review in a report window (Thorogood wordmark,
no logo file available): family and horizon filters, a line × cycle heatmap of % error, the three most biased
lines with ₹ impact and a one-line commentary for the finance review. Steps: open review → pick family →
flag the worst line. Team view: family MAPE and bias, error by horizon, planner bias (team-level guardrail),
the model check, and "Check the numbers".

## Three test scenarios (differ from the main data)
1. **Perfect forecasts:** forecast = actual → MAPE 0, bias 0, no line flagged.
2. **Uniform 20% over-forecast:** every forecast = 1.2 × actual → MAPE 20%, bias +20% for every family.
3. **Zero-actual month:** an actual of 0 must not divide by zero; that row is left out of MAPE and bias
   instead of turning them into infinity.

## Headline number
Forecast MAPE by product family for the last 6 cycles (1-month horizon), and the bias of the worst line, with its
excess-stock value in ₹. The exact values come from `helpers.py` runs and are filled in after the code runs.
