"""A05.6: regional BEV share of the passenger-car stock versus income and public recharging points (offline, from inputs/)."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "..", "colleague-common", "scripts"))
from wds_utils import *
import matplotlib.ticker
import statsmodels.formula.api as smf
from scipy import stats

t0 = time.time(); TASK = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
AID = "A05.6"
IN = [os.path.join(TASK, "inputs", f) for f in ("aci_region_fuel.csv", "regional_income_nuts2.csv", "regional_charging_nuts2.csv")]
NUTS = {"ITC1": "PIEMONTE", "ITC2": "VALLE D'AOSTA", "ITC3": "LIGURIA", "ITC4": "LOMBARDIA", "ITF1": "ABRUZZO", "ITF2": "MOLISE",
        "ITF3": "CAMPANIA", "ITF4": "PUGLIA", "ITF5": "BASILICATA", "ITF6": "CALABRIA", "ITG1": "SICILIA", "ITG2": "SARDEGNA",
        "ITH1": "TRENTINO ALTO ADIGE", "ITH2": "TRENTINO ALTO ADIGE", "ITH3": "VENETO", "ITH4": "FRIULI VENEZIA GIULIA",
        "ITH5": "EMILIA ROMAGNA", "ITI1": "TOSCANA", "ITI2": "UMBRIA", "ITI3": "MARCHE", "ITI4": "LAZIO"}
FLEET = ["TRENTINO ALTO ADIGE", "VALLE D'AOSTA"]   # regions where company/rental registrations are concentrated (see owner/user check)

aci = pd.read_csv(IN[0])
g = aci.groupby(["year", "basis", "region"])
car = pd.DataFrame({"cars": g.cars.sum(), "bev": aci[aci.fuel == "ELETTRICITA"].groupby(["year", "basis", "region"]).cars.sum()}).fillna({"bev": 0}).reset_index()
undefined = car[car.region == "NON DEFINITO"].copy(); car = car[car.region != "NON DEFINITO"]
car["bev_share_pct"] = 100 * car.bev / car.cars

inc = pd.read_csv(IN[1]).pivot(index=["geo", "year"], columns="measure", values="value").reset_index()
inc["region"] = inc.geo.map(NUTS); inc["pop"] = inc.income_mio_eur * 1e6 / inc.income_eur_hab   # implied population, used to merge Bolzano and Trento
assert inc.region.notna().all()
inc = inc.groupby(["region", "year"])[["income_mio_eur", "pop"]].sum().reset_index()
inc["income_eur_hab"] = inc.income_mio_eur * 1e6 / inc["pop"]
chg = pd.read_csv(IN[2]); chg["region"] = chg.geo.map(NUTS); assert chg.region.notna().all()
chg = chg.groupby(["region", "year"]).recharging_points.sum(min_count=1).reset_index()

own = car[car.basis == "owner"].merge(inc[["region", "year", "income_eur_hab"]], on=["region", "year"], how="left").merge(chg, on=["region", "year"], how="left")
own["points_per_1000_cars"] = 1000 * own.recharging_points / own.cars
assert own.groupby("year").region.nunique().eq(20).all() and not own.duplicated(["region", "year"]).any()
user = car[car.basis == "user"]
panel_out = pd.concat([own, user], ignore_index=True).sort_values(["basis", "year", "region"])
write_csv(panel_out.drop(columns=[]), TASK, "regional_panel.csv")

rows, corr_rows = [], []
def corr(model, d, x, y, window, sample):
    for name, f in (("pearson", stats.pearsonr), ("spearman", stats.spearmanr)):
        r, p = f(d[x], d[y])
        corr_rows.append(est_row(AID, model, y, f"{name}_r({x}; {sample})", r, p=p, n=len(d), unit="correlation", window=window, method=name,
                                 status="descriptive"))
def ols(model, d, formula, window, sample):
    m = smf.ols(formula, d).fit(cov_type="HC3", use_t=True)
    for term in m.params.index:
        if term == "Intercept": continue
        lo, hi = m.conf_int().loc[term]
        rows.append(est_row(AID, model, formula.split("~")[0].strip(), f"{term} ({sample})", m.params[term], m.bse[term], lo, hi, m.pvalues[term], int(m.nobs),
                            "percentage points of stock", window, "OLS HC3, cross-section", "descriptive"))

samples = lambda d: (("all_20", d), ("without_TAA_VdA", d[~d.region.isin(FLEET)]))
for y in range(2019, 2025):
    for s, d in samples(own[own.year == y]):
        corr(f"corr_income_{y}", d, "income_eur_hab", "bev_share_pct", str(y), s)
last = own[own.year == 2025].merge(inc[inc.year == 2024][["region", "income_eur_hab"]].rename(columns={"income_eur_hab": "income_2024"}), on="region")
u = user[user.year == 2025].merge(last[["region", "income_2024", "points_per_1000_cars", "bev_share_pct"]].rename(columns={"bev_share_pct": "owner_share"}), on="region")
for basis, d0, col in (("owner", last, "bev_share_pct"), ("user", u, "bev_share_pct")):
    for s, d in samples(d0):
        corr(f"corr_income_2025_{basis}", d, "income_2024", col, "stock 2025, income 2024", s)
        ols(f"cross_2025_{basis}", d, "bev_share_pct ~ np.log(income_2024) + points_per_1000_cars", "stock 2025, income 2024", s)
for s, d in samples(own[own.year == 2024]):
    ols("cross_2024_owner", d, "bev_share_pct ~ np.log(income_eur_hab) + points_per_1000_cars", "2024", s)
# change in share 2019-2025 against initial income
wide = own.pivot(index="region", columns="year", values="bev_share_pct")
ch = pd.DataFrame({"region": wide.index, "change_pp": (wide[2025] - wide[2019]).values}).merge(
    own[own.year == 2019][["region", "income_eur_hab"]], on="region")
for s, d in samples(ch):
    corr("corr_change_2019_2025", d, "income_eur_hab", "change_pp", "change 2019-2025, income 2019", s)
    ols("change_2019_2025", d, "change_pp ~ np.log(income_eur_hab)", "change 2019-2025", s)
write_csv(pd.DataFrame(corr_rows + rows, columns=EST_COLS), TASK, "associations.csv")

# gap between the richer and poorer half (ranked on 2019 income), pooled stock shares
rich = set(own[own.year == 2019].nlargest(10, "income_eur_hab").region)
own["half"] = np.where(own.region.isin(rich), "higher_income_10", "lower_income_10")
gap_rows = []
for s, d in samples(own):
    h = d.groupby(["year", "half"])[["bev", "cars"]].sum(); sh = (100 * h.bev / h.cars).unstack("half")
    gap_rows.append(sh.assign(gap_pp=sh.higher_income_10 - sh.lower_income_10, ratio=sh.higher_income_10 / sh.lower_income_10, sample=s).reset_index())
gap = pd.concat(gap_rows); write_csv(gap, TASK, "income_gap.csv")

SRC = "ACI Autoritratto (CC BY 4.0); Eurostat nama_10r_2hhinc, road_if_rchtot"
d = u[["region", "income_2024", "owner_share", "bev_share_pct"]].rename(columns={"bev_share_pct": "user_share"}).sort_values("income_2024")
fig, ax = plt.subplots(figsize=(8, 5.5))
ax.scatter(d.income_2024 / 1000, d.owner_share, color="#888888", label="by region of the registered owner")
ax.scatter(d.income_2024 / 1000, d.user_share, color=COL["BEV"], label="by region of the user")
for r in d.itertuples():
    ax.plot([r.income_2024 / 1000] * 2, [r.owner_share, r.user_share], color="#bbbbbb", lw=0.8, zorder=0)
    ax.annotate(r.region.title(), (r.income_2024 / 1000, r.user_share), fontsize=6, xytext=(3, 0), textcoords="offset points")
ax.set_yscale("log"); ax.yaxis.set_major_locator(matplotlib.ticker.FixedLocator([0.3, 0.5, 1, 2, 3])); ax.yaxis.set_major_formatter(matplotlib.ticker.FixedFormatter(["0.3", "0.5", "1", "2", "3"])); ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
ax.set_xlabel("Disposable income per inhabitant 2024 (thousand EUR)"); ax.set_ylabel("Electric cars, % of passenger-car stock 2025 (log scale)")
ax.set_title("Electric-car share and regional income, 2025"); ax.legend(frameon=False)
save_fig(fig, TASK, "F1_income_bev_share_2025", d, source=SRC)
pl = gap[gap["sample"] == "without_TAA_VdA"]
fig, ax = plt.subplots(figsize=(7.5, 4.2))
ax.plot(pl.year, pl.higher_income_10, marker="o", color=COL["BEV"], label="higher-income half")
ax.plot(pl.year, pl.lower_income_10, marker="o", color="#888888", label="lower-income half")
ax.set_ylabel("Electric cars, % of stock"); ax.set_title("Electric-car share by regional income group (18 regions)"); ax.legend(frameon=False)
save_fig(fig, TASK, "F2_income_group_share", pl, source=SRC, note="Trentino-Alto Adige and Aosta Valley excluded")

nd = 100 * undefined[(undefined.basis == "owner")].set_index("year").cars / aci[aci.basis == "owner"].groupby("year").cars.sum()
natl = own.groupby("year").bev.sum() + undefined[undefined.basis == "owner"].set_index("year").bev
write_json({"regions": 20, "years": [2019, 2025], "trentino_alto_adige": "Bolzano and Trento merged (ACI publishes one region)",
            "unattributed_cars_pct_max": round(float(nd.max()), 4), "bev_national_with_unattributed": {int(k): int(v) for k, v in natl.items()},
            "income_last_year": 2024, "charging_years": [2023, 2025]}, os.path.join(dirs(TASK)["outputs"], "qa.json"))
run_manifest(TASK, AID, IN, "2019-2025 (income to 2024, charging 2023-2025)", {"bev_share_pct": "ELETTRICITA cars / all passenger cars, end of year"},
             len(aci), len(panel_out), t0)
print(pd.DataFrame(corr_rows)[["model_id", "term", "estimate", "p_value"]].to_string())
print(pd.DataFrame(rows)[["model_id", "term", "estimate", "ci_low", "ci_high", "p_value"]].to_string())
print(gap.to_string())
print(d.to_string())
