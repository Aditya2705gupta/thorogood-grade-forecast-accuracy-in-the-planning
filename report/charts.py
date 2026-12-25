"""Static charts for the report and README (until the Tableau dashboard is published). Run from the project root."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from model.bias_check import frame  # noqa: E402

df = frame()
recent = df[df.target_month >= "2026-06-01"]
plt.rcParams.update({"font.family": "Helvetica", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})

# 1. Heatmap: promotional pack lines × month, 1 month ahead, signed % error
p = recent[(recent.horizon == 1) & (recent.family == "Promotional pack")]
grid = p.assign(label=p.sku + ", " + p.retailer).pivot(index="label", columns="target_month", values="pe") * 100
fig, ax = plt.subplots(figsize=(6.6, 3.2))
im = ax.imshow(grid.values, cmap="RdBu_r", vmin=-40, vmax=40, aspect="auto")
ax.set_xticks(range(len(grid.columns)), [m[:7] for m in grid.columns])
ax.set_yticks(range(len(grid.index)), grid.index)
for (i, j), v in __import__("numpy").ndenumerate(grid.values):
    ax.text(j, i, f"{v:+.0f}%", ha="center", va="center", fontsize=7.5, color="white" if abs(v) > 22 else "#1b2330")
ax.set_title("Promotional packs: forecast error by line and month (1 month ahead)", loc="left", fontsize=10)
ax.spines[:].set_visible(False)
fig.colorbar(im, ax=ax, label="% error (+ = too high)", shrink=.8)
fig.tight_layout()
fig.savefig(ROOT / "report" / "heatmap.png", dpi=200)

# 2. MAPE by family and months ahead
m = recent.groupby(["family", "horizon"]).pe.apply(lambda s: s.abs().mean() * 100).unstack()
fig, ax = plt.subplots(figsize=(6.6, 2.6))
for k, h in enumerate(m.columns):
    bars = ax.bar([i + (k - 1) * 0.26 for i in range(len(m))], m[h], 0.24, label=f"{h} month{'s' if h > 1 else ''} ahead",
                  color=["#c4cbd4", "#7d8a99", "#1b2330"][k])
    ax.bar_label(bars, fmt="%.1f", fontsize=7.5, padding=2)
ax.set_xticks(range(len(m)), m.index)
ax.set_ylabel("MAPE, %")
ax.set_title("The promotional miss grows the further ahead the forecast is made", loc="left", fontsize=10)
ax.legend(frameon=False, fontsize=8)
fig.tight_layout()
fig.savefig(ROOT / "report" / "horizon.png", dpi=200)
print("wrote report/heatmap.png, report/horizon.png")
