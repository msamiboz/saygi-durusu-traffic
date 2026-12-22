"""Political gradient with one merged reference: 09:00 against the mean of 06, 07, 08, 10, 11
and 12 (the main and non-adjacent references combined). Precision-weighted regression
residuals, as in 10_tails.py. Writes data/derived/politics_merged.csv."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd

from saygi import calendar as cal
from saygi import geo, panel, pooled, regress

OUT = Path("data/derived")
spec = importlib.util.spec_from_file_location("reg07", Path(__file__).parent / "07_regression.py")
reg07 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reg07)


def main() -> None:
    cd = panel.load_cellday()
    wx = regress.weather_hourly()
    C = geo.cells().drop_duplicates("GEOHASH").set_index("GEOHASH")
    sources = reg07.vote_sources(C)
    have = set(cd.date.unique())
    slopes = {s: [] for s in sources}
    stats = []
    for y in cal.YEARS:
        L = regress.long_panel(cd, y)
        dates = [d for d in cal.pool(y) if d in have]
        cls = pd.cut(
            pooled.baseline_speed(cd, dates), pooled.BINS, right=False, labels=pooled.LABELS
        ).astype(str)
        Lp, _ = regress.residualize(L, wx)
        prec = regress.cell_precision(Lp, y)
        R = regress.date_hour_means_prec(Lp, prec, cls)
        stats.append(regress.date_stats(R, y, "all6"))
        for src, chp in sources.items():
            z = chp.reindex(L.GEOHASH.unique()).dropna()
            z = (z - z.mean()) / z.std()
            slopes[src].append(regress.slope_stats_weighted(Lp, z, cls, prec, y, "all6"))
        print(y, "done", flush=True)
    S = pd.concat(stats, ignore_index=True)
    rows = [dict(source="event", alt="less", **reg07.test(S, c)) for c in pooled.CLASSES]
    for src, parts in slopes.items():
        P = pd.concat(parts, ignore_index=True)
        for c in pooled.CLASSES:
            for alt in ("less", "greater"):
                rows.append(dict(source=src, alt=alt, **reg07.test(P, c, alt)))
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "politics_merged.csv", index=False)
    print(out[["source", "alt", "cls", "est", "p", "n_neg"]].round(4).to_string())


if __name__ == "__main__":
    main()
