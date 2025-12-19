import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio
from pathlib import Path

# ---------- paths ----------
RBNZ_XLSX = "data/rbnz_housingdata.xlsx"
HPI_SHEET = "HPI_houses_RD"
INCOME_CSV = "data/median_weekly_earnings.csv"

SITE_DIR = Path("site")
PLOTS_DIR = SITE_DIR / "plots"
PLOTS_DIR.mkdir(parents=True, exist_ok=True)

# ---------- load HPI (NZ) ----------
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

# annualize (last quarter each year)
hpi["year"] = hpi["date"].dt.year
hpi_year = hpi.groupby("year", as_index=False).last()[["year", "hpi"]]

# ---------- load income (your CSV structure) ----------
income_raw = pd.read_csv(INCOME_CSV)

YEAR_COL = "Year as at June"
VALUE_COL = "Value"

income_raw[YEAR_COL] = pd.to_numeric(income_raw[YEAR_COL], errors="coerce")
income_raw[VALUE_COL] = pd.to_numeric(income_raw[VALUE_COL], errors="coerce")
income_raw = income_raw.dropna(subset=[YEAR_COL, VALUE_COL])

# best-effort select an "overall" series
def pick_overall(df, col, keywords):
    if col not in df.columns:
        return df
    s = df[col].astype(str).str.lower()
    mask = False
    for kw in keywords:
        mask = mask | s.str.contains(kw)
    filtered = df[mask]
    return filtered if len(filtered) > 0 else df

income_f = income_raw.copy()
income_f = pick_overall(income_f, "Sex", ["both", "all"])
income_f = pick_overall(income_f, "Age group", ["all", "total"])
income_f = pick_overall(income_f, "Ethnic group", ["all", "total"])
income_f = pick_overall(income_f, "Income source", ["all", "total"])
income_f = pick_overall(income_f, "Measure", ["median", "mean", "average", "weekly", "earn"])

dim_cols = [c for c in ["Measure", "Income source", "Sex", "Age group", "Ethnic group"] if c in income_f.columns]
if dim_cols:
    combo_counts = income_f.groupby(dim_cols).size().sort_values(ascending=False)
    top_combo = combo_counts.index[0]
    if not isinstance(top_combo, tuple):
        top_combo = (top_combo,)
    combo_dict = dict(zip(dim_cols, top_combo))
    for c, v in combo_dict.items():
        income_f = income_f[income_f[c] == v]

income_year = income_f.groupby(YEAR_COL, as_index=False)[VALUE_COL].mean()
income_year.columns = ["year", "weekly_income_proxy"]
income_year["annual_proxy"] = income_year["weekly_income_proxy"] * 52

# ---------- merge ----------
df = pd.merge(hpi_year, income_year[["year", "annual_proxy"]], on="year", how="inner").sort_values("year")
if df.empty:
    raise RuntimeError("Merged df is empty. HPI years and income years do not overlap after filtering.")

# ---------- re-index ----------
base_hpi = df["hpi"].iloc[0]
base_inc = df["annual_proxy"].iloc[0]

df["hpi_index"] = df["hpi"] / base_hpi * 100
df["income_index"] = df["annual_proxy"] / base_inc * 100
df["affordability_index"] = df["hpi_index"] / df["income_index"] * 100

start_year = int(df["year"].min())
end_year = int(df["year"].max())

# ---------- helper: save plotly div ----------
def save_plot(fig, filename):
    html = pio.to_html(fig, full_html=False, include_plotlyjs="cdn")
    (PLOTS_DIR / filename).write_text(html, encoding="utf-8")

# ---------- fig 1: HPI index ----------
fig1 = go.Figure()
fig1.add_trace(go.Scatter(x=df["year"], y=df["hpi_index"], mode="lines+markers", name="HPI Index"))
fig1.add_vline(x=2008, line_dash="dash", annotation_text="GFC (2008)", annotation_position="top left")
fig1.update_layout(
    title=f"NZ House Price Index (Annual, Base=100) — {start_year}–{end_year}",
    xaxis_title="Year",
    yaxis_title="Index (Base=100)",
    hovermode="x unified",
)
save_plot(fig1, "01_hpi_index.html")

# ---------- fig 2: Income index ----------
fig2 = go.Figure()
fig2.add_trace(go.Scatter(x=df["year"], y=df["income_index"], mode="lines+markers", name="Income Index"))
fig2.add_vline(x=2008, line_dash="dash", annotation_text="GFC (2008)", annotation_position="top left")
fig2.update_layout(
    title=f"Income Trend (Annual, Base=100) — {start_year}–{end_year}",
    xaxis_title="Year",
    yaxis_title="Index (Base=100)",
    hovermode="x unified",
)
save_plot(fig2, "02_income_index.html")

# ---------- fig 3: Affordability ----------
fig3 = go.Figure()
fig3.add_trace(go.Scatter(x=df["year"], y=df["affordability_index"], mode="lines+markers", name="Affordability"))
fig3.add_hline(y=100, line_dash="dot", annotation_text="=100 (prices grew same as income)", annotation_position="top left")
fig3.add_vline(x=2008, line_dash="dash", annotation_text="GFC (2008)", annotation_position="top left")
fig3.update_layout(
    title=f"Housing Affordability Index (Higher = Less Affordable) — {start_year}–{end_year}",
    xaxis_title="Year",
    yaxis_title="Affordability Index",
    hovermode="x unified",
)
save_plot(fig3, "03_affordability.html")

# ---------- fig 4: HPI vs Income (same chart) ----------
fig4 = go.Figure()
fig4.add_trace(go.Scatter(x=df["year"], y=df["hpi_index"], mode="lines+markers", name="HPI Index"))
fig4.add_trace(go.Scatter(x=df["year"], y=df["income_index"], mode="lines+markers", name="Income Index"))
fig4.add_vline(x=2008, line_dash="dash", annotation_text="GFC (2008)", annotation_position="top left")
fig4.update_layout(
    title=f"House Prices vs Income (Both Base=100) — {start_year}–{end_year}",
    xaxis_title="Year",
    yaxis_title="Index (Base=100)",
    hovermode="x unified",
)
save_plot(fig4, "04_hpi_vs_income.html")

# save merged table for transparency
OUT_TABLE = PLOTS_DIR / "final_yearly_table.csv"
df.to_csv(OUT_TABLE, index=False)

print("✅ Generated Plotly charts in site/plots/")
print("✅ Saved table:", OUT_TABLE)
print("Coverage:", start_year, "to", end_year)
