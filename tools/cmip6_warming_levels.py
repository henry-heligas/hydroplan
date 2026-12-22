"""Convert CMIP6 warming-level crossing years into hydroplan's per-model pathway CSV.

Input: ``cmip6_warming_levels_one_ens_1850_1900.csv`` from Hauser et al.,
cmip_warming_levels (doi:10.5281/zenodo.3591806, CC BY-SA 4.0; fetched by
``tools/fetch_reference_data.py``). Each row gives the 20-year window in which a
model's 20-year mean warming first exceeds a level (0.61, 1.0, 1.2, 1.5, 2, 3,
4 degC vs 1850-1900). The window's central year (start + 10) becomes one
pathway point, so each model/scenario gets points (year, GWL) that
hydroplan interpolates between.

    uv run python tools/cmip6_warming_levels.py data/reference/<site>/cmip6_warming_levels_one_ens_1850_1900.csv \\
        -o data/reference/cmip6_pathways.csv

Then: ``hydroplan region run ... --ensemble data/reference/cmip6_pathways.csv``.
"""

from __future__ import annotations

import argparse
import csv


def convert(src: str, dst: str) -> int:
    with open(src, encoding="utf-8") as fh:
        lines = [ln for ln in fh if not ln.startswith("#") and ln.strip()]
    rows = list(csv.reader(lines, skipinitialspace=True))
    head, body = [h.strip() for h in rows[0]], rows[1:]
    idx = {h: i for i, h in enumerate(head)}
    out = sorted({(r[idx["model"]], r[idx["exp"]], int(r[idx["start_year"]]) + 10, float(r[idx["warming_level"]]))
                  for r in body if r[idx["exp"]].startswith("ssp")})
    with open(dst, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["model", "scenario", "year", "gwl_c"])
        w.writerows(out)
    return len(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("src")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()
    print(f"{convert(a.src, a.out)} pathway points written to {a.out}")
