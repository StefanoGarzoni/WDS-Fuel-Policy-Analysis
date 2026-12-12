"""A05.3 event study helpers: Italy Ecobonus, descriptive [D] pre/post profiles with Welch intervals (not causal)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "colleague-common", "scripts"))
from wds_utils import *
from scipy import stats
AID = "A05.3"
OUTC = ["bev_registrations", "phev_registrations", "all_registrations", "bev_share_pct", "phev_share_pct", "bev_share_yoy_pp", "phev_share_yoy_pp", "bev_registrations_yoy_pct", "phev_registrations_yoy_pct"]


def italy(mob):
    m = mob[mob.iso3 == "ITA"].sort_values("month").set_index("month")[["all_registrations", "bev_registrations", "phev_registrations", "bev_share_pct", "phev_share_pct"]].copy()
    for k in ["bev", "phev"]:
        m[f"{k}_share_yoy_pp"] = m[f"{k}_share_pct"].diff(12); m[f"{k}_registrations_yoy_pct"] = 100 * (m[f"{k}_registrations"] / m[f"{k}_registrations"].shift(12) - 1)
    return m


def event_panel(m, cal, lo, hi, shift=0):
    rows = []
    for _, e in cal.iterrows():
        t0 = pd.Timestamp(e.t0_month) + pd.DateOffset(months=shift)
        for r in range(lo, hi + 1):
            mo = t0 + pd.DateOffset(months=r)
            d = dict(event_id=e.event_id, rel_month=r, month=mo, t0_shift_months=shift, exposure_fraction=e.exposure_fraction_first_month if (r == 0 and shift == 0) else (1.0 if r >= 0 else 0.0))
            for c in OUTC: d[c] = m[c].get(mo, np.nan)
            rows.append(d)
    return pd.DataFrame(rows)


def welch(pre, post):
    pre, post = pre.dropna(), post.dropna()
    if len(pre) < 3 or len(post) < 3: return (np.nan,) * 5
    d = post.mean() - pre.mean(); v = pre.var(ddof=1) / len(pre) + post.var(ddof=1) / len(post); se = np.sqrt(v)
    df = v ** 2 / ((pre.var(ddof=1) / len(pre)) ** 2 / (len(pre) - 1) + (post.var(ddof=1) / len(post)) ** 2 / (len(post) - 1)); tc = stats.t.ppf(.975, df)
    return d, se, d - tc * se, d + tc * se, 2 * stats.t.sf(abs(d / se), df)


def windows(ep, pre_lo, post_lo, post_hi, window_label, tag):
    est, win = [], []
    for eid, g in ep.groupby("event_id"):
        g = g.set_index("rel_month")
        for c in OUTC:
            pre = g.loc[pre_lo:-1, c]; post = g.loc[post_lo:post_hi, c]
            d, se, lo, hi, p = welch(pre, post)
            unit = "pp" if c.endswith(("share_pct", "yoy_pp")) else "%" if c.endswith("yoy_pct") else "vehicles/month"
            win.append(dict(event_id=eid, outcome=c, window=window_label, spec=tag, n_pre=int(pre.notna().sum()), n_post=int(post.notna().sum()), pre_mean=pre.mean(), post_mean=post.mean(), month_minus1=g[c].get(-1, np.nan), post_minus_pre=d,
                            ratio_post_over_pre=(post.mean() / pre.mean() if pre.mean() not in (0, np.nan) and unit == "vehicles/month" else np.nan), missing_months=int(pre.isna().sum() + post.isna().sum())))
            est.append(est_row(AID, f"{eid}|{tag}", c, f"mean(rel {post_lo}..{post_hi}) - mean(rel {pre_lo}..-1)", d, se, lo, hi, p, int(pre.notna().sum() + post.notna().sum()), unit, window_label, "difference in means, Welch 95% CI (ignores autocorrelation)", "descriptive"))
    return pd.DataFrame(est), pd.DataFrame(win)
