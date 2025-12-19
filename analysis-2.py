import pandas as pd
import matplotlib.pyplot as plt

# =========================
# PART 1 — Load House Price Index (RBNZ)
# =========================
RBNZ_XLSX = "data/rbnz_housingdata.xlsx"
HPI_SHEET = "HPI_houses_RD"

hpi_raw = pd.read_excel(
    RBNZ_XLSX,
    sheet_name=HPI_SHEET,
    skiprows=5,
    usecols=[1, 2],
    names=["quarter", "hpi"]
)

hpi = hpi_raw.dropna().copy()
hpi["date"] = pd.PeriodIndex(hpi["quarter"].astype(str), freq="Q").to_timestamp()
hpi["hpi"] = pd.to_numeric(hpi["hpi"], errors="coerce")
hpi = hpi.dropna().sort_values("date")

hpi["year"] = hpi["date"].dt.year
hpi_year = hpi.groupby("year", as_index=False).last()[["year", "hpi"]]

print("HPI year range:", hpi_year["year"].min(), "to", hpi_year["year"].max())
print(hpi_year.head())

# =========================
# PART 2 — Load Income Data (your CSV structure)
# =========================
income_raw = pd.read_csv("data/median_weekly_earnings.csv")

print("\nIncome raw columns:")
print(income_raw.columns.tolist())

# Your file uses these:
YEAR_COL = "Year as at June"
VALUE_COL = "Value"

# Basic clean
income_raw[YEAR_COL] = pd.to_numeric(income_raw[YEAR_COL], errors="coerce")
income_raw[VALUE_COL] = pd.to_numeric(income_raw[VALUE_COL], errors="coerce")
income_raw = income_raw.dropna(subset=[YEAR_COL, VALUE_COL])

# ---- Try to filter to "overall" category (best-effort) ----
def pick_overall(df, col, preferred_keywords):
    """Pick rows where df[col] contains any keyword (case-insensitive). If column missing, return df."""
    if col not in df.columns:
        return df
    s = df[col].astype(str).str.lower()
    mask = False
    for kw in preferred_keywords:
        mask = mask | s.str.contains(kw)
    filtered = df[mask]
    return filtered if len(filtered) > 0 else df  # if nothing matched, don't filter

# These columns exist in your CSV
income_f = income_raw.copy()

income_f = pick_overall(income_f, "Sex", ["both", "all"])
income_f = pick_overall(income_f, "Age group", ["all", "total"])
income_f = pick_overall(income_f, "Ethnic group", ["all", "total"])
income_f = pick_overall(income_f, "Income source", ["all", "total"])
income_f = pick_overall(income_f, "Measure", ["median", "mean", "average", "weekly", "earn"])

# If after filtering there are still multiple series, we take the most common combination
dim_cols = [c for c in ["Measure", "Income source", "Sex", "Age group", "Ethnic group"] if c in income_f.columns]
if dim_cols:
    combo_counts = income_f.groupby(dim_cols).size().sort_values(ascending=False)
    top_combo = combo_counts.index[0]
    if not isinstance(top_combo, tuple):
        top_combo = (top_combo,)
    combo_dict = dict(zip(dim_cols, top_combo))
    for c, v in combo_dict.items():
        income_f = income_f[income_f[c] == v]
    print("\n✅ Selected income series filters:")
    for c, v in combo_dict.items():
        print(f" - {c}: {v}")

# Make yearly income table
income_year = income_f.groupby(YEAR_COL, as_index=False)[VALUE_COL].mean()
income_year.columns = ["year", "weekly_income"]

# Convert to annual estimate
income_year["annual_income_est"] = income_year["weekly_income"] * 52

print("\nIncome year range:", income_year["year"].min(), "to", income_year["year"].max())
print(income_year.head())

# =========================
# PART 3 — Merge & Check
# =========================
df = pd.merge(hpi_year, income_year[["year", "annual_income_est"]], on="year", how="inner").sort_values("year")

print("\nMerged rows:", len(df))
print(df.head())

if len(df) == 0:
    print("\n❌ Merge produced 0 rows. This means HPI years and Income years don't overlap after filtering.")
    print("HPI years:", hpi_year["year"].min(), "-", hpi_year["year"].max())
    print("Income years:", income_year["year"].min(), "-", income_year["year"].max())
    print("\nTry printing unique values for dimensions to choose the right series:")
    for c in dim_cols:
        print(f"\nUnique {c}:")
        print(income_raw[c].dropna().astype(str).unique()[:30])
    raise SystemExit

# =========================
# PART 4 — Build indices
# =========================
base_hpi = df["hpi"].iloc[0]
base_income = df["annual_income_est"].iloc[0]

# Use indices to compare trends (avoids unit mismatch)
df["hpi_index"] = df["hpi"] / base_hpi * 100
df["income_index"] = df["annual_income_est"] / base_income * 100

# Affordability index:
# >100 means house prices have grown faster than income
df["affordability_index"] = df["hpi_index"] / df["income_index"] * 100


# =========================
# PART 5 — Plot 3 charts
# =========================
plt.figure(figsize=(10,4))
plt.plot(df["year"], df["hpi_index"])
plt.title("NZ House Price Index (Annual, Base=100)")
plt.xlabel("Year")
plt.ylabel("HPI Index")
plt.grid(True, linestyle="--", alpha=0.6)
plt.tight_layout()
plt.savefig("output/1_house_price_index.png", dpi=220)
plt.show()

plt.figure(figsize=(10,4))
plt.plot(df["year"], df["income_index"])
plt.title("NZ Income Index (Annual Estimate, Base=100)")
plt.xlabel("Year")
plt.ylabel("Income Index")
plt.grid(True, linestyle="--", alpha=0.6)
plt.tight_layout()
plt.savefig("output/2_income_index.png", dpi=220)
plt.show()

plt.figure(figsize=(10,4))
plt.plot(df["year"], df["affordability_index"])
plt.title("NZ Housing Affordability Index (Higher = Less Affordable)")
plt.xlabel("Year")
plt.ylabel("Affordability Index")
plt.grid(True, linestyle="--", alpha=0.6)
plt.tight_layout()
plt.savefig("output/3_affordability_index.png", dpi=220)
plt.show()

df.to_csv("output/final_merged_yearly.csv", index=False)
print("\n✅ Done! Charts + final_merged_yearly.csv saved in output/")
