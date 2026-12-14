import os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from a053_lib import *
t0 = time.time()
TASK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
cal = pd.read_csv(os.path.join(COMMON_OUT, "ecobonus_event_calendar.csv"), parse_dates=["t0_month", "effective_date", "applies_from_terms", "public_known_date", "enacted_date"])
# booking dates are not in the DB: external, hand-confirmed input with its sources (t0 is unaffected)
EXT = os.path.join(TASK, "inputs", "external_booking_dates.csv")
x = pd.read_csv(EXT).set_index("event_id")
for c in ["opening_date", "exhaustion_date"]:
    cal[c] = cal.event_id.map(x[c])
    cal[c + "_status"] = cal.event_id.map(x[c + "_status"])
for c in ["opening_source", "exhaustion_source", "exhaustion_band", "accessed"]:
    cal[c] = cal.event_id.map(x[c])
cal.to_csv(os.path.join(TASK, "outputs", "ecobonus_event_calendar.csv"), index=False, date_format="%Y-%m-%d")
mob = panel("mobility_country_monthly"); m = italy(mob)
EV = {}
# ---- grant scenarios from incentive terms (term_id traceable)
T = pd.read_parquet(os.path.join(COMMON_OUT, "extracts", "incentive_terms.parquet")).set_index("term_id")
def A(i): return float(T.loc[i, "amount_eur"])
sc = []
def add(eid, band, no_s, s_extra_label, base_no, base_s, add_no, add_s, ids, cap):
    sc.append(dict(event_id=eid, co2_band_g_km=band, base_no_scrappage_eur=base_no, base_with_scrappage_eur=base_s, extra_no_scrappage_eur=add_no, extra_with_scrappage_eur=add_s,
                   total_no_scrappage_eur=base_no + add_no, total_with_scrappage_eur=base_s + add_s, price_cap_eur=cap, term_ids=ids, note=s_extra_label))
add("ECO2020_DL104", "0-20", 1, "additional amounts (art. 74(1)) need seller discount >= amount; scrappage of >10-year-old vehicle for the larger figure; treated as additive to Law 145/2018 base", A("T123"), A("T122"), A("T133"), A("T132"), "T122,T123,T132,T133", 50000)
add("ECO2020_DL104", "21-60", 1, "as above", A("T125"), A("T124"), A("T135"), A("T134"), "T124,T125,T134,T135", 50000)
add("ECO2022_DPCM", "0-20", 1, "base EUR 3000 + scrappage add-on below Euro 5", A("T035"), A("T035") , 0.0, A("T036"), "T035,T036", 35000)
add("ECO2022_DPCM", "21-60", 1, "base EUR 2000 + scrappage add-on", A("T037"), A("T037"), 0.0, A("T038"), "T037,T038", 35000)
add("ECO2024_DPCM", "0-20", 1, "base 6000 + scrappage add-on 3000-5000 by Euro class (max shown; Euro 5 special case art. 3(2) EUR 8000 not included)", A("T047"), A("T047"), 0.0, A("T048"), "T047,T048,T049,T050", 35000)
add("ECO2024_DPCM", "21-60", 1, "base 4000 + scrappage add-on 1500-4000 (max shown)", A("T051"), A("T051"), 0.0, A("T052"), "T051,T052,T053,T054", 35000)
gs = pd.DataFrame(sc); write_csv(gs, TASK, "grant_scenarios.csv")
# ---- event panel and estimates
LO, HI = -6, 6
ep = event_panel(m, cal, LO, HI); write_csv(ep, TASK, "event_panel.csv")
ests, wins = [], []
for tag, kw in [("main_pre-6..-1_post0..6", dict(ep=ep, pre_lo=-6, post_lo=0, post_hi=6, window_label="-6..+6")),
                ("excl_partial_month0_post1..6", dict(ep=ep, pre_lo=-6, post_lo=1, post_hi=6, window_label="-6..+6")),
                ("window_-3..+3_post0..3", dict(ep=event_panel(m, cal, -3, 3), pre_lo=-3, post_lo=0, post_hi=3, window_label="-3..+3")),
                ("t0_next_full_month_post0..6", dict(ep=event_panel(m, cal, -6, 6, shift=1), pre_lo=-6, post_lo=0, post_hi=6, window_label="-6..+6 (t0 = first full month)"))]:
    e, w = windows(tag=tag, **kw); ests.append(e); wins.append(w)
