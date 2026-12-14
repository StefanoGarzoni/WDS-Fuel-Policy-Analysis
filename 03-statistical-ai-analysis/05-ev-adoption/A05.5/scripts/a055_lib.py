"""A05.5 energy cost per 100 km (illustrative scenarios, NOT TCO)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "colleague-common", "scripts"))
from wds_utils import *
L_PETROL, L_DIESEL, KWH_BEV = 6.5, 5.5, 18.0
GRID_L = [5.0, 5.5, 6.0, 6.5, 7.0, 7.5, 8.0]; GRID_KWH = [15, 17, 18, 19, 21, 23]


def sem_label(d): return d.dt.year.astype(str) + "-S" + np.where(d.dt.month <= 6, "1", "2")


def semester_fuel(dem):
    d = dem.copy(); d["semester"] = sem_label(d.month); d["semester_start"] = pd.to_datetime(d.month.dt.year.astype(str) + np.where(d.month.dt.month <= 6, "-01-01", "-07-01"))
    g = d.groupby(["fuel", "semester", "semester_start"])
    out = g.apply(lambda x: pd.Series({"n_months": x.month.nunique(), "price_eur_l": (x.mase_retail_price_eur_l * x.consumption_tonnes).sum() / x.consumption_tonnes.sum()}), include_groups=False).reset_index()
    return out.pivot(index=["semester", "semester_start"], columns="fuel", values=["price_eur_l", "n_months"]).pipe(lambda x: x.set_axis([f"{a}_{b}" for a, b in x.columns], axis=1)).reset_index()


def scenarios(sf, elec):
    s = sf.merge(elec, on="semester_start", how="left", validate="one_to_one")
    assert (s.n_months_petrol == 6).all() and (s.n_months_diesel == 6).all(), "only complete semesters"
    s["cost_petrol_eur_100km"] = s.price_eur_l_petrol * L_PETROL; s["cost_diesel_eur_100km"] = s.price_eur_l_diesel * L_DIESEL
    s["cost_bev_home_eur_100km"] = s.elec_price_eur_kwh * KWH_BEV
    s["diff_bev_minus_petrol_eur_100km"] = s.cost_bev_home_eur_100km - s.cost_petrol_eur_100km; s["diff_bev_minus_diesel_eur_100km"] = s.cost_bev_home_eur_100km - s.cost_diesel_eur_100km
    s["break_even_elec_vs_petrol_eur_kwh"] = s.cost_petrol_eur_100km / KWH_BEV; s["break_even_elec_vs_diesel_eur_kwh"] = s.cost_diesel_eur_100km / KWH_BEV
    s["margin_vs_petrol_eur_kwh"] = s.break_even_elec_vs_petrol_eur_kwh - s.elec_price_eur_kwh; s["margin_vs_diesel_eur_kwh"] = s.break_even_elec_vs_diesel_eur_kwh - s.elec_price_eur_kwh
    return s


def grid(s):
    rows = []
    for _, r in s.iterrows():
        for L in GRID_L:
            for k in GRID_KWH:
                rows.append(dict(semester=r.semester, l_per_100km_petrol=L, kwh_per_100km_bev=k, cost_petrol_eur_100km=r.price_eur_l_petrol * L, cost_bev_home_eur_100km=r.elec_price_eur_kwh * k, diff_bev_minus_petrol_eur_100km=r.elec_price_eur_kwh * k - r.price_eur_l_petrol * L))
        for L in [4.5, 5.0, 5.5, 6.0, 6.5, 7.0]:
            for k in GRID_KWH:
                rows.append(dict(semester=r.semester, l_per_100km_diesel=L, kwh_per_100km_bev=k, cost_diesel_eur_100km=r.price_eur_l_diesel * L, cost_bev_home_eur_100km=r.elec_price_eur_kwh * k, diff_bev_minus_diesel_eur_100km=r.elec_price_eur_kwh * k - r.price_eur_l_diesel * L))
    return pd.DataFrame(rows)


def public_monthly(pc, dem, lo, hi):
    p = pc[(pc.tariff_basis == "pay_per_use") & (pc.metric == "mean_price") & (pc.operator_group == "all")].copy()
    p["month"] = pd.to_datetime(p.observation_month + "01", format="%Y%m%d")
    p = p[(p.month >= lo) & (p.month <= hi)].pivot_table(index="month", columns="charging_class", values="value", aggfunc="first").add_prefix("tariff_eur_kwh_").reset_index()
    meth = pc[(pc.tariff_basis == "pay_per_use") & (pc.metric == "mean_price") & (pc.operator_group == "all")].assign(month=lambda x: pd.to_datetime(x.observation_month + "01", format="%Y%m%d")).groupby("month").method.first()
    f = dem.pivot(index="month", columns="fuel", values="mase_retail_price_eur_l").add_prefix("mase_").add_suffix("_eur_l").reset_index()
    out = p.merge(f, on="month", how="left", validate="one_to_one"); out["tariff_method"] = out.month.map(meth)
    for c in ["AC", "DC", "HPC"]:
        out[f"cost_bev_public_{c}_eur_100km"] = out[f"tariff_eur_kwh_{c}"] * KWH_BEV
    out["cost_petrol_eur_100km"] = out.mase_petrol_eur_l * L_PETROL; out["cost_diesel_eur_100km"] = out.mase_diesel_eur_l * L_DIESEL
    for c in ["AC", "DC", "HPC"]:
        out[f"diff_{c}_minus_petrol_eur_100km"] = out[f"cost_bev_public_{c}_eur_100km"] - out.cost_petrol_eur_100km; out[f"diff_{c}_minus_diesel_eur_100km"] = out[f"cost_bev_public_{c}_eur_100km"] - out.cost_diesel_eur_100km
        out[f"break_even_public_vs_petrol_{c}_margin_eur_kwh"] = out.cost_petrol_eur_100km / KWH_BEV - out[f"tariff_eur_kwh_{c}"]
    return out


def assumptions():
    return pd.DataFrame([
        ("petrol_consumption_l_100km", L_PETROL, "L/100 km", "declared scenario (not fleet data)", "sensitivity 5-8"),
        ("diesel_consumption_l_100km", L_DIESEL, "L/100 km", "declared scenario", "sensitivity 4.5-7"),
        ("bev_consumption_kwh_100km", KWH_BEV, "kWh/100 km", "declared scenario, measured at the charging point (includes charging losses)", "sensitivity 15-23"),
        ("fuel_price", "MASE self-service retail, consumption-weighted over the 6 months of the semester", "EUR/l", "MASE_MONTHLY_FUEL_PRICES; weights = MASE monthly consumption tonnes", ""),
        ("home_electricity_price", "Eurostat household band 2500-4999 kWh/yr, all taxes included, Italy, semester value as published", "EUR/kWh", "wds.v_household_electricity_eur_kwh; never interpolated to months", ""),
        ("public_charging_tariff", "MIMIT survey national mean pay-per-use price, operator group all, class AC/DC/HPC, monthly", "EUR/kWh", "wds.v_mimit_charging_exact_prices (printed labels, manually transcribed); only Nov 2024 onward; per-minute tariffs not converted; digitised vector/raster estimates NOT used", ""),
        ("scope", "energy cost only", "", "NOT total cost of ownership: no purchase price, maintenance, insurance, depreciation, real driving", ""),
    ], columns=["parameter", "value", "unit", "source_and_rule", "sensitivity"])
