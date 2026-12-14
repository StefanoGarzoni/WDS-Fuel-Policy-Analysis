"""Check synthesis values from the tracked analytical tables. No SQL or model training."""

from pathlib import Path
import json, re, hashlib

BASE = Path(__file__).resolve().parents[2]
P = BASE.name + "/"


def get(name):
    return (BASE.parent / name).read_bytes()


def txt(name):
    return get(name).decode()


def mapping(name):
    return json.loads(txt(name))


T = [p.relative_to(BASE.parent).as_posix() for p in BASE.rglob("README.md")]

import numpy as np, pandas as pd, io, ast
from scipy.stats import spearmanr


def byid(name):
    return next(
        p[:-9] for p in T if ("/" + name + "/README.md") in p and p.startswith(P)
    )


def df(name, f):
    return pd.read_csv(io.BytesIO(get(byid(name) + f)))


def output(name, f):
    return df(name, "outputs/" + f + ".csv")


def close(a, b):
    np.testing.assert_allclose(a, b, rtol=1.0e-8, atol=1.0e-10)


aci = df("A05.6", "inputs/aci_region_fuel.csv")
for sheet in mapping(byid("A05.6") + "inputs/aci_region_fuel_source.json")["sheets"]:
    sample = aci[(aci.year == sheet["year"]) & (aci.basis == sheet["basis"])]
    assert sample.cars.sum() == sheet["national_total"]
b = aci[aci.fuel == "ELETTRICITA"]
q = mapping(byid("A05.6") + "outputs/qa.json")
assert {
    str(y): int(g.cars.sum()) for y, g in b[b.basis == "owner"].groupby("year")
} == q["bev_national_with_unattributed"]
ac = aci.groupby(["year", "basis", "region"]).cars.sum()
be = b.groupby(["year", "basis", "region"]).cars.sum()
p = output("A05.6", "regional_panel")
assert len(p) == 160 and not p.duplicated(["year", "basis", "region"]).any()
for r in p.itertuples():
    k = (r.year, r.basis, r.region)
    close(
        [r.cars, r.bev, r.bev_share_pct],
        [ac[k], be.get(k, 0), 100 * be.get(k, 0) / ac[k]],
    )
nuts = ast.literal_eval(
    re.search("NUTS = (\\{.*?\\})", txt(byid("A05.6") + "scripts/run_a056.py"), re.S)[1]
)
h = (
    df("A05.6", "inputs/regional_income_nuts2.csv")
    .pivot(index=["geo", "year"], columns="measure", values="value")
    .reset_index()
)
h["region"] = h.geo.map(nuts)
h["pop"] = h.income_mio_eur * 1e6 / h.income_eur_hab
g = h.groupby(["region", "year"]).sum(numeric_only=True)
inc = g.income_mio_eur * 1e6 / g["pop"]
for r in p[p.year < 2025].itertuples():
    close(r.income_eur_hab, inc[r.region, r.year])
gap = output("A05.6", "income_gap")
own = p[p.basis == "owner"]
rich = set(own[own.year == 2019].nlargest(10, "income_eur_hab").region)
for r in gap.itertuples():
    d = own[own.year == r.year]
    if r.sample != "all_20":
        d = d[~d.region.isin(["TRENTINO ALTO ADIGE", "VALLE D'AOSTA"])]

    def share(t):
        return t.bev.sum() * 100 / t.cars.sum()

    a = share(d[d.region.isin(rich)])
    b = share(d[~d.region.isin(rich)])
    close(
        [a, b, a - b, a / b], [r.higher_income_10, r.lower_income_10, r.gap_pp, r.ratio]
    )
rho = []
for (year, basis), d in p.groupby(["year", "basis"]):
    x = [inc[z, min(year, 2024)] for z in d.region]
    rho.append(float(spearmanr(x, d.bev_share_pct).statistic))
