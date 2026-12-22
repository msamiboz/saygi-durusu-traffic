"""Regression estimates with the merged reference (09:00 against 06, 07, 08, 10, 11, 12) for
every estimator in the regression table. Writes data/derived/regression_merged.csv."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd

from saygi import calendar as cal
from saygi import panel, pooled, regress

OUT = Path("data/derived")
spec = importlib.util.spec_from_file_location("reg07", Path(__file__).parent / "07_regression.py")
reg07 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reg07)


def main() -> None:
    cd = panel.load_cellday()
    wx = regress.weather_hourly()
    have = set(cd.date.unique())
    parts = {k: [] for k in ("precision", "controls", "nocontrols", "robust_background", "huber")}
    for y in cal.YEARS:
        L = regress.long_panel(cd, y)
        dates = [d for d in cal.pool(y) if d in have]
        cls = pd.cut(
            pooled.baseline_speed(cd, dates), pooled.BINS, right=False, labels=pooled.LABELS
        ).astype(str)
        Lp, _ = regress.residualize(L, wx)
        prec = regress.cell_precision(Lp, y)
        parts["precision"].append(
            regress.date_stats(regress.date_hour_means_prec(Lp, prec, cls), y, "all6")
        )
        parts["controls"].append(regress.date_stats(regress.date_hour_means(Lp, cls), y, "all6"))
        Ln, _ = regress.residualize(L, wx, controls=False)
        parts["nocontrols"].append(regress.date_stats(regress.date_hour_means(Ln, cls), y, "all6"))
        Lh, _, _ = regress.residualize_huber(L, wx)
        parts["robust_background"].append(
            regress.date_stats(regress.date_hour_means(Lh, cls), y, "all6")
        )
        parts["huber"].append(regress.date_stats(regress.date_hour_means_w(Lh, cls), y, "all6"))
        print(y, "done", flush=True)
    rows = []
    for m, p in parts.items():
        S = pd.concat(p, ignore_index=True)
        for c in pooled.CLASSES:
            rows.append(dict(method=m, contrast="all6", **reg07.test(S, c)))
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "regression_merged.csv", index=False)
    print(out[["method", "cls", "minutes", "p", "n_neg"]].round(4).to_string())


if __name__ == "__main__":
    main()
