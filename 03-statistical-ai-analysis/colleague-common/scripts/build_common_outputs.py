"""Ecobonus calendar, coverage, data dictionary, source manifest, coverage heatmap and missingness figure."""
import os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from wds_utils import *

t0 = time.time()
EX = os.path.join(COMMON_OUT, "extracts")
CD = os.path.join(ROOT, "colleague-common")

# ---- Ecobonus calendar: 3 events fixed from documented dates in policy_events/incentive_terms (before any registration analysis)
pe = pd.read_parquet(os.path.join(EX, "policy_events.parquet")); pe = pe[pe.program_code == "MIMIT_ECOBONUS"].set_index("event_code"); assert pe.index.is_unique
terms = pd.read_parquet(os.path.join(EX, "incentive_terms.parquet"))
spec = [  # event_id, legal event_code, first term applies_from used for effectiveness when effective_date is missing, condition text
 ("ECO2020_DL104", "DL_20200814_104", "2020-08-15",
  "Art. 74(1) DL 104/2020: additional EUR 1000 (EUR 2000 with scrappage) on top of the Law 145/2018 grant for CO2 0-60 g/km (seller discount >= same amount); new 61-90/91-110 g/km bands (EUR 750-1750)"),
 ("ECO2022_DPCM", "DPCM_20220406", "2022-05-16",
  "DPCM 6 Apr 2022 art. 2: M1 new CO2 0-20 EUR 3000 base (+2000 scrappage below Euro 5); CO2 21-60 EUR 2000 base (+2000 scrappage); 61-135 EUR 2000 only with scrappage; price cap EUR 35000"),
 ("ECO2024_DPCM", "DPCM_20240520", "2024-05-25",
  "DPCM 20 May 2024 art. 2: M1 new CO2 0-20 EUR 6000 base (+3000-5000 scrappage Euro 0-4); CO2 21-60 EUR 4000 base (+1500-4000 scrappage); 61-135 EUR 1500-3000 with scrappage; price cap EUR 35000"),
]
rows = []
for eid, code, applies, cond in spec:
    r = pe.loc[code]
    t = terms[(terms.program_code == "MIMIT_ECOBONUS") & (terms.event_title == r.event_title)]
    rows.append(dict(event_id=eid, program_code=r.program_code, legal_event_code=code, event_title=r.event_title,
        announced_date=r.announced_date, enacted_date=r.enacted_date, effective_date=r.effective_date,
        applies_from_terms=pd.Timestamp(applies).date(), public_known_date=r.public_known_date,
        public_date_basis=r.public_date_basis,
        opening_date=pd.NaT, opening_date_status="MISSING_NOT_VERIFIED_IN_DB",
        exhaustion_date=pd.NaT, exhaustion_date_status="MISSING_NOT_VERIFIED_IN_DB",
        t0_month=pd.Timestamp(applies).replace(day=1).date(),
        exposure_fraction_first_month=round((pd.Timestamp(applies).days_in_month - pd.Timestamp(applies).day + 1) / pd.Timestamp(applies).days_in_month, 3),
        conditions_summary=cond, n_terms_rows_for_event=len(t),
        source_snapshot_sha256=r.source_snapshot_sha256, date_evidence_sha256=r.date_evidence_sha256))
cal = pd.DataFrame(rows)
assert cal.event_id.is_unique
cal.to_csv(os.path.join(COMMON_OUT, "ecobonus_event_calendar.csv"), index=False, date_format="%Y-%m-%d")

# ---- Coverage
dm = panel("demand_it_monthly"); mm = panel("mobility_country_monthly"); mq = panel("mobility_country_quarterly")
un = pd.read_parquet(os.path.join(EX, "unrae_monthly_ev_counts.parquet"))
un = un[(un.period_start >= "2019-01-01") & (un.period_start < "2026-01-01")].drop_duplicates(["period_start", "drivetrain", "registrations"])
un["period_start"] = pd.to_datetime(un.period_start)
cov = []
def add(panel_name, df, key, keycols, cols, freq):
    exp = df[key].nunique()
    for c in cols:
        for g, sub in (df.groupby(keycols[0]) if keycols else [("all", df)]):
            v = sub[sub[c].notna()]
            cov.append(dict(panel=panel_name, variable=c, group=g, frequency=freq, n_rows=len(sub), n_valid=len(v),
                            pct_missing=round(100 * (1 - len(v) / len(sub)), 2),
                            first_period=v[key].min().date() if len(v) else None, last_period=v[key].max().date() if len(v) else None))