print("rho", rho)
assert np.round([min(rho), max(rho), rho[-1]], 2).tolist() == [0.81, 0.88, 0.83]
print("all regional totals, shares and 14 group comparisons verified")
ints = output("A06.1", "skill_intervals")
assert len(ints) == 24
for fname in [
    "outputs/predictions.csv",
    "extensions/2026/outputs/predictions_2026.csv",
]:
    pred = df("A06.1", fname)
    for (sample, ds, model), w in pred[
        pred.set.str.startswith(("test", "ext"))
    ].groupby(["set", "dataset", "model"]):
        for base, col in [
            ("naive_zero_change", "base_naive"),
            ("seasonal_naive_lag12", "base_seasonal"),
        ]:
            err = abs(w.target - w.pred) - abs(w.target - w[col])
            z = err.groupby(w.month).agg(["sum", "size"])
            n = len(z)
            blocks = np.random.default_rng(42).integers(n, size=(5000, (n + 2) // 3))
            ix = ((blocks[:, :, None] + np.arange(3)) % n).reshape(5000, -1)[:, :n]
            samplemean = z["sum"].values[ix].sum(axis=1) / z["size"].values[ix].sum(
                axis=1
            )
            row = ints[
                (ints.period == sample)
                & (ints.dataset == ds)
                & (ints.model == model)
                & (ints.baseline == base)
            ].iloc[0]
            close(
                [err.mean(), *np.quantile(samplemean, [0.025, 0.975])],
                [row.mae_difference, row.ci_low, row.ci_high],
            )
            if (
                sample.startswith("test")
                and base == "naive_zero_change"
                and model == "ridge"
            ):
                print(
                    ds,
                    np.mean(abs(w.target - w.pred)),
                    np.mean(abs(w.target - w.base_naive)),
                    np.mean(abs(w.target - w.base_seasonal)),
                )
print("All 24 skill intervals verified")
a = output("A04.1", "annual_totals").pivot(
    index="year", columns="fuel", values="total_tonnes"
)
close(((a.loc[2025] / a.loc[2019] - 1) * 100).round(1), [-2.3, 21.8])
b = output("A04.2", "elasticities")
e = b[(b.model_id == "M2c_dl_ar_petrol") & b.term.str.contains("sum_beta")].iloc[0]
assert round(e.estimate, 2) == 0.66 and e.ci_low < 0 < e.ci_high
c = output("A04.3", "coefficients")
z = c[
    c.model_id.isin(["T1_dl_ar_petrol", "T1_dl_ar_diesel"])
    & c.term.str.startswith(("sum_", "difference"))
]
assert len(z) == 6 and ((z.ci_low < 0) & (z.ci_high > 0)).all()
assert output("A04.3", "excise_change_months").groupby(
    "fuel"
).month.nunique().tolist() == [6, 6]
d = output("A05.1", "registrations_annual")
r = d[(d.iso3 == "ITA") & (d.year == 2025)].iloc[0]
close(
    np.round(
        [
            100 * r.bev_registrations / r.all_registrations,
            100 * r.ev_registrations / r.all_registrations,
        ],
        2,
    ),
    [6.17, 12.63],
)
d = output("A05.2", "coefficients")
e = d[(d.model_id == "S1_dl0-3_bev_petrol") & d.term.str.startswith("sum")].iloc[0]
close(np.round([e.estimate, e.ci_low, e.ci_high], 2), [0.41, -1.05, 1.87])
e = output("A05.3", "ecobonus_event_calendar")
assert (
    len(e) == 3
    and e.opening_date.notna().all()
    and e.exhaustion_date.notna().sum() == 1
)
h = df("A05.4", "extensions/2026/outputs/coefficients_2026.csv")
assert (
    h.iloc[0].ci_low < 0 < h.iloc[0].ci_high
    and h.iloc[2].ci_low < 0 < h.iloc[2].ci_high
)
a = output("A05.5", "cost_scenarios")
close(
    a.loc[a.semester == "2025-S2"].iloc[0, 5:8].astype(float).round(2),
    [11.1, 9.06, 5.34],
)
d = df("A06.2", "extensions/2026/outputs/ablation_2026.csv")
close(
    d[
        (d.dataset == "bev_share_panel")
        & (d.model == "ridge")
        & d.feature_set.str.startswith("drop_D")
    ].delta_mae_vs_full.round(3),
    [-0.001, 0.009],
)
for m in BASE.rglob("outputs/run_manifest.json"):
    rel = m.relative_to(BASE).as_posix()
    if not rel.startswith(
        (
            "04-fuel-demand/",
            "05-ev-adoption/",
            "06-machine-learning/colleague/",
            "colleague-common/",
            "07-scientific-synthesis/",
        )
    ):
        continue
    manifest = json.loads(m.read_bytes())
    for k, h in manifest["output_sha256"].items():
        if k.endswith(".gitkeep"):
            continue
        assert hashlib.sha256((m.parent / k).read_bytes()).hexdigest() == h, (rel, k)
    for k, h in manifest.get("input_manifests", {}).items():
        assert hashlib.sha256((BASE.parent / k).read_bytes()).hexdigest() == h, k
print("All main checks passed")
