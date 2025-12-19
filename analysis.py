import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

# =========================
# 1) Load RBNZ HPI data
# =========================
RBNZ_XLSX = "data/rbnz_housingdata.xlsx"
SHEET = "HPI_houses_RD"

# This file has header notes; real data starts after some rows.
# For your uploaded file, skiprows=5 and the useful columns are [1,2].
hpi_raw = pd.read_excel(
    RBNZ_XLSX,
    sheet_name=SHEET,
    skiprows=5,
    usecols=[1, 2],
    names=["quarter", "hpi"]
)

# =========================
# 2) Clean
# =========================
hpi = hpi_raw.dropna().copy()

# quarter values look like 1962Q2 / 1963Q1 etc.
# Convert to a timestamp (start of quarter).
hpi["date"] = pd.PeriodIndex(hpi["quarter"].astype(str), freq="Q").to_timestamp()

hpi["hpi"] = pd.to_numeric(hpi["hpi"], errors="coerce")
hpi = hpi.dropna().sort_values("date")

# Determine coverage for labeling
start_q = hpi["quarter"].iloc[0]
end_q = hpi["quarter"].iloc[-1]
start_date = hpi["date"].iloc[0].date()
end_date = hpi["date"].iloc[-1].date()

print("Cleaned HPI data:")
print(hpi.head())
print(hpi.tail())

# =========================
# 3) Plot (improved)
# =========================
fig, ax = plt.subplots(figsize=(10, 5))

ax.plot(hpi["date"], hpi["hpi"])

# Titles + labels
ax.set_title("New Zealand House Price Index (RBNZ) — Detached Houses (RD)")
ax.set_xlabel("Year")
ax.set_ylabel("House Price Index (Index)")

# Grid for readability
ax.grid(True, which="major", linestyle="--", linewidth=0.6, alpha=0.6)

# Format y-axis as plain numbers (no scientific notation)
ax.ticklabel_format(axis="y", style="plain")
ax.yaxis.set_major_formatter(mtick.StrMethodFormatter("{x:,.0f}"))

# Add a clear data coverage note (this answers your 2020 question)
coverage_note = f"Data coverage: {start_q} ({start_date}) to {end_q} ({end_date})"
ax.text(
    0.01, 0.02,
    coverage_note,
    transform=ax.transAxes,
    fontsize=9,
    verticalalignment="bottom"
)

# Optional: mark the latest point
latest_x = hpi["date"].iloc[-1]
latest_y = hpi["hpi"].iloc[-1]
ax.scatter([latest_x], [latest_y], s=25)
ax.annotate(
    f"Latest: {end_q}\nHPI={latest_y:,.0f}",
    xy=(latest_x, latest_y),
    xytext=(10, 10),
    textcoords="offset points",
    fontsize=9
)

plt.tight_layout()
plt.savefig("output/house_price_trend.png", dpi=220)
plt.show()

print("✅ Saved: output/house_price_trend.png")
print("✅ Coverage note:", coverage_note)