est = pd.concat(ests); win = pd.concat(wins); write_csv(est, TASK, "event_estimates.csv"); write_csv(win, TASK, "event_windows.csv")
# ---- figures
cs = {"ECO2020_DL104": "#1b9e77", "ECO2022_DPCM": "#d95f02", "ECO2024_DPCM": "#7570b3"}
fig, ax = plt.subplots(figsize=(10, 3.6))
for k, c in [("bev_share_pct", COL["BEV"]), ("phev_share_pct", COL["PHEV"])]: ax.plot(m.index, m[k], color=c, label=k.split("_")[0].upper())
for _, e in cal.iterrows(): ax.axvline(e.t0_month, color=cs[e.event_id], ls="--"); ax.text(e.t0_month, ax.get_ylim()[1] * .95, f" {e.event_id}\n eff. {e.applies_from_terms.date()}", fontsize=7, va="top", color=cs[e.event_id])
ax.set_ylabel("% of new registrations"); ax.legend(frameon=False, loc="upper left"); ax.set_title("Italy BEV/PHEV share with Ecobonus event months (t0 = month containing the effective date)")
save_fig(fig, TASK, "A05.3_fig01_timeline", m.reset_index()[["month", "bev_share_pct", "phev_share_pct"]].merge(cal[["t0_month", "event_id", "applies_from_terms"]], left_on="month", right_on="t0_month", how="left"), "Ember; wds.policy_events / v_incentive_terms", "Booking dates and fund availability: see inputs/external_booking_dates.csv.")
fig, axs = plt.subplots(2, 3, figsize=(13, 6), sharex=True)
for j, (_, e) in enumerate(cal.iterrows()):
    g = ep[ep.event_id == e.event_id]
    for i, (c, lab) in enumerate([("bev_share_yoy_pp", "BEV"), ("phev_share_yoy_pp", "PHEV")]):
        ax = axs[i, j]; pre = g[g.rel_month < 0][c]; mu, sd = pre.mean(), pre.std()
        ax.axhspan(mu - 1.96 * sd, mu + 1.96 * sd, color=COL[lab], alpha=.12); ax.plot(g.rel_month, g[c], "o-", color=COL[lab]); ax.axvline(0, color="k", lw=.7); ax.axhline(0, color="k", lw=.4)
        ax.set_title(f"{e.event_id}: {lab} share, YoY change (pp)", fontsize=9); ax.set_xlabel("months from t0 (partial exposure at 0)")
save_fig(fig, TASK, "A05.3_fig02_event_plot_yoy_pp", ep[["event_id", "rel_month", "month", "bev_share_yoy_pp", "phev_share_yoy_pp", "exposure_fraction"]], "Ember", "Band = pre-event mean +/-1.96 SD (rel -6..-1), not a confidence interval for an effect. ECO2020 pre-window is the pandemic.")
fig, axs = plt.subplots(1, 3, figsize=(13, 3.6))
for ax, (_, e) in zip(axs, cal.iterrows()):
    g = ep[ep.event_id == e.event_id]
    ax.plot(g.rel_month, g.bev_registrations, "o-", color=COL["BEV"], label="BEV"); ax.plot(g.rel_month, g.phev_registrations, "o-", color=COL["PHEV"], label="PHEV"); ax.axvline(0, color="k", lw=.7); ax.set_title(e.event_id, fontsize=9); ax.set_xlabel("months from t0")