add("demand_it_monthly", dm, "month", ["fuel"], ["consumption_tonnes", "mase_retail_price_eur_l", "mase_net_price_eur_l", "mase_excise_eur_l", "mimit_price_eur_l"], "month")
add("mobility_country_monthly", mm, "month", ["iso3"], ["all_registrations", "bev_registrations", "phev_registrations", "bev_share_pct", "phev_share_pct", "ev_share_pct", "mase_retail_petrol_eur_l", "mase_retail_diesel_eur_l", "ob_petrol_with_tax_eur_l", "ob_diesel_with_tax_eur_l", "ob_petrol_without_tax_eur_l", "ob_diesel_without_tax_eur_l"], "month")
add("mobility_country_quarterly", mq, "quarter", ["iso3"], ["bev_registrations", "charging_ac_points", "charging_dc_points", "charging_dc_share_pct", "elec_household_price_eur_kwh"], "quarter")
for dt, g in un.groupby("drivetrain"):
    cov.append(dict(panel="unrae_extract", variable="registrations", group=dt, frequency="month", n_rows=84, n_valid=g.period_start.nunique(),
                    pct_missing=round(100 * (1 - g.period_start.nunique() / 84), 2), first_period=g.period_start.min().date(), last_period=g.period_start.max().date()))
cov = pd.DataFrame(cov); cov.to_csv(os.path.join(COMMON_OUT, "coverage.csv"), index=False)

# ---- Heatmap period x variable (monthly availability; quarterly series shown at quarter start months)
months = pd.date_range("2019-01-01", "2025-12-01", freq="MS")
H = []
for f in ["petrol", "diesel"]:
    s = dm[dm.fuel == f].set_index("month")
    for c in ["consumption_tonnes", "mase_retail_price_eur_l", "mimit_price_eur_l"]:
        H.append((f"{c} [{f}]", s[c].reindex(months).notna()))
for iso in ["ITA", "DEU", "FRA", "ESP"]:
    s = mm[mm.iso3 == iso].set_index("month")
    H.append((f"ember_bev_share_pct [{iso}]", s["bev_share_pct"].reindex(months).notna()))
    q = mq[mq.iso3 == iso].set_index("quarter")["charging_total_points"].notna()
    qm = pd.Series([bool(q.get(m, False)) if m.month in (1, 4, 7, 10) else np.nan for m in months], index=months)
    H.append((f"eafo_charging_points (quarter-end) [{iso}]", qm))
for dt in ["Battery electric", "Plug-in hybrid"]:
    g = un[un.drivetrain == dt].set_index("period_start")["registrations"]
    H.append((f"unrae_{dt.lower().replace(' ', '_')} [ITA]", g.reindex(months).notna()))
H.append(("household_electricity_eur_kwh (semester) [all]", pd.Series(True, index=months)))
hd = pd.DataFrame({k: v.astype(float) for k, v in H}).T
long = hd.reset_index().melt(id_vars="index", var_name="month", value_name="available").rename(columns={"index": "variable"})
fig, ax = plt.subplots(figsize=(11, 5.5))
ax.imshow(hd.values, aspect="auto", cmap="Greens", vmin=0, vmax=1.3, interpolation="nearest")
ax.set_yticks(range(len(hd))); ax.set_yticklabels(hd.index, fontsize=7)
ax.set_xticks(range(0, 84, 12)); ax.set_xticklabels([m.year for m in months[::12]]); ax.grid(False)
ax.set_title("Coverage of analysis variables by month, 2019-2025 (green = observed, white = missing, blank = not a quarter start)")
save_fig(fig, CD, "coverage_heatmap", long.assign(unit="available=1/0"), source="WDS analytical DB panels", note="Quarterly stocks only shown at quarter-start months; never turned into monthly observations.")
os.makedirs(os.path.join(CD, "outputs", "chart_data"), exist_ok=True)
long.to_csv(os.path.join(CD, "outputs", "chart_data", "coverage_heatmap.csv"), index=False)

