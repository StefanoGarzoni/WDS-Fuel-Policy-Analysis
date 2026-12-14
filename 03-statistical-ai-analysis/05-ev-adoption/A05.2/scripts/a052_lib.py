"""A05.2 library: Italy fuel price vs BEV/PHEV share of new registrations (associative [A])."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "colleague-common", "scripts"))
from wds_utils import *
import statsmodels.formula.api as smf
from scipy import stats
AID = "A05.2"; SCALE = 0.10  # EUR/l


def italy_panel(mob, dem):
    """Italy monthly panel: shares + Oil Bulletin (main, common source) + MASE + MIMIT prices (sensitivities)."""
    m = mob[mob.iso3 == "ITA"][["month", "bev_share_pct", "phev_share_pct", "ev_share_pct", "ob_petrol_with_tax_eur_l", "ob_diesel_with_tax_eur_l", "ob_petrol_without_tax_eur_l", "ob_diesel_without_tax_eur_l", "ob_n_weeks", "ob_flag_lt4_weeks", "mase_retail_petrol_eur_l", "mase_retail_diesel_eur_l"]].copy().sort_values("month")
    m = m.rename(columns={"mase_retail_petrol_eur_l": "mase_petrol_eur_l", "mase_retail_diesel_eur_l": "mase_diesel_eur_l"})
    p = dem.pivot(index="month", columns="fuel", values="mimit_price_eur_l"); p.columns = [f"mimit_{c}_eur_l" for c in p.columns]
    out = m.merge(p.reset_index(), on="month", how="left", validate="one_to_one")
    out["moy"] = out.month.dt.month; out["t"] = np.arange(len(out)) / 12.0
    return out.reset_index(drop=True)


def comp_panel(mob, fuel):
    """Country x month panel (one outcome row per country-month; price of this fuel from the Oil Bulletin, with tax)."""
    d = mob.sort_values(["iso3", "month"]).reset_index(drop=True).copy(); g = d.groupby("iso3")
    d["p"] = d[f"ob_{fuel}_with_tax_eur_l"]; d["dp"] = g.p.diff() / SCALE
    for k in range(1, 4): d[f"dp_l{k}"] = d.groupby("iso3").dp.shift(k)
    for k in ["bev", "phev"]: d[f"d_{k}_share_pp"] = d.groupby("iso3")[f"{k}_share_pct"].diff()
    d["moy"] = d.month.dt.month; d["ym"] = d.month.dt.strftime("%Y-%m"); d["covid_any3"] = (((d.month >= "2020-03-01") & (d.month <= "2020-12-01")).astype(int).groupby(d.iso3).transform(lambda s: s.rolling(4, min_periods=1).max())).astype(int)
    return d


def fit_comp(mob, fuel, window, tag="", drop=None, exclude_covid=False):
    """Pooled panel [A]: sum of lags 0-3. P1 country FE + month-of-year, SE clustered by month (common shocks);
    P2 country FE + month-year FE (identifies only from cross-country differences in price changes; HC1; four countries => no reliable country clustering)."""
    d = comp_panel(mob, fuel)
    if drop: d = d[d.iso3 != drop]
    est, var = [], []
    for k in ["bev", "phev"]:
        y = f"d_{k}_share_pp"; z = d.dropna(subset=[y, "dp", "dp_l1", "dp_l2", "dp_l3"]); z = z[z.covid_any3 == 0] if exclude_covid else z
        terms = "dp + dp_l1 + dp_l2 + dp_l3"
        for mid, f, cov, kw, meth in [(f"P1_countryFE_moy_{k}_{fuel}{tag}", f"{y} ~ {terms} + C(iso3) + C(moy)", "cluster", dict(groups=pd.factorize(z.ym)[0]), "OLS panel, country FE + month-of-year, cluster by month"),
                                      (f"P2_countryFE_monthyearFE_{k}_{fuel}{tag}", f"{y} ~ {terms} + C(iso3) + C(ym)", "HC1", {}, "OLS panel, country FE + month-year FE, HC1 (4 countries)")]:
            r = smf.ols(f, z).fit(cov_type=cov, cov_kwds=kw) if kw else smf.ols(f, z).fit(cov_type=cov)
            for nm, lab in [("dp", "dprice_t"), ("dp_l1", "dprice_t-1"), ("dp_l2", "dprice_t-2"), ("dp_l3", "dprice_t-3")]:
                est.append(row(mid, y + f"[{fuel}]", lab + " (pp per +0.10 EUR/l)", r, nm, len(z), "pp per +0.10 EUR/l", window, meth))
            T = r.t_test("dp + dp_l1 + dp_l2 + dp_l3 = 0"); ci = np.squeeze(T.conf_int())
            est.append(est_row(AID, mid, y + f"[{fuel}]", "sum lags 0-3 (pp per +0.10 EUR/l)", float(np.squeeze(T.effect)), float(np.squeeze(T.sd)), ci[0], ci[1], float(np.squeeze(T.pvalue)), len(z), "pp per +0.10 EUR/l", window, meth, "ok"))
    z = d.dropna(subset=["dp"]); rr = smf.ols("dp ~ C(iso3) + C(ym)", z).fit()
    var = dict(fuel=fuel, tag=tag, n=len(z), sd_dp_raw=float(z.dp.std()), sd_dp_after_country_and_monthyear_FE=float(rr.resid.std()), share_variance_explained_by_FE=float(rr.rsquared))
    return pd.DataFrame(est), var


def add_terms(df, fuel, pcol):
    d = df.copy()
    for k in ["bev", "phev"]:
        d[f"d_{k}_share_pp"] = d[f"{k}_share_pct"].diff()
    d[f"p"] = d[pcol.format(fuel=fuel)]
    d["dp"] = d.p.diff() / SCALE                      # change in units of 0.10 EUR/l
    for k in range(1, 4): d[f"dp_l{k}"] = d.dp.shift(k)
    for k in range(0, 4): d[f"p10_l{k}"] = d.p.shift(k) / SCALE   # level in units of 0.10 EUR/l
    d["dp12"] = d.p.diff(12) / SCALE
    for k in ["bev", "phev"]: d[f"d12_{k}_share_pp"] = d[f"{k}_share_pct"].diff(12)
    d["t2"] = d.t ** 2
    d["covid_any"] = ((d.month >= "2020-03-01") & (d.month <= "2020-12-01")).astype(int)
    d["covid_any3"] = d.covid_any.rolling(4, min_periods=1).max().astype(int)   # t..t-3 in window
    return d


def ols(f, z, hac):
    return smf.ols(f, z).fit(cov_type="HAC", cov_kwds={"maxlags": hac})


def row(mid, tgt, term, r, name, n, unit, window, method, status="ok"):
    ci = r.conf_int().loc[name]
    return est_row(AID, mid, tgt, term, r.params[name], r.bse[name], ci[0], ci[1], r.pvalues[name], n, unit, window, method, status)


def fit_all(df, fuel, window, pcol="ob_{fuel}_with_tax_eur_l", tag="", hac=3, exclude_covid=False):
    d = add_terms(df, fuel, pcol)
    est, diag = [], []
    for k in ["bev", "phev"]:
        y = f"d_{k}_share_pp"; tgt = f"d_{k}_share_pp[{fuel}]"
        # S1 distributed lag 0-3 jointly
        z = d.dropna(subset=[y, "dp", "dp_l1", "dp_l2", "dp_l3"]); z = z[z.covid_any3 == 0] if exclude_covid else z
        r = ols(f"{y} ~ dp + dp_l1 + dp_l2 + dp_l3 + C(moy)", z, hac); mid = f"S1_dl0-3_{k}_{fuel}{tag}"
        for nm, lab in [("dp", "dprice_t"), ("dp_l1", "dprice_t-1"), ("dp_l2", "dprice_t-2"), ("dp_l3", "dprice_t-3")]:
            est.append(row(mid, tgt, lab + " (pp per +0.10 EUR/l)", r, nm, len(z), "pp per +0.10 EUR/l", window, f"OLS differences, month FE, HAC({hac})"))
        T = r.t_test("dp + dp_l1 + dp_l2 + dp_l3 = 0"); ci = np.squeeze(T.conf_int())
        est.append(est_row(AID, mid, tgt, "sum lags 0-3 (pp per +0.10 EUR/l)", float(np.squeeze(T.effect)), float(np.squeeze(T.sd)), ci[0], ci[1], float(np.squeeze(T.pvalue)), len(z), "pp per +0.10 EUR/l", window, f"OLS differences, month FE, HAC({hac})", "ok"))
        diag.append(dict(model_id=mid, n_obs=len(z), r2=r.rsquared, adj_r2=r.rsquared_adj, ljung_box_p6=float(__import__("statsmodels.stats.diagnostic", fromlist=["x"]).acorr_ljungbox(r.resid, lags=[6]).lb_pvalue.iloc[0]), max_cooks_d=float(np.max(r.get_influence().cooks_distance[0]))))
        # single-lag differenced regressions and level regressions, k=0..3
        for kk in range(4):
            col = "dp" if kk == 0 else f"dp_l{kk}"
            z1 = d.dropna(subset=[y, col]); z1 = z1[z1.covid_any3 == 0] if exclude_covid else z1
            r1 = ols(f"{y} ~ {col} + C(moy)", z1, hac)
            est.append(row(f"S1b_single_lag{kk}_{k}_{fuel}{tag}", tgt, f"dprice_t-{kk} (pp per +0.10 EUR/l)", r1, col, len(z1), "pp per +0.10 EUR/l", window, f"OLS differences single lag, month FE, HAC({hac})"))
            ycol = f"{k}_share_pct"; z2 = d.dropna(subset=[ycol, f"p10_l{kk}"]); z2 = z2[z2.covid_any == 0] if exclude_covid else z2
            r2 = ols(f"{ycol} ~ p10_l{kk} + t + t2 + C(moy)", z2, 6)
            est.append(row(f"S2_levels_lag{kk}_{k}_{fuel}{tag}", f"{ycol}[{fuel}]", f"price_t-{kk} level (pp per +0.10 EUR/l)", r2, f"p10_l{kk}", len(z2), "pp per +0.10 EUR/l", window, "OLS levels, quadratic trend, month FE, HAC(6)", "levels_prone_to_spurious"))
    return pd.DataFrame(est), pd.DataFrame(diag), d


def lagcorr(df, fuel, window):
    d = add_terms(df, fuel, "ob_{fuel}_with_tax_eur_l"); rows = []
    for k in ["bev", "phev"]:
        y = d[f"d_{k}_share_pp"]
        for kk in range(4):
            z = pd.concat([y, d.dp.shift(kk)], axis=1, keys=["y", "x"]).dropna()
            r, p = stats.pearsonr(z.y, z.x); rs = stats.spearmanr(z.y, z.x)[0]
            rows.append(dict(fuel=fuel, target=f"d_{k}_share_pp", lag_k_months=kk, n=len(z), pearson=r, p_value=p, spearman=rs, window=window))
    return rows
