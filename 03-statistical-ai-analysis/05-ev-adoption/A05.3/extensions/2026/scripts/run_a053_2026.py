"""A05.3 2026 extension [D]: persistence profile of the ECO2024 event out to Oct 2026 (rel +29). No Ecobonus event for M1 plug-ins is dated in 2026
(DPCM 10 Jun 2026 / DD 27 Jul 2026 cover N1/N2 and retrofit terms only), so no new 2026 event is created."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "scripts"))
from a053_lib import *
t0 = time.time()
TASK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
mob = pd.concat([panel("mobility_country_monthly"), panel("mobility_country_monthly_2026")], ignore_index=True)
m = italy(mob); assert m.index.is_unique
cal = pd.read_csv(os.path.join(COMMON_OUT, "ecobonus_event_calendar.csv"), parse_dates=["t0_month"]); cal = cal[cal.event_id == "ECO2024_DPCM"]
ep = event_panel(m, cal, -6, 29); write_csv(ep, TASK, "event_panel_eco2024_long.csv")
rows = []
for lo, hi in [(1, 6), (7, 12), (13, 18), (19, 24), (25, 29)]:
    for c in ["bev_share_yoy_pp", "phev_share_yoy_pp", "bev_registrations_yoy_pct", "phev_registrations_yoy_pct"]:
        g = ep.set_index("rel_month"); pre = g.loc[-6:-1, c]; post = g.loc[lo:hi, c]; d, se, l, h, p = welch(pre, post)
        rows.append(dict(event_id="ECO2024_DPCM", outcome=c, post_window=f"+{lo}..+{hi}", calendar=f"{g.loc[lo,'month'].date()}..{g.loc[hi,'month'].date()}", pre_mean=pre.mean(), post_mean=post.mean(), post_minus_pre=d, ci_low=l, ci_high=h, n_pre=int(pre.notna().sum()), n_post=int(post.notna().sum())))
wd = pd.DataFrame(rows); write_csv(wd, TASK, "persistence_windows.csv")
fig, axs = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
for ax, (c, lab) in zip(axs, [("bev_share_yoy_pp", "BEV"), ("phev_share_yoy_pp", "PHEV")]):
    ax.plot(ep.rel_month, ep[c], "o-", color=COL[lab]); ax.axvline(0, color="k", lw=.7); ax.axhline(0, color="k", lw=.4); ax.set_ylabel(f"{lab} share YoY change (pp)")
    ax.axvspan(18.5, 29.5, color="#eeeeee", label="2026 months"); ax.legend(frameon=False, loc="upper right")
axs[1].set_xlabel("months from t0 = 2024-05 (rel 0 = partial exposure)"); axs[0].set_title("ECO2024: BEV/PHEV share change vs same month of previous year, -6..+29 months")
save_fig(fig, TASK, "A05.3x26_fig01_eco2024_persistence", ep[["rel_month", "month", "bev_share_yoy_pp", "phev_share_yoy_pp", "bev_registrations", "phev_registrations"]], "Ember vintage 901e40e7", "Months after +12 compare against months already affected by the policy; interpret as changes in momentum.")
write_json({"months": int(len(ep)), "missing_values": int(ep[OUTC].isna().sum().sum()), "last_month": str(ep.month.max().date()), "new_2026_event": "none for M1 plug-ins (2026 DPCM/DD terms cover N1/N2 and retrofit only)"}, os.path.join(TASK, "outputs", "qa.json"))
run_manifest(TASK, "A05.3-ext2026", [os.path.join(COMMON_OUT, "mobility_country_monthly.parquet"), os.path.join(COMMON_OUT, "mobility_country_monthly_2026.parquet")], "2023-11..2026-10", "ECO2024 profile rel -6..+29", len(m), len(wd), t0)
print(wd.round(2).to_string())