# ---- Missingness bar
mb = cov.groupby(["panel", "variable"]).apply(lambda g: pd.Series({"pct_missing": 100 * (1 - g.n_valid.sum() / g.n_rows.sum()), "n_rows": g.n_rows.sum()}), include_groups=False).reset_index()
mb["label"] = mb.panel.str.replace("mobility_country_", "mob_") + ": " + mb.variable
mb = mb.sort_values("pct_missing")
fig, ax = plt.subplots(figsize=(8, 6))
ax.barh(mb.label, mb.pct_missing, color="#c0392b"); ax.set_xlabel("% rows missing (all groups pooled)")
ax.set_title("Missingness by variable (price columns exist for Italy only; EAFO stock from 2020Q1, FRA from 2021Q2)")
save_fig(fig, CD, "missingness_by_variable", mb, source="coverage.csv", note="Missing means not observed; never zero.")
mb.to_csv(os.path.join(CD, "outputs", "chart_data", "missingness_by_variable.csv"), index=False)

# ---- Data dictionary
dd = [
 ("demand_it_monthly","month","date","YYYY-MM-01","Month start","key"),
 ("demand_it_monthly","fuel","str","","petrol (petrol_auto_total) / diesel (diesel_motors)","key"),
 ("demand_it_monthly","consumption_tonnes","float","tonnes","MASE definitive monthly consumption (multiples of 1000 t)","SOCIOECONOMIC_DEMAND__FUEL_CONSUMPTION"),
 ("demand_it_monthly","mase_retail_price_eur_l","float","EUR/l","MASE national monthly self-service retail price, taxes included","MASE_MONTHLY_FUEL_PRICES"),
 ("demand_it_monthly","mase_net_price_eur_l","float","EUR/l","MASE ex-tax price","MASE_MONTHLY_FUEL_PRICES"),
 ("demand_it_monthly","mase_vat_eur_l","float","EUR/l","MASE VAT component","MASE_MONTHLY_FUEL_PRICES"),
 ("demand_it_monthly","mase_excise_eur_l","float","EUR/l","MASE excise component","MASE_MONTHLY_FUEL_PRICES"),
 ("demand_it_monthly","mimit_n_eligible","int","count","MIMIT eligible price observations in month (self-service)","wds.fuel_prices_province_monthly"),
 ("demand_it_monthly","mimit_price_eur_l","float","EUR/l","MIMIT national self-service price, ratio of eligible sums (not mean of means; not volume-weighted)","wds.fuel_prices_province_monthly"),
 ("mobility_country_monthly","iso3","str","ISO3","ITA/DEU/FRA/ESP","key"),
 ("mobility_country_monthly","all_registrations","int","vehicles","Ember monthly new registrations, all drivetrains (flow)","wds.ev_registrations"),
 ("mobility_country_monthly","bev_registrations","int","vehicles","Ember Battery electric registrations","wds.ev_registrations"),
 ("mobility_country_monthly","phev_registrations","int","vehicles","Ember Plug-in hybrid registrations","wds.ev_registrations"),
 ("mobility_country_monthly","ev_registrations","int","vehicles","BEV+PHEV (checked equal to published EV series)","wds.ev_registrations"),
 ("mobility_country_monthly","bev_share_pct","float","% (0-100)","100*BEV/All","derived"),
 ("mobility_country_monthly","phev_share_pct","float","% (0-100)","100*PHEV/All","derived"),
 ("mobility_country_monthly","ev_share_pct","float","% (0-100)","100*(BEV+PHEV)/All","derived"),
 ("mobility_country_monthly","mase_retail_petrol_eur_l / mase_retail_diesel_eur_l","float","EUR/l","Italy only (MASE national source); NaN for DEU/FRA/ESP","MASE_MONTHLY_FUEL_PRICES"),
 ("mobility_country_monthly","ob_{petrol,diesel}_{with,without}_tax_eur_l","float","EUR/l","EU Oil Bulletin weekly national average (euro95 = petrol, diesel), monthly mean of weekly observations whose Monday falls in the month; all four countries; with/without taxes","wds.v_eu_oil_bulletin_road_fuels"),
 ("mobility_country_monthly","ob_n_weeks / ob_flag_lt4_weeks","int / bool","weeks / flag","Number of weekly observations in the month (3-5); flag if < 4 (gaps in the weekly source)","derived"),
 ("mobility_country_monthly","ob_snapshot_sha256","str","sha256","Oil Bulletin source snapshot","wds.v_eu_oil_bulletin_road_fuels"),
 ("mobility_country_quarterly","ob_q_{petrol,diesel}_{with,without}_tax_eur_l","float","EUR/l","Mean of weekly Oil Bulletin observations whose Monday falls in the quarter (= n_weeks-weighted mean of monthly values); ob_q_n_weeks, ob_q_flag_lt12_weeks","wds.v_eu_oil_bulletin_road_fuels"),
 ("mobility_country_quarterly","quarter","date","YYYY-MM-01","Quarter start; flows = sums of the 3 months, shares recomputed as ratio of sums","key"),
 ("mobility_country_quarterly","charging_ac_points / charging_dc_points / charging_total_points","float","points","EAFO public points at quarter end (stock); NaN before 2020Q1 (France before 2021Q2)","wds.v_eafo_quarterly_public_points"),
 ("mobility_country_quarterly","charging_dc_share_pct","float","% (0-100)","100*DC/(AC+DC)","derived"),
 ("mobility_country_quarterly","elec_household_price_eur_kwh","float","EUR/kWh","Eurostat household electricity, band KWH2500-4999, taxes included (I_TAX), semester as-of (never interpolated)","wds.v_household_electricity_eur_kwh"),
 ("mobility_country_quarterly","mase_retail_q_petrol_eur_l / mase_retail_q_diesel_eur_l","float","EUR/l","Italy quarterly mean of monthly MASE prices","derived"),
]
pd.DataFrame(dd, columns=["panel","column","dtype","unit","definition","source"]).to_csv(os.path.join(COMMON_OUT, "data_dictionary.csv"), index=False)

