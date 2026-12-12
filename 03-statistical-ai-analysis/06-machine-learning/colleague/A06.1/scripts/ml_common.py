"""Shared ML code for A06.1/A06.2: feature construction (explicit lags, as-of rules), time-ordered protocol, models, metrics.
Interpretive out-of-sample comparison with observed lags (one-step protocol), NOT a forecasting system (Phase 4)."""
import os, sys
os.environ.setdefault("OMP_NUM_THREADS", "6"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "6")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "colleague-common", "scripts"))
from wds_utils import *
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

TV_END = pd.Timestamp("2023-12-01"); TEST_LO, TEST_HI = pd.Timestamp("2024-01-01"), pd.Timestamp("2025-12-01"); EXT_LO, EXT_HI = pd.Timestamp("2026-01-01"), pd.Timestamp("2026-10-01")
FOLDS = [("fold1_val2022", pd.Timestamp("2022-01-01"), pd.Timestamp("2022-12-01")), ("fold2_val2023", pd.Timestamp("2023-01-01"), pd.Timestamp("2023-12-01"))]
RIDGE_ALPHAS = [0.1, 1, 10, 100, 1000]
HGB_GRID = [dict(max_depth=2, learning_rate=0.05, max_iter=150, min_samples_leaf=10), dict(max_depth=3, learning_rate=0.05, max_iter=150, min_samples_leaf=10),
            dict(max_depth=3, learning_rate=0.05, max_iter=150, min_samples_leaf=20), dict(max_depth=2, learning_rate=0.10, max_iter=100, min_samples_leaf=10),
            dict(max_depth=3, learning_rate=0.10, max_iter=100, min_samples_leaf=20), dict(max_depth=4, learning_rate=0.05, max_iter=150, min_samples_leaf=20)]


def _lag(df, col, k, by=None):
    return (df.groupby(by)[col].shift(k) if by else df[col].shift(k))


def policy_amount(month):
    """Statutory base Ecobonus amount (EUR, CO2 0-20, no scrappage) in force at month start, Italy; documented step function from v_incentive_terms:
    0 before 2019-03; 4000 (T002/T123) from 2019-03; 5000 (4000 + 1000 art. 74, T133) from 2020-08-15 -> month 2020-09 as first full month; 3000 (T035) from 2022-05-16 -> 2022-06;
    6000 (T047) from 2024-05-25 -> 2024-06. Known by law in advance (public_known_date <= month start)."""
    for start, amt in [("2024-06-01", 6000.0), ("2022-06-01", 3000.0), ("2020-09-01", 5000.0), ("2019-03-01", 4000.0)]:
        if month >= pd.Timestamp(start): return amt
    return 0.0


