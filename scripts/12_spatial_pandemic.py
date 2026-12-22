"""Spatial clustering of the event (Moran's I) and pandemic checks.

A. Moran's I. For every pool date d the cell anomaly is the within-day contrast minus the
   cell's mean over the other pool dates (the cell-level version of T_y(d)). Moran's I of
   the anomaly across cells (queen contiguity of geohash-6 cells, row-standardized) gives
   one number per date; the event is tested against the placebo dates like the main
   estimate. Local Moran (LISA) of the five-year mean event anomaly gives the map.
B. Pandemic. Autumn 2020 had remote schooling and curfews from 20 November 2020
   (weekday 21:00-05:00 from 1 December). The 2020 pool is cut to dates before
   20 November, and the years 2020 (and 2020-21) are dropped, for both the main design
   and the precision-weighted regression.
Writes data/derived/spatial_*.csv, pandemic_*.csv and figures/lisa_map.*.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from saygi import calendar as cal
from saygi import dateri, geo, panel, plots, pooled

OUT, FIG = Path("data/derived"), Path("figures")
spec = importlib.util.spec_from_file_location("est03", Path(__file__).parent / "03_estimate.py")
est = importlib.util.module_from_spec(spec)
spec.loader.exec_module(est)

CLOSURE = pd.Timestamp("2020-11-20")  # remote schooling and weekend curfews from this day


# ------------------------------------------------------------------ A. Moran's I
def anomalies(cd, y, dates):
    """Cells x dates anomaly matrix (contrast minus mean of the other pool dates)."""
    C = pooled.contrast_matrix(cd, dates)
    ev = cal.event(y)
    C = C[C[ev].notna() & (C.notna().mean(axis=1) >= 0.75)]
    s, n = C.sum(axis=1, skipna=True), C.notna().sum(axis=1)
    A = C.copy()
    for d in dates:
        A[d] = C[d] - (s - C[d]) / (n - 1)
    cls = pd.cut(
        pooled.baseline_speed(cd, dates).reindex(C.index), pooled.BINS, right=False,
        labels=pooled.LABELS,
    ).astype(str)  # fmt: skip
    return A, cls


def moran_by_date(A, cls_of, classes=("all", "<30", "50-70")):
    rows = []
    for c in classes:
        sub = A if c == "all" else A[(cls_of == c).to_numpy()]
        for d in A.columns:
            x = sub[d].dropna()
            cells, W = geo.queen_weights(x.index)
            rows.append(dict(cls=c, date=d, I=geo.morans_i(x.to_numpy(), W), n=len(x),
                             links=int(W.nnz)))  # fmt: skip
    return pd.DataFrame(rows)


def lisa(A_ev: pd.Series, perms=999, seed=0):
    """Local Moran with conditional permutation p-values."""
    cells, W = geo.queen_weights(A_ev.index)
    x = A_ev.reindex(cells).to_numpy()
    z = (x - x.mean()) / x.std()
    Ii = z * (W @ z)
    rng = np.random.default_rng(seed)
    W = W.tocsr()
    p = np.ones(len(z))
    for i in range(len(z)):
        nb = W.indices[W.indptr[i] : W.indptr[i + 1]]
        if len(nb) == 0:
            continue
        w = W.data[W.indptr[i] : W.indptr[i + 1]]
        others = np.delete(z, i)
        draws = np.array([w @ rng.choice(others, len(nb), replace=False) for _ in range(perms)])
        sim = z[i] * draws
        p[i] = ((np.abs(sim) >= abs(Ii[i])).sum() + 1) / (perms + 1)
    lag = W @ z
    q = np.select([(z > 0) & (lag > 0), (z < 0) & (lag < 0), (z > 0) & (lag < 0)],
                  ["HH", "LL", "HL"], "LH")  # fmt: skip
    return pd.DataFrame({"GEOHASH": cells, "z": z, "lag": lag, "I": Ii, "p": p, "quad": q})


def lisa_map(L: pd.DataFrame, path):
    from matplotlib.patches import Rectangle

    fig, ax = plt.subplots(figsize=(6.2, 3.6))
    for g in geo.district_polygons().values():
        for poly in getattr(g, "geoms", [g]):
            xs, ys = poly.exterior.xy
            ax.plot(xs, ys, color=plots.GRID, lw=0.4, zorder=1)
    col = {"LL": plots.EVENT, "HH": "#c2410c"}
    for _, r in L.iterrows():
        x0, y0, x1, y1 = geo.geohash_bbox(r.GEOHASH)
        sig = r.p < 0.05 and r.quad in col
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, lw=0,
                               color=col[r.quad] if sig else "#cfcdc8", zorder=2))  # fmt: skip
    ax.set_xlim(L.GEOHASH.map(lambda g: geo.geohash_bbox(g)[0]).min() - 0.02, 29.45)
    ax.set_ylim(40.80, 41.30)
    ax.set_aspect(1 / np.cos(np.radians(41.0)))
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    h = [Rectangle((0, 0), 1, 1, color=c) for c in (plots.EVENT, "#c2410c", "#cfcdc8")]
    ax.legend(h, ["Slower than usual, among slower cells (LL)",
                  "Faster than usual, among faster cells (HH)", "Not significant"],
              loc="upper center", bbox_to_anchor=(0.5, 0.0), fontsize=7, ncol=3)  # fmt: skip
    plots._save(fig, path)


def part_a(cd):
    have = set(cd.date.unique())
    per, evA = [], []
    for y in cal.YEARS:
        dates = [d for d in cal.pool(y) if d in have]
        A, cls_of = anomalies(cd, y, dates)
        m = moran_by_date(A, cls_of).assign(year=y)
        m["k"] = (m.date - cal.event(y)).dt.days // 7
        per.append(m)
        # event anomaly in units of the cell's placebo-date spread
        sd = A.drop(columns=cal.event(y)).std(axis=1)
        evA.append((A[cal.event(y)] / sd).rename(y))
    mi = pd.concat(per, ignore_index=True)
    mi.to_csv(OUT / "spatial_moran_dates.csv", index=False)
    res = []
    for c in mi.cls.unique():
        py, ev = [], []
        for y in cal.YEARS:
            g = mi[(mi.cls == c) & (mi.year == y)].sort_values("date").reset_index(drop=True)
            py.append(g.I.to_numpy())
            ev.append(int(g.index[g.k == 0][0]))
        r = dateri.test(py, ev, alternative="greater")
        plac = np.concatenate([np.delete(a, e) for a, e in zip(py, ev)])
        res.append(dict(cls=c, I_event=float(np.mean([a[e] for a, e in zip(py, ev)])),
                        I_placebo=float(plac.mean()), share_placebo_pos=float((plac > 0).mean()),
                        diff=float(r["est"][0]), p=float(r["p"][0]),
                        n_pos=int((r["by_year"].ravel() > 0).sum()),
                        by_year=json.dumps(np.round(r["by_year"].ravel(), 4).tolist()),
                        cells=int(mi[(mi.cls == c) & (mi.k == 0)].n.mean())))  # fmt: skip
    res = pd.DataFrame(res)
    res.to_csv(OUT / "spatial_moran.csv", index=False)
    # LISA on the five-year mean standardized event anomaly (cells seen in >= 3 years)
    E = pd.concat(evA, axis=1)
    e = E[E.notna().sum(axis=1) >= 3].mean(axis=1)
    L = lisa(e)
    cls_all = pd.cut(cd[cd.date.isin(cal.pool(2024))].groupby("GEOHASH").v9.mean(), pooled.BINS,
                     right=False, labels=pooled.LABELS).astype(str)  # fmt: skip
    L["cls"] = L.GEOHASH.map(cls_all)
    L.to_csv(OUT / "spatial_lisa.csv", index=False)
    _, W = geo.queen_weights(e.index)
    summ = dict(cells=len(L), moran_mean_event=geo.morans_i(e.to_numpy(), W),
                LL=int(((L.quad == "LL") & (L.p < 0.05)).sum()),
                HH=int(((L.quad == "HH") & (L.p < 0.05)).sum()),
                LL_by_cls=L[(L.quad == "LL") & (L.p < 0.05)].cls.value_counts().to_dict(),
                cls_counts=L.cls.value_counts().to_dict())  # fmt: skip
    json.dump(summ, open(OUT / "spatial_lisa_summary.json", "w"), indent=1)
    lisa_map(L, FIG / "lisa_map")
    return res, summ


# ------------------------------------------------------------------ B. pandemic
VARIANTS = {
    "baseline": lambda y, d: True,
    "2020 before 20 Nov": lambda y, d: y != 2020 or d < CLOSURE,
    "without 2020": lambda y, d: y != 2020,
    "without 2020 and 2021": lambda y, d: y not in (2020, 2021),
}


def part_b(cd):
    have = set(cd.date.unique())
    rows = []
    for name, keep in VARIANTS.items():
        S = []
        for y in cal.YEARS:
            dates = [d for d in cal.pool(y) if d in have and keep(y, d)]
            if len(dates) > 2:
                S.append(pooled.date_stats(cd, y, dates))
        S = pd.concat(S, ignore_index=True)
        for c in ("all", "<30", "50-70"):
            rows.append(dict(design="main", variant=name, **est.row(name, S, c)))
    # regression (precision weighting): subset the stored date-level statistics
    R = pd.read_csv(OUT / "tails_date_stats_precision.csv", parse_dates=["date"]).assign(n=0)
    for con in ("main", "far"):
        Rc = R[R.contrast == con]
        for name, keep in VARIANTS.items():
            sub = Rc[[keep(y, d) for y, d in zip(Rc.year, Rc.date)]]
            for c in ("all", "<30", "50-70"):
                rows.append(dict(design=f"regression_{con}", variant=name, **est.row(name, sub, c)))
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "pandemic_checks.csv", index=False)
    # how different were 2020 mornings after the closures? (city-wide, cells observed)
    t = cd[(cd.date.dt.year == 2020) & cd.date.isin(cal.pool(2020))]
    desc = t.groupby("date").agg(vehicles9=("n9", "median"), speed9=("v9", "median"),
                                 speed8=("v8", "median"), cells=("GEOHASH", "size")).reset_index()  # fmt: skip
    desc["after_closure"] = desc.date >= CLOSURE
    desc.to_csv(OUT / "pandemic_2020_mornings.csv", index=False)
    return out, desc


def main():
    cd = panel.load_cellday()
    res, summ = part_a(cd)
    print(res.to_string())
    print(summ)
    out, desc = part_b(cd)
    show = out[["design", "variant", "cls", "minutes", "p", "n_neg", "n_years", "dates"]]
    print(show.to_string())
    print(desc.to_string())


if __name__ == "__main__":
    main()