# ---- Source manifest
def u(df, c): return sorted(df[c].dropna().astype(str).unique().tolist())
sm = {
 "base_commit": BASE_COMMIT, "backup_sha256": BACKUP_SHA,
 "ember_main_vintage_sha256": mm.ember_snapshot_sha256.iloc[0],
 "ember_alt_vintage_prefix_sensitivity": "3b118fc2f7 (identical on 2019-2025 for these 4 countries)",
 "mase_prices_snapshot_sha256": u(dm, "mase_snapshot_sha256"),
 "oil_bulletin_snapshot_sha256": u(mm, "ob_snapshot_sha256"),
 "demand_source_id": u(dm, "demand_source_id"),
 "eafo_snapshot_sha256": u(mq, "eafo_snapshot_sha256"), "eafo_document_id": u(mq, "eafo_document_id"),
 "household_electricity_snapshot_sha256": u(mq, "elec_snapshot_sha256"),
 "unrae_snapshot_sha256_count": int(pd.read_parquet(os.path.join(EX, "unrae_monthly_ev_counts.parquet")).source_snapshot_sha256.nunique()),
 "policy_snapshot_sha256": u(pd.read_parquet(os.path.join(EX, "policy_events.parquet")), "source_snapshot_sha256"),
 "incentive_terms_snapshot_sha256": u(terms, "source_snapshot_sha256"),
 "panel_sha256": {n: sha256(os.path.join(COMMON_OUT, n + ".parquet")) for n in ["demand_it_monthly", "mobility_country_monthly", "mobility_country_quarterly"]},
}
write_json(sm, os.path.join(COMMON_OUT, "source_manifest.json"))
print(cal.T.to_string()); print(cov.head(40).to_string()); print("done", round(time.time() - t0, 1))