def build_bev(mob, qpan, elec, event_months):
    d = mob.sort_values(["iso3", "month"]).reset_index(drop=True).copy()
    d["y_bev_share_pct"] = d.bev_share_pct
    g = "iso3"; d["dy"] = d.groupby(g).bev_share_pct.diff()            # target: m/m change of BEV share in pp
    d["target"] = d.dy
    d["share_l1"] = _lag(d, "bev_share_pct", 1, g)
    for k in (1, 2, 3, 12): d[f"dy_l{k}"] = _lag(d, "dy", k, g)
    d["base_naive"] = 0.0; d["base_seasonal"] = d.dy_l12
    d["moy_sin"] = np.sin(2 * np.pi * d.month.dt.month / 12); d["moy_cos"] = np.cos(2 * np.pi * d.month.dt.month / 12)
    for c in ["DEU", "FRA", "ESP"]: d[f"is_{c}"] = (d.iso3 == c).astype(float)
    # electricity: last COMPLETE semester before the month (as-of, never interpolated)
    sem = d.month.dt.year * 2 + (d.month.dt.month > 6).astype(int)
    d["prev_sem_start"] = pd.to_datetime(((sem - 1) // 2).astype(str) + np.where((sem - 1) % 2 == 0, "-01-01", "-07-01"))
    d["prevprev_sem_start"] = pd.to_datetime(((sem - 2) // 2).astype(str) + np.where((sem - 2) % 2 == 0, "-01-01", "-07-01"))
    e = elec.rename(columns={"semester_start": "prev_sem_start", "price": "elec_prev_sem_eur_kwh"})
    d = d.merge(e[["iso3", "prev_sem_start", "elec_prev_sem_eur_kwh"]], on=["iso3", "prev_sem_start"], how="left", validate="many_to_one")
    e2 = elec.rename(columns={"semester_start": "prevprev_sem_start", "price": "elec_prevprev"})
    d = d.merge(e2[["iso3", "prevprev_sem_start", "elec_prevprev"]], on=["iso3", "prevprev_sem_start"], how="left", validate="many_to_one")
    d["elec_chg_prev_sem_eur_kwh"] = d.elec_prev_sem_eur_kwh - d.elec_prevprev
    # charging: stock at end of the previous complete quarter (as-of)
    d["prev_q"] = d.month.dt.to_period("Q").dt.start_time - pd.DateOffset(months=3)
    c = qpan[["iso3", "quarter", "charging_total_points", "charging_dc_share_pct"]].rename(columns={"quarter": "prev_q"}); c["prev_q"] = pd.to_datetime(c.prev_q).astype("datetime64[ns]"); d["prev_q"] = d.prev_q.astype("datetime64[ns]")
    d = d.merge(c, on=["iso3", "prev_q"], how="left", validate="many_to_one")
    d["charging_log_points_prevq"] = np.log(d.charging_total_points); d["charging_dc_share_prevq_pct"] = d.charging_dc_share_pct
    # fuel prices: EU Oil Bulletin (with tax, monthly mean of weekly), all four countries, lagged >= 1 month
    ita = d.iso3 == "ITA"
    for f in ["petrol", "diesel"]:
        lp = np.log(d[f"ob_{f}_with_tax_eur_l"])
        d[f"fuelprice_{f}_l1_eur_l"] = _lag(d.assign(x=d[f"ob_{f}_with_tax_eur_l"]), "x", 1, g)
        d[f"fuelprice_{f}_dlog_l1_pct"] = 100 * (_lag(d.assign(x=lp), "x", 1, g) - _lag(d.assign(x=lp), "x", 2, g))
    # Italy-only policy groups (NaN elsewhere, never zero-filled)
    d["policy_base_amount_eur"] = np.where(ita, d.month.map(policy_amount), np.nan)
    ev = sorted(pd.to_datetime(event_months)); d["policy_months_since_event"] = np.where(ita, d.month.map(lambda m: min([(m.year - e.year) * 12 + m.month - e.month for e in ev if e <= m] + [99])), np.nan)
    groups = {"A_lags_season_country": ["share_l1", "dy_l1", "dy_l2", "dy_l3", "dy_l12", "moy_sin", "moy_cos", "is_DEU", "is_FRA", "is_ESP"],
              "B_electricity_cost": ["elec_prev_sem_eur_kwh", "elec_chg_prev_sem_eur_kwh"], "C_charging": ["charging_log_points_prevq", "charging_dc_share_prevq_pct"],
              "D_fuel_prices_OB_all": ["fuelprice_petrol_l1_eur_l", "fuelprice_diesel_l1_eur_l", "fuelprice_petrol_dlog_l1_pct", "fuelprice_diesel_dlog_l1_pct"],
              "E_policy_ITA": ["policy_base_amount_eur", "policy_months_since_event"]}
    keep = ["iso3", "month", "target", "base_naive", "base_seasonal", "bev_share_pct"] + sum(groups.values(), [])
    return d[keep], groups


def build_demand(dem, fuel):
    d = dem[dem.fuel == fuel].sort_values("month").reset_index(drop=True).copy()
    d["lq"] = np.log(d.consumption_tonnes); d["dq"] = 100 * d.lq.diff()
    d.loc[d.month == pd.Timestamp("2026-01-01"), "dq"] = np.nan       # definitive -> preliminary vintage break
    d["target"] = d.dq
    for k in (1, 2, 3, 12): d[f"dq_l{k}"] = d.dq.shift(k)
    d["base_naive"] = 0.0; d["base_seasonal"] = d.dq_l12
    d["moy_sin"] = np.sin(2 * np.pi * d.month.dt.month / 12); d["moy_cos"] = np.cos(2 * np.pi * d.month.dt.month / 12)
    lp = np.log(d.mase_retail_price_eur_l); dlp = 100 * lp.diff()
    d["dprice_l1_pct"] = dlp.shift(1); d["dprice_l2_pct"] = dlp.shift(2)
    dex = d.mase_excise_eur_l.diff(); d["dexcise_l1_eur_l"] = dex.shift(1); d["dexcise_l2_eur_l"] = dex.shift(2)
    d["covid_flag"] = ((d.month >= "2020-03-01") & (d.month <= "2020-12-01")).astype(float)
    d["prev_consumption_tonnes"] = d.consumption_tonnes.shift(1)
    groups = {"A_lags_season": ["dq_l1", "dq_l2", "dq_l3", "dq_l12", "moy_sin", "moy_cos"], "B_prices": ["dprice_l1_pct", "dprice_l2_pct"],
              "C_fiscal_excise": ["dexcise_l1_eur_l", "dexcise_l2_eur_l"], "D_covid_flag": ["covid_flag"]}
    return d[["month", "target", "base_naive", "base_seasonal", "prev_consumption_tonnes", "consumption_tonnes"] + sum(groups.values(), [])], groups


def make_model(kind, **p):
    if kind == "ridge": return make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler(), Ridge(alpha=p["alpha"], random_state=SEED))
    return HistGradientBoostingRegressor(random_state=SEED, early_stopping=False, **p)


def configs():
    return [("ridge", f"ridge_a{a}", dict(alpha=a)) for a in RIDGE_ALPHAS] + [("hgb", f"hgb_{i+1}", p) for i, p in enumerate(HGB_GRID)]


def metrics(y, p, base):
    y, p, base = np.asarray(y, float), np.asarray(p, float), np.asarray(base, float)
    mae, mae_b = mean_absolute_error(y, p), mean_absolute_error(y, base)
    return dict(n=len(y), mae=mae, rmse=float(np.sqrt(mean_squared_error(y, p))), r2=float(r2_score(y, p)) if len(y) > 1 else np.nan, mae_baseline=mae_b, skill_vs_baseline=(1 - mae / mae_b) if mae_b > 0 else np.nan)


def months_of(df, lo, hi): return df[(df.month >= lo) & (df.month <= hi)]


def fit_predict(kind, params, cols, tr, te):
    m = make_model(kind, **params); tr = tr.dropna(subset=["target"])
    m.fit(tr[cols], tr.target); return m, m.predict(te[cols])


def validate(ds, cols, kind, params):
    """expanding time-ordered folds; whole months stay in one fold (panel rows of a month are never split)."""
    rows = []
    for name, lo, hi in FOLDS:
        tr = ds[(ds.month < lo) & ds.target.notna()]; va = months_of(ds, lo, hi).dropna(subset=["target"])
        assert tr.month.max() < va.month.min() and set(tr.month).isdisjoint(set(va.month))
        _, p = fit_predict(kind, params, cols, tr, va); r = metrics(va.target, p, va.base_naive); r.update(fold=name, n_train=len(tr)); rows.append(r)
    return pd.DataFrame(rows)


def run_protocol(ds, groups, label, cols=None):
    """Select configs on validation folds (mean MAE across folds) for ridge and hgb separately, then fit once on <=2023-12 and score the frozen test 2024-2025
    (and, if present, the separate 2026 evaluation)."""
    cols = cols or sum(groups.values(), [])
    cfg_rows, fold_rows = [], []
    for kind, cid, p in configs():
        v = validate(ds, cols, kind, p); v.insert(0, "config_id", cid); v.insert(0, "dataset", label); fold_rows.append(v)
        cfg_rows.append(dict(dataset=label, model_kind=kind, config_id=cid, params=str(p), val_mae_mean=v.mae.mean(), val_rmse_mean=v.rmse.mean(), val_skill_mean=v.skill_vs_baseline.mean(), n_features=len(cols)))
    cfg = pd.DataFrame(cfg_rows); fm = pd.concat(fold_rows)
    best = {k: cfg[cfg.model_kind == k].sort_values("val_mae_mean").iloc[0] for k in ["ridge", "hgb"]}
    tv = ds[(ds.month <= TV_END) & ds.target.notna()]; te = months_of(ds, TEST_LO, TEST_HI).dropna(subset=["target"]); ex = months_of(ds, EXT_LO, EXT_HI).dropna(subset=["target"])
    out_m, preds, models = [], [], {}
    for kind, b in best.items():
        params = dict(configs_dict()[b.config_id]); m, _ = fit_predict(kind, params, cols, tv, te); models[kind] = (m, params, b.config_id)
        for setname, df in [("train_2020-2023", tv), ("test_2024-2025", te), ("ext_2026_separate", ex)]:
            if len(df) == 0: continue
            p = m.predict(df[cols]); r = metrics(df.target, p, df.base_naive); r.update(dataset=label, model=kind, config_id=b.config_id, set=setname); out_m.append(r)
            sb = metrics(df.target, df.base_seasonal.fillna(0), df.base_naive); sb_mae = sb["mae"]
            pr = df[[c for c in ["iso3", "month"] if c in df.columns] + ["target", "base_naive", "base_seasonal"]].copy(); pr["pred"] = p; pr["dataset"] = label; pr["model"] = kind; pr["config_id"] = b.config_id; pr["set"] = setname; preds.append(pr)
    for setname, df in [("train_2020-2023", tv), ("test_2024-2025", te), ("ext_2026_separate", ex)]:
        if len(df) == 0: continue
        for nm, col in [("naive_zero_change", "base_naive"), ("seasonal_naive_lag12", "base_seasonal")]:
            sub = df.dropna(subset=[col]) if nm.startswith("seasonal") else df
            r = metrics(sub.target, sub[col], df.base_naive.loc[sub.index]); r.update(dataset=label, model=nm, config_id="-", set=setname); out_m.append(r)
    return dict(cfg=cfg, folds=fm, best=best, metrics=pd.DataFrame(out_m), preds=pd.concat(preds), models=models, cols=cols, tv=tv, te=te, ex=ex)


def configs_dict(): return {cid: p for _, cid, p in configs()}
