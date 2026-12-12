"""A05.5 2026 extension: semester 2026-S1 (complete: Jan-Jun fuel prices + Eurostat 2026-S1) and public tariffs Jan-Oct 2026 (monthly, no aggregation)."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "scripts"))
from a055_lib import *
t0 = time.time()
TASK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
dem = pd.concat([panel("demand_it_monthly"), panel("demand_it_monthly_2026")], ignore_index=True)
dem = dem[dem.month <= "2026-06-01"]            # only complete semesters up to 2026-S1; 2026-S2 has no electricity value
x = pd.read_parquet(os.path.join(COMMON_OUT, "extracts", "electricity_2026.parquet")); x = x[x.geo == "IT"]
el = pd.read_parquet(os.path.join(COMMON_OUT, "mobility_country_quarterly.parquet")).query("iso3=='ITA'")[["semester_start", "elec_household_price_eur_kwh"]].drop_duplicates().rename(columns={"elec_household_price_eur_kwh": "elec_price_eur_kwh"})
e26 = pd.DataFrame({"semester_start": pd.to_datetime(x.period_start), "elec_price_eur_kwh": x.price_eur_kwh}); e26 = e26[e26.semester_start == "2026-01-01"]
el = pd.concat([el, e26], ignore_index=True); assert el.semester_start.is_unique
s = scenarios(semester_fuel(dem), el); assert len(s) == 15 and s.semester.iloc[-1] == "2026-S1"
write_csv(s[["semester", "semester_start", "price_eur_l_petrol", "price_eur_l_diesel", "elec_price_eur_kwh", "cost_petrol_eur_100km", "cost_diesel_eur_100km", "cost_bev_home_eur_100km", "diff_bev_minus_petrol_eur_100km", "diff_bev_minus_diesel_eur_100km", "break_even_elec_vs_petrol_eur_kwh", "break_even_elec_vs_diesel_eur_kwh"]], TASK, "cost_scenarios_extended.csv")
dem2 = pd.concat([panel("demand_it_monthly"), panel("demand_it_monthly_2026")], ignore_index=True)
pc = pd.read_parquet(os.path.join(COMMON_OUT, "extracts", "mimit_charging_exact_prices.parquet"))
pm = public_monthly(pc, dem2, "2025-01-01", "2026-10-01"); write_csv(pm, TASK, "public_charging_monthly_2025_2026.csv")
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(s.semester_start, s.cost_petrol_eur_100km, "o-", color=COL["petrol"], label="petrol"); ax.plot(s.semester_start, s.cost_diesel_eur_100km, "o-", color=COL["diesel"], label="diesel"); ax.plot(s.semester_start, s.cost_bev_home_eur_100km, "o-", color=COL["BEV"], label="BEV home")
ax.axvspan(pd.Timestamp("2026-01-01"), pd.Timestamp("2026-07-01"), color="#eeeeee"); ax.set_ylabel("EUR per 100 km"); ax.legend(frameon=False); ax.set_title("Energy cost per 100 km incl. 2026-S1 (shaded)")
save_fig(fig, TASK, "A05.5x26_fig01_cost_with_2026S1", s[["semester", "semester_start", "cost_petrol_eur_100km", "cost_diesel_eur_100km", "cost_bev_home_eur_100km"]], "MASE (2026 prices Jan-Jun); Eurostat 2026-S1", "Scenarios, not TCO.")
fig, ax = plt.subplots(figsize=(9, 3.8))
for c, ls in [("AC", ":"), ("DC", "--"), ("HPC", "-.")]: ax.plot(pm.month, pm[f"cost_bev_public_{c}_eur_100km"], ls, color=COL["BEV"], label=f"BEV public {c}")
ax.plot(pm.month, pm.cost_petrol_eur_100km, color=COL["petrol"], label="petrol"); ax.plot(pm.month, pm.cost_diesel_eur_100km, color=COL["diesel"], label="diesel")
ax.legend(frameon=False, fontsize=7, ncol=3); ax.set_ylabel("EUR per 100 km"); ax.set_title("Public charging (MIMIT mean tariff) vs fuel, monthly, Jan 2025-Oct 2026")
save_fig(fig, TASK, "A05.5x26_fig02_public_vs_fuel_monthly", pm, "MIMIT survey; MASE", "Tariff methods: printed labels (manual transcription) and printed text from 2026-09.")
write_json({"semesters": len(s), "last_semester": "2026-S1", "public_months": len(pm), "public_methods": pm.tariff_method.unique().tolist(), "2026-S2": "BLOCKED (no electricity value)"}, os.path.join(TASK, "outputs", "qa.json"))
run_manifest(TASK, "A05.5-ext2026", [os.path.join(COMMON_OUT, "demand_it_monthly_2026.parquet"), os.path.join(COMMON_OUT, "extracts", "electricity_2026.parquet")], "2019-S1..2026-S1; public 2025-01..2026-10", "as main", len(dem), len(s), t0)
pd.set_option("display.width", 250); print(s.iloc[-2:][["semester", "price_eur_l_petrol", "price_eur_l_diesel", "elec_price_eur_kwh", "cost_petrol_eur_100km", "cost_diesel_eur_100km", "cost_bev_home_eur_100km", "diff_bev_minus_petrol_eur_100km", "diff_bev_minus_diesel_eur_100km"]].round(3).to_string()); print(pm.iloc[[-2, -1]].round(2).T.to_string())
