"""A04.2 estimation library (shared by main run and 2026 extension). Associative [A] elasticities, HAC (Newey-West) errors."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "colleague-common", "scripts"))
from wds_utils import *
import statsmodels.formula.api as smf
from statsmodels.tsa.stattools import adfuller, kpss
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.stats.outliers_influence import variance_inflation_factor

AID = "A04.2"
PRICE = {"mase": "mase_retail_price_eur_l", "mimit": "mimit_price_eur_l"}


def prep(d, fuel, price="mase", prelim_from=None):
    g = d[d.fuel == fuel].sort_values("month").set_index("month").copy()
    g["lq"] = np.log(g.consumption_tonnes); g["lp"] = np.log(g[PRICE[price]])
    g["dlq"] = g.lq.diff(); g["dlp"] = g.lp.diff()
    g["dlq_l1"] = g.dlq.shift(1)
    for k in (1, 2): g[f"dlp_l{k}"] = g.dlp.shift(k)
    g["moy"] = g.index.month; g["trend"] = np.arange(len(g)) / 12.0
    g["covid"] = ((g.index >= "2020-03-01") & (g.index <= "2020-12-01")).astype(int)
    g["covid_any3"] = pd.Series(g.covid.values, index=g.index).rolling(3, min_periods=1).max().astype(int)  # t, t-1, t-2 in window
    g["prelim"] = 0
    if prelim_from is not None:
        g["prelim"] = (g.index >= prelim_from).astype(int)
        for c in ["dlq"]: g.loc[g.index == prelim_from, c] = np.nan     # cross-vintage difference (Dec definitive -> Jan preliminary) dropped
        g["dlq_l1"] = g.dlq.shift(1)
    return g


def _row(model_id, target, term, res, name, n, unit, window, method, status="ok"):
    b = res.params[name]; se = res.bse[name]; ci = res.conf_int().loc[name]
    return est_row(AID, model_id, target, term, b, se, ci[0], ci[1], res.pvalues[name], n, unit, window, method, status)


def dyn(res, H=(0, 1, 2, 3, 6, 12)):
    """Cumulative level response of log Q to a permanent +1% price-level change (delta method, HAC covariance)."""
    names = ["dlq_l1", "dlp", "dlp_l1", "dlp_l2"]
    V = res.cov_params().loc[names, names].values; p = res.params[names].values

    def f(p, h, lr=False):
        ph, b0, b1, b2 = p
        if lr: return (b0 + b1 + b2) / (1 - ph)
        psi = [b0, ph * b0 + b1]; psi.append(ph * psi[1] + b2)
        for _ in range(3, max(h, 3) + 1): psi.append(ph * psi[-1])
        return sum(psi[: h + 1])
    out = []
    for h in list(H) + ["LR"]:
        lr = h == "LR"; hh = 12 if lr else h
        g = np.array([(f(p + e, hh, lr) - f(p - e, hh, lr)) / 2e-6 for e in np.eye(4) * 1e-6])
        est = f(p, hh, lr); se = float(np.sqrt(g @ V @ g))
        out.append(dict(horizon=h, cumulative_elasticity=est, std_error=se, ci_low=est - 1.96 * se, ci_high=est + 1.96 * se, stable=bool(abs(p[0]) < 1)))
    return pd.DataFrame(out)


def fit_fuel(d, fuel, window_label, prelim_from=None, hac=3, price="mase", exclude_covid=False, covid_ctrl=False):
    """Return (estimates rows, specs rows, diagnostics rows, dynamic response df, residuals df) for main specs on one fuel."""
    est, specs, diag, resid = [], [], [], []
    g = prep(d, fuel, price, prelim_from)
    pre = ("+prelim" if prelim_from is not None else "") + ("+covid" if covid_ctrl else "")
    tgt = f"log_consumption_tonnes[{fuel}]"
    # --- M1 log-log levels with month effects + linear trend
    f1 = f"lq ~ lp + C(moy) + trend{pre}"
    z = g.dropna(subset=["lq", "lp"])
    if exclude_covid: z = z[z.covid == 0]
    r1 = smf.ols(f1, z).fit(cov_type="HAC", cov_kwds={"maxlags": hac})
    mid = f"M1_loglog_levels_{fuel}"
    est.append(_row(mid, tgt, "log_price (elasticity)", r1, "lp", len(z), "elasticity (% per %)", window_label, f"OLS levels, month FE, trend, HAC({hac})"))
    specs.append(dict(model_id=mid, fuel=fuel, formula=f1, window=window_label, n_obs=len(z), hac_lags=hac, price_series=price))
    diag.append(dict(model_id=mid, fuel=fuel, n_obs=len(z), r2=r1.rsquared, adj_r2=r1.rsquared_adj, durbin_watson=float(__import__("statsmodels.stats.stattools", fromlist=["x"]).durbin_watson(r1.resid)),
                     ljung_box_p_lag6=float(acorr_ljungbox(r1.resid, lags=[6]).lb_pvalue.iloc[0]), ljung_box_p_lag12=float(acorr_ljungbox(r1.resid, lags=[12]).lb_pvalue.iloc[0])))
    resid.append(pd.DataFrame({"model_id": mid, "month": z.index, "resid": r1.resid.values}))
    # --- M2 differenced distributed lag with lagged dependent, month effects (nested comparison on the same window)
    z2 = g.dropna(subset=["dlq", "dlq_l1", "dlp", "dlp_l1", "dlp_l2"])
    if exclude_covid: z2 = z2[z2.covid_any3 == 0]   # drops rows whose t, t-1 or t-2 lies in Mar-Dec 2020 (differences never span the gap)
    forms = {"M2a_static": f"dlq ~ dlp + C(moy){pre}", "M2b_dl": f"dlq ~ dlp + dlp_l1 + dlp_l2 + C(moy){pre}", "M2c_dl_ar": f"dlq ~ dlq_l1 + dlp + dlp_l1 + dlp_l2 + C(moy){pre}"}
    fits = {}
    for k, f in forms.items():
        r = smf.ols(f, z2).fit(cov_type="HAC", cov_kwds={"maxlags": hac}); fits[k] = r; mid = f"{k}_{fuel}"
        meth = f"OLS on log differences, month FE, HAC({hac})"
        est.append(_row(mid, f"dlog_consumption[{fuel}]", "dlog_price_t (beta0)", r, "dlp", len(z2), "elasticity (% per %)", window_label, meth))
        if k != "M2a_static":
            for nm in ["dlp_l1", "dlp_l2"]: est.append(_row(mid, f"dlog_consumption[{fuel}]", nm.replace("dlp", "dlog_price") + " (beta)", r, nm, len(z2), "elasticity", window_label, meth))
            T = r.t_test(" + ".join(["dlp", "dlp_l1", "dlp_l2"]) + " = 0")
            s = float(np.squeeze(T.effect)); se = float(np.squeeze(T.sd)); ci = np.squeeze(T.conf_int())
            est.append(est_row(AID, mid, f"dlog_consumption[{fuel}]", "sum_beta (cumulative price terms, conditional)", s, se, ci[0], ci[1], float(np.squeeze(T.pvalue)), len(z2), "elasticity", window_label, meth))
        if k == "M2c_dl_ar": est.append(_row(mid, f"dlog_consumption[{fuel}]", "dlog_consumption_t-1 (phi)", r, "dlq_l1", len(z2), "coefficient", window_label, meth))
        specs.append(dict(model_id=mid, fuel=fuel, formula=f, window=window_label, n_obs=len(z2), hac_lags=hac, price_series=price))
        X = r.model.exog; names = r.model.exog_names
        cols = [i for i, n in enumerate(names) if n.startswith("dlp") or n.startswith("dlq_l1")]
        vifs = [variance_inflation_factor(X, i) for i in cols] if len(cols) > 1 else [np.nan]
        diag.append(dict(model_id=mid, fuel=fuel, n_obs=len(z2), r2=r.rsquared, adj_r2=r.rsquared_adj, durbin_watson=float(__import__("statsmodels.stats.stattools", fromlist=["x"]).durbin_watson(r.resid)),
                         ljung_box_p_lag6=float(acorr_ljungbox(r.resid, lags=[6]).lb_pvalue.iloc[0]), ljung_box_p_lag12=float(acorr_ljungbox(r.resid, lags=[12]).lb_pvalue.iloc[0]),
                         max_cooks_d=float(np.max(r.get_influence().cooks_distance[0])), max_vif_price_terms=float(np.max(vifs)), aic=r.aic, bic=r.bic))
        resid.append(pd.DataFrame({"model_id": mid, "month": z2.index, "resid": r.resid.values}))
    dr = dyn(fits["M2c_dl_ar"]); dr.insert(0, "fuel", fuel); dr.insert(0, "window", window_label)
    return est, specs, diag, dr, pd.concat(resid), g


def unit_roots(d, fuel):
    g = prep(d, fuel); rows = []
    for nm, s in [("log_consumption", g.lq), ("log_price", g.lp), ("dlog_consumption", g.dlq), ("dlog_price", g.dlp)]:
        s = s.dropna()
        a = adfuller(s, regression="c", autolag="AIC"); k = kpss(s, regression="c", nlags="auto")
        rows.append(dict(fuel=fuel, series=nm, n=len(s), adf_stat=a[0], adf_p=a[1], adf_lags=a[2], kpss_stat=k[0], kpss_p_bounded=k[1],
                         reading=("stationary (ADF rejects, KPSS does not)" if a[1] < .05 and k[1] > .05 else "unit root / trend-stationary unresolved" if a[1] >= .05 and k[1] <= .05 else "mixed evidence")))
    return rows
