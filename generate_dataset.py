"""Synthetic forecast-vs-actual history for one consumer-goods planning client. Fixed seed, so it reproduces.

Shaped to Thorogood's public CPG case (TGCAS0002, Anaplan + Azure): a client that packs products into bulk,
variety and promotional packs for major national retailers, with sales, finance and manufacturing on one
planning process. https://www.thorogood.com/app/uploads/2019/07/TGCAS0002-CPG-Streamlining-a-Complex-Supply-Chain-with-Anaplan-and-Microsoft-Azure.pdf
Everything else (retailers, planner codes, volumes, costs, error sizes) is my assumption.
"""
import csv
import random
from pathlib import Path

SEED = 42
DATA = Path(__file__).parent / "data"
FAMILIES = {  # family: (base units a month, unit cost ₹, bias at 1 month ahead, extra bias per month ahead, noise)
    "Bulk pack": (2000, 180, 0.01, 0.00, 0.06),
    "Variety pack": (900, 240, -0.04, -0.01, 0.14),
    "Promotional pack": (1200, 150, 0.10, 0.06, 0.12),
}
SKUS = {"Bulk pack": ["Bulk 24-pack", "Bulk 48-pack"], "Variety pack": ["Variety 12-mix", "Variety 6-mix"],
        "Promotional pack": ["Promo bundle", "Promo gift pack"]}
RETAILERS = ["Retailer A", "Retailer B", "Retailer C", "Retailer D"]  # synthetic national retailers
MONTHS = [f"{y}-{m:02d}-01" for y, m in [(2025, 9), (2025, 10), (2025, 11)] + [(2025, 12)] + [(2026, m) for m in range(1, 12)]]
TARGETS = MONTHS[3:]  # Dec 2025 to Nov 2026: months with forecasts made 1, 2 and 3 months ahead
OVERRIDE_PLANNER, OVERRIDE = "P5", 0.12  # one planner code pushes promotional forecasts up


def generate() -> Path:
    rng = random.Random(SEED)
    DATA.mkdir(exist_ok=True)
    skus, actuals, forecasts = [], [], []
    combos = [(r, f) for r in RETAILERS for f in FAMILIES]
    for n, (retailer, family) in enumerate(combos):
        planner = f"P{n // 2 + 1}"  # 12 retailer × family combos, 2 per planner code
        base, cost, bias1, bias_step, noise = FAMILIES[family]
        for sku in SKUS[family]:
            line = f"L{len(skus) + 1:02d}"
            size = rng.uniform(0.7, 1.3)
            skus.append([line, sku, family, retailer, planner, cost, round(cost * 1.35)])
            promo_months = set(rng.sample(range(len(MONTHS)), 4)) if family == "Promotional pack" else set()
            for i, month in enumerate(MONTHS):
                season = 1 + 0.15 * (month[5:7] in ("10", "11", "12"))
                lift = 1.6 if i in promo_months else 1
                actual = max(0, round(base * size * season * lift * rng.gauss(1, 0.05)))
                actuals.append([line, month, actual])
                if month not in TARGETS:
                    continue
                for h in (1, 2, 3):
                    bias = bias1 + bias_step * (h - 1) + (OVERRIDE if planner == OVERRIDE_PLANNER and family == "Promotional pack" else 0)
                    made = MONTHS[i - h]
                    forecast = max(0, round(actual * (1 + bias + rng.gauss(0, noise + 0.03 * (h - 1)))))
                    forecasts.append([line, made, month, h, forecast])
    for name, header, rows in [
        ("skus", ["line_id", "sku", "family", "retailer", "planner", "unit_cost_inr", "unit_price_inr"], skus),
        ("actuals", ["line_id", "month", "actual_units"], actuals),
        ("forecasts", ["line_id", "made_month", "target_month", "horizon", "forecast_units"], forecasts),
    ]:
        with (DATA / f"{name}.csv").open("w", newline="") as f:
            csv.writer(f).writerows([header, *rows])
    return DATA / "forecasts.csv"


if __name__ == "__main__":
    print(f"wrote {generate()}")
