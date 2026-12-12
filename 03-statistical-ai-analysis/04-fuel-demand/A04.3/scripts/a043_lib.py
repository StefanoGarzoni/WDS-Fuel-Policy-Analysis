"""A04.3 tax vs market: split the consumer price change into net-of-tax (market) and excise components, both VAT-inclusive, so that the two
regressors sum to the % change of the retail price and one unit of each costs the consumer the same. Associative [A], HAC errors."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "colleague-common", "scripts"))
from wds_utils import *
import statsmodels.formula.api as smf
from statsmodels.stats.outliers_influence import variance_inflation_factor
AID = "A04.3"; VAT = 0.22; K = (0, 1, 2)
MASK_2022 = ("2022-02-01", "2023-03-01")   # energy-shock window containing every large excise change


def prep(d, fuel, prelim_from=None):
    g = d[d.fuel == fuel].sort_values("month").set_index("month").copy()
    assert (g.mase_vat_eur_l / (g.mase_net_price_eur_l + g.mase_excise_eur_l) - VAT).abs().max() < 1e-3
    ret = g.mase_retail_price_eur_l
    g["lq"] = np.log(g.consumption_tonnes); g["dlq"] = g.lq.diff(); g["dlq_l1"] = g.dlq.shift(1)
    g["dN"] = (g.mase_net_price_eur_l * (1 + VAT)).diff() / ret.shift(1)      # market component: % of last month's retail price
    g["dE"] = (g.mase_excise_eur_l * (1 + VAT)).diff() / ret.shift(1)         # excise component (VAT-inclusive)
    for k in (1, 2): g[f"dN_l{k}"] = g.dN.shift(k); g[f"dE_l{k}"] = g.dE.shift(k)
    g["dE_lead1"] = g.dE.shift(-1)
    g["moy"] = g.index.month
    g["covid"] = ((g.index >= "2020-03-01") & (g.index <= "2020-12-01")).astype(int)
    g["covid_any3"] = pd.Series(g.covid.values, index=g.index).rolling(3, min_periods=1).max().astype(int)
    g["prelim"] = 0
    if prelim_from is not None:
        g["prelim"] = (g.index >= prelim_from).astype(int)
        g.loc[g.index == prelim_from, "dlq"] = np.nan; g["dlq_l1"] = g.dlq.shift(1)
    return g

BASE = ["dlq_l1", "dN", "dN_l1", "dN_l2", "dE", "dE_l1", "dE_l2"]
SPECS = {"T1_dl_ar": BASE, "T2_with_excise_lead": BASE + ["dE_lead1"]}


def _tt(res, expr):
    T = res.t_test(expr); ci = np.squeeze(T.conf_int())
    return float(np.squeeze(T.effect)), float(np.squeeze(T.sd)), float(ci[0]), float(ci[1]), float(np.squeeze(T.pvalue))


def fit(d, fuel, window, prelim_from=None, hac=3, tag="", drop=None, excl_covid=False, covid_ctrl=False):
    g = prep(d, fuel, prelim_from); out, dg = [], []
    z = g
    if drop is not None: z = z[~((z.index >= drop[0]) & (z.index <= drop[1]))]
    if excl_covid: z = z[z.covid_any3 == 0]
    pre = ("+prelim" if prelim_from is not None else "") + ("+covid" if covid_ctrl else "")
    for sid, terms in SPECS.items():
        zz = z.dropna(subset=["dlq"] + terms)
        f = "dlq ~ " + " + ".join(terms) + " + C(moy)" + pre
        r = smf.ols(f, zz).fit(cov_type="HAC", cov_kwds={"maxlags": hac}); mid = f"{sid}_{fuel}" + (f"|{tag}" if tag else "")
        nz = int((zz.dE.abs() > 1e-6).sum()); tgt = f"dlog_consumption[{fuel}]"; meth = f"OLS on log differences, month FE, HAC({hac}); regressors = VAT-inclusive component changes / lagged retail price"
        def add(term, v, unit="elasticity-like (% per 1% of retail price from this component)"):
            out.append(est_row(AID, mid, tgt, term, v[0], v[1], v[2], v[3], v[4], len(zz), unit, window, meth))
        add("sum_market (net price, lags 0-2)", _tt(r, "dN + dN_l1 + dN_l2 = 0"))
        add("sum_excise (lags 0-2)", _tt(r, "dE + dE_l1 + dE_l2 = 0"))
        add("difference sum_market - sum_excise", _tt(r, "dN + dN_l1 + dN_l2 - dE - dE_l1 - dE_l2 = 0"), "difference of cumulative coefficients")
        if sid == "T2_with_excise_lead": add("excise_lead1 (announcement/anticipation)", _tt(r, "dE_lead1 = 0"))
        add("phi (lagged dlog consumption)", _tt(r, "dlq_l1 = 0"), "coefficient")
        X = r.model.exog; names = r.model.exog_names; cols = [i for i, n in enumerate(names) if n.startswith(("dN", "dE"))]
        vif = float(np.max([variance_inflation_factor(X, i) for i in cols]))
        dg.append(dict(model_id=mid, fuel=fuel, window=window, n_obs=len(zz), n_months_excise_change=nz, corr_dN_dE=float(zz.dN.corr(zz.dE)), max_vif=vif, r2=r.rsquared, adj_r2=r.rsquared_adj,
                       identification_note="excise identified from few months; do not read excise as exogenous" if nz < 8 else ""))
    return out, dg, g
