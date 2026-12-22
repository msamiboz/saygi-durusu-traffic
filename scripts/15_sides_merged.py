"""European and Asian sides with the merged reference: 09:00 against the mean of 06, 07, 08,
10, 11 and 12, precision-weighted regression residuals. Reports the effect on each side and
the Asia minus Europe difference by speed class. Writes data/derived/sides_merged.csv."""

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
    side = geo.cells().drop_duplicates("GEOHASH").set_index("GEOHASH").side
    have = set(cd.date.unique())
    parts = {"Europe": [], "Asia": [], "asia_minus_europe": []}
    for y in cal.YEARS:
        L = regress.long_panel(cd, y)
        dates = [d for d in cal.pool(y) if d in have]
        cls = pd.cut(
            pooled.baseline_speed(cd, dates), pooled.BINS, right=False, labels=pooled.LABELS
        ).astype(str)
        Lp, _ = regress.residualize(L, wx)
        prec = regress.cell_precision(Lp, y)
        for s in ("Europe", "Asia"):
            Ls = Lp[Lp.GEOHASH.map(side) == s]
            R = regress.date_hour_means_prec(Ls, prec, cls)
            parts[s].append(regress.date_stats(R, y, "all6"))
        z = side.reindex(L.GEOHASH.unique()).dropna().eq("Asia").astype(float)
        parts["asia_minus_europe"].append(regress.slope_stats_weighted(Lp, z, cls, prec, y, "all6"))
        print(y, "done", flush=True)
    rows = []
    for name, p in parts.items():
        S = pd.concat(p, ignore_index=True)
        for c in pooled.CLASSES:
            less = reg07.test(S, c)
            greater = reg07.test(S, c, "greater")
            two = min(1.0, 2 * min(less["p"], greater["p"]))
            rows.append(dict(group=name, **less, p_two_sided=two))
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "sides_merged.csv", index=False)
    cols = ["group", "cls", "est", "minutes", "p", "p_two_sided", "n_neg", "by_year"]
    print(out[cols].round(4).to_string())


if __name__ == "__main__":
    main()