axs[0].legend(frameon=False); axs[0].set_ylabel("new registrations / month")
save_fig(fig, TASK, "A05.3_fig03_event_levels", ep[["event_id", "rel_month", "month", "bev_registrations", "phev_registrations"]], "Ember", "Levels, not seasonally adjusted.")
k = est[(est.model_id.str.endswith("main_pre-6..-1_post0..6")) & (est.target.isin(["bev_share_yoy_pp", "phev_share_yoy_pp"]))]
fig, ax = plt.subplots(figsize=(8, 3.8))
for i, (_, r) in enumerate(k.iterrows()):
    ax.errorbar(r.estimate, i, xerr=[[r.estimate - r.ci_low], [r.ci_high - r.estimate]], fmt="o", color=COL["BEV" if r.target.startswith("bev") else "PHEV"], capsize=3)
ax.set_yticks(range(len(k))); ax.set_yticklabels([f"{a.split('|')[0]} {b[:4].upper()}" for a, b in zip(k.model_id, k.target)], fontsize=8); ax.axvline(0, color="k", lw=.6)
ax.set_xlabel("post (0..+6) minus pre (-6..-1) mean of YoY share change, pp (Welch 95% CI)"); ax.set_title("Pre/post comparison by event")
save_fig(fig, TASK, "A05.3_fig04_pre_post", k, "Ember", "Descriptive; overlapping events, anticipation and pandemic confound. Not causal.")
fig, ax = plt.subplots(figsize=(8, 3.6)); w = gs.copy(); x = np.arange(len(w))
ax.bar(x - .2, w.total_no_scrappage_eur, .4, color="#bbbbbb", label="no scrappage"); ax.bar(x + .2, w.total_with_scrappage_eur, .4, color="#7b3fa0", label="with scrappage (max)")
ax.set_xticks(x); ax.set_xticklabels([f"{a}\nCO2 {b}" for a, b in zip(w.event_id, w.co2_band_g_km)], fontsize=6.5); ax.set_ylabel("EUR per vehicle (statutory)"); ax.legend(frameon=False); ax.set_title("Statutory grant per vehicle by event (not funds spent)")
save_fig(fig, TASK, "A05.3_fig05_grant_scenarios", gs, "wds.v_incentive_terms", "Maximum statutory amounts; allocated funds and actual take-up differ.")
write_json({"events": len(cal), "event_ids_unique": bool(cal.event_id.is_unique), "panel_rows": len(ep), "missing_values_in_panel": int(ep[OUTC].isna().sum().sum()), "opening_dates_missing": int(cal.opening_date.isna().sum()), "blank_exhaustion_dates": int(cal.exhaustion_date.isna().sum()),
            "exhaustion_status_by_event": dict(zip(cal.event_id, cal.exhaustion_date_status)),
            "events_selected_before_looking_at_registrations": True, "dropped_candidate": "Ecobonus 2019 (Law 145/2018, effective 2019-03-01): only 2 pre-months in Ember window (-6 not available)"}, os.path.join(TASK, "outputs", "qa.json"))
run_manifest(TASK, "A05.3", [os.path.join(COMMON_OUT, "mobility_country_monthly.parquet"), os.path.join(COMMON_OUT, "ecobonus_event_calendar.csv"), EXT], "2019-01..2025-12", "t0 = month containing effective date; pre -6..-1; post 0..+6; YoY pp vs same month previous year", len(m), len(est), t0)
pd.set_option("display.width", 250, "display.max_colwidth", 60)
print(est[est.model_id.str.endswith("main_pre-6..-1_post0..6") | est.model_id.str.endswith("excl_partial_month0_post1..6")].query("target in ['bev_share_yoy_pp','phev_share_yoy_pp','bev_registrations','phev_registrations']")[["model_id", "target", "estimate", "ci_low", "ci_high", "p_value", "n_obs"]].round(2).to_string())
print(win[win.spec.str.startswith("main")].query("outcome in ['bev_registrations','phev_registrations','bev_share_pct','phev_share_pct']")[["event_id", "outcome", "pre_mean", "post_mean", "month_minus1", "ratio_post_over_pre"]].round(2).to_string()); print(gs.to_string())
