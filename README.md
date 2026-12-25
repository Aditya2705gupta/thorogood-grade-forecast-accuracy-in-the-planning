# Promotional pack forecasts run 14% high: a monthly accuracy review for a CPG planning client

An independent project on **Thorogood**, built with public information by Aditya Gupta, B.Tech, NSUT.
It is not affiliated with or endorsed by Thorogood.

**Live prototype:** https://thorogood-grade-forecast-accuracy-i.vercel.app  ·  **Report:** [report/report.pdf](report/report.pdf)

> Synthetic data, generated to match public facts. Findings are illustrative, not the company's real numbers.

![Forecast error heatmap for promotional pack lines](report/heatmap.png)

## Problem

Thorogood implements planning on Anaplan, paired with Power BI for reporting
([webcast](https://www.thorogood.com/webcasts/powerful-cloud-pairings-anaplan-power-bi/)). In its consumer goods
case study, the client packs products into bulk, variety and promotional packs for major national retailers, and
the old process ran on a spreadsheet "that stretched to 41" columns. Thorogood's connected models gave sales,
finance and manufacturing shared real-time access and per-order financial viability
([TGCAS0002](https://www.thorogood.com/app/uploads/2019/07/TGCAS0002-CPG-Streamlining-a-Complex-Supply-Chain-with-Anaplan-and-Microsoft-Azure.pdf)).
The case measures success as connectedness and transparency. It does not say whether the forecasts got more
accurate, and nothing in the process reports how far off a forecast usually runs.

## The customer

The client's finance manager. Per the case study, they need to assess the financial viability of each order.
Their month:

1. A planner submits the forecast in the shared model.
2. Sales, finance and manufacturing plan on it.
3. Finance checks each order against the forecast and approves it.
4. **Where it hurts:** the forecast shows one number with no track record. A line that has run 30% high for
   five months looks exactly like one that has been right.
5. The month closes, and the extra stock shows up after the order is placed.

There is no public corpus of client reviews of Thorogood's work (RESEARCH.md found only employee reviews), so
this journey comes from the case study's own description of the workflow, not from quotes.

## Product thinking

- **Why this first:** a planning tool's value is the quality of its forecasts. Accuracy by family and line is
  the one view that changes behaviour: where to add a review, where to trust the model.
- **Success metric:** forecast MAPE by product family, tracked monthly. **Guardrail:** accuracy is reported at
  team level and by planner code, sorted by code, never as an individual league table.
- **Smallest version worth shipping:** one product family (promotional packs open first), the last 6 cycles,
  one screen.
- **Trade-off:** finer cuts (SKU × retailer × week) are more actionable but noisy on small volumes, so v1 stops
  at line × month and family.
- **Test next:** run the bias correction in shadow mode for three cycles (see Recommendations), then add
  variety packs once there is enough history to tell bias from noise.

## Business questions

- Which product family's forecasts miss most, and in which direction?
- Does the miss grow the further ahead the forecast is made?
- Which three forecast lines are most biased, and what did that cost in stock?
- Is the bias systematic enough that a correction would help, and where would it hurt?

## Findings

Last 6 monthly cycles (June to November 2026), forecasts made 1 month ahead, synthetic data.

1. **Promotional packs miss by 16.2%, bulk packs by 4.7%, variety packs by 10.2%.** The promotional bias is
   +14.3%, so nearly all of that miss is over-forecasting.
2. **The promotional miss grows with horizon:** 16.2% → 19.7% → 25.4% at 1, 2 and 3 months ahead.
3. **The worst line is Promo bundle at Retailer C: +33.1% bias, high in all 6 months, ₹5.6 lakh (₹5,61,450) of
   stock built above what sold.** The next two, Promo gift pack at Retailer B and at Retailer C, run +19.2%.
4. **Planner code P5's promotional lines run +26.1%,** against +7.4% to +12.3% for the other planner codes with
   promotional lines.
5. **The bias is systematic for promotions only.** A linear model trained on the first 6 months predicts the
   error on the last 6 better than "no bias" (mean error 11.0 vs 16.2 points). Removing the learned bias cuts
   promotional MAPE from 16.2% to 9.8%. For variety packs it makes MAPE worse (10.2% → 11.9%), so leave them.

![MAPE by family and months ahead](report/horizon.png)

## Recommendations

1. **Add a monthly accuracy review to the planning model, starting with promotional packs.** Owner: Thorogood's
   planning consultant with the client's FP&A lead. A forecast-vs-actual module plus one Power BI page (heatmap
   and the three most biased lines). Expected impact in this sample: the ₹5.6 lakh line is flagged in month 2,
   not after month 6. Test: run it for one quarter and count biased lines flagged before the next order.
2. **Trial a promotional bias correction in shadow mode.** Owner: the planning consultant. For three cycles keep
   the planner's forecast as the plan and log the corrected one beside it; adopt if the corrected MAPE wins in
   two of three months. In this sample it would cut promotional MAPE from 16.2% to 9.8%.
3. **Review overrides on the most biased planner code's promotional lines.** Owner: the client's sales planning
   lead. Ask what uplift assumption is behind them; report at team level.

## SQL queries

All in [sql/queries.sql](sql/queries.sql), run on Neon Postgres by `helpers.py`.

| Query | Purpose | Rows |
|---|---|---|
| `line_errors` | Forecast vs actual join by line and target month, with % error (the prototype's data) | 864 |
| `family_accuracy` | MAPE, bias and WAPE by family, last 6 cycles, 1 month ahead | 3 |
| `accuracy_by_horizon` | MAPE and bias by family × months ahead | 9 |
| `monthly_trend` | Family MAPE by month, with `LAG` change on the month before | 36 |
| `most_biased_lines` | `RANK` of lines by absolute bias, top 3, with excess stock ₹ and sales at risk ₹ | 3 |
| `planner_bias` | Bias and MAPE by planner code × family, sorted by code | 12 |
| `retailer_family_heatmap` | MAPE and bias by retailer × family (Tableau heatmap) | 12 |
| `worst_line_running_excess` | Running `SUM` of the worst line's excess stock by month | 6 |
| `model_check` | Output of `model/bias_check.py`: learned bias, MAPE before and after correction | 9 |

## Walkthrough

1. The dark band states the finding: promotional forecasts miss by 16.2% against 4.7% for bulk, and the worst
   line's bias is +33.1%. The flowchart shows today's process and the fix.
2. **Customer view** (default): the client finance manager's review in a Thorogood-built report window. Tap
   "Show the three most biased lines": the heatmap rows get flagged and the three lines appear with their
   bias, ₹ impact and a one-line note. Tap "Add the worst line to the finance review".
3. Choose "Today's report": the same month with only the forecast and order value. "Approve the order", then
   "Close the month": the leftover stock appears after the order.
4. Change "Product family" or "Forecast made": every number and cell recomputes from the 864 sample forecasts.
5. Flip to the **Thorogood team view**: MAPE by family, bias by planner code, and the model check with a
   "Correct it" or "Leave it" call per family. Change "Forecast made" to see the promotional bias grow.
6. "Check the numbers" links to the SQL lines and CSVs. "Guide me" walks all of this step by step.

## Tested with

`python -m pytest -q` runs 11 tests. The three scenarios from PLAN.md, each different from the main data:

| Scenario | Expected | Result |
|---|---|---|
| Perfect forecasts (forecast = actual) | MAPE 0, bias 0 | pass |
| Every forecast 20% high (and 20% low) | MAPE 20%, bias +20% (−20%) | pass |
| A month with 0 actual units | left out of MAPE and bias, no division by zero | pass |

Also: SQL family MAPE and bias match a pandas recomputation to 0.05 points; the correction must cut promotional
MAPE by more than 3 points and leave bulk within 1 point; every query returns rows on Neon; the data reproduces.

## How I used AI

Claude (in Claude Code) wrote the first drafts of `generate_dataset.py`, the SQL, `model/bias_check.py`, the
prototype and this README, and drafted the wording of the one-line note for each biased line (the numbers in
it are filled in from the data by the page). What I checked: the SQL against pandas (a test does it on every
run), the model's per-family table by hand, and the prototype's numbers against the query output. One
correction: in the first run the planted planner override went to planner code P4, which has no promotional
lines, so the pattern never appeared in the data. I moved it to P5 and re-ran everything.

## Decisions

- **Synthetic data.** Forecasts and actuals sit inside clients' private planning models, and no allowed public
  source publishes them. The shape (three pack families, national retailers, one shared process) comes from the
  case study; volumes, costs and error sizes are assumptions.
- **Planner codes, not names, sorted by code.** The idea's guardrail says no individual league table in v1. The
  planner cut stays (it is in the brief) but only as codes, shown for promotional packs, and never ranked.
- **Line = SKU × retailer, monthly.** Finer grain would be noisier; this is the v1 trade-off from the brief.
- **MAPE as the headline, WAPE alongside in SQL.** The brief asks for MAPE; WAPE is the check for small volumes.
- **₹ for money**, since the reader is in India; unit costs are assumptions.
- **Customer view is a report window, not a phone.** Thorogood has no consumer app; its clients see Power BI
  pages. No logo file was provided, so the bar shows the name "Thorogood" as text.
- **Font and accent.** RESEARCH.md does not describe Thorogood's site styling and the build has no web access,
  so the page uses the design master's Figtree and a neutral navy accent.
- **The review note is a template, not a live AI call.** No AI outputs were collected for this build, and a
  template with the numbers filled in can't invent a figure. A live LLM note is a next step.
- **Tableau** is specified in `tableau/dashboard_spec.md`; until Aditya publishes it, the README shows static charts
  made by `report/charts.py`.

## Limitations

- Synthetic data: the patterns were planted, so finding them shows the method works, not that a real client has
  them. Real numbers will differ.
- Excess stock assumes production follows the 1-month forecast exactly; real plans carry safety stock and
  minimum batches.
- The bias model is linear and trained on 6 months; real use needs more history and a check per retailer.
- No phone walk-through and no client reviews: the journey comes from the case study (see The customer).
- The note per line is a fixed template, so it can't explain causes; it points finance to the right question.

## Reproduce

Needs a Postgres connection string in `.env` as `DATABASE_URL` (a free Neon database works).

```bash
pip install -r requirements.txt
python generate_dataset.py      # writes data/*.csv (fixed seed)
python model/bias_check.py      # writes data/bias_model.csv (the ML check)
python helpers.py               # loads the CSVs into Postgres and runs every query in sql/queries.sql
python -m pytest -q
python report/charts.py         # optional: the two static charts
```
