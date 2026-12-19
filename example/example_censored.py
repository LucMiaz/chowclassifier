#!/usr/bin/env python3
"""
example_censored.py
===================
Bayesian classification of censored series: four PFAS in surface water, with
values below the detection limit (non-detects).

The data (data/pfas_censored.csv) are a cleaned, anonymised extract of the
PFASGIS database: 440 measurements (ng/L) in 11 series, each one compound
(PFOS, PFOA, PFHxS or PFHxA) at one site ("S01" ...), with

  series                    site and compound, e.g. "S01 PFOS"
  site                      site (anonymised)
  region                    country, as a number
  water_body, open_water    river / lake (inland), estuary / coastal sea (open)
  distance_km               distance to the sea: along the river for rivers,
                            great-circle to the coast otherwise
  distance                  close / mid-distance / far; the limits differ
                            between inland and open water (open_water)
  depth_m                   sampling depth, when reported
  date, compound, value, unit
  below_detection_limit     "yes" for a non-detect
  detection_limit           method detection limit (MDL) of the measurement

Being example data, the series were cleaned: non-detects with a limit above
10 ng/L (or twice the series' 90th percentile) and measured values more than
3 robust SD from the running median were dropped, and the sites of each
compound were trimmed to the dates they all cover.

For a non-detect, ``value`` holds the detection limit: BayesChow reads a
censored row's value as the limit below which the true value lies (Tobit
likelihood), instead of dropping it or replacing it by half the limit.

Usage
-----
  pip install "chowclassifier[bayes]"
  cd example && python example_censored.py [--per-site]

By default the sites of each compound form one series (4 series, about 2
minutes), coloured by open or inland water in the plots. The sites of a
compound share one time window, so the mix of sites, whose levels differ by
orders of magnitude, is the same throughout. ``--per-site`` classifies each
site and compound on its own (11 series, about 3 minutes), with the water
body and distance class next to each class.

Outputs
-------
  fig/pfas_censored_results.csv   class, probabilities and slopes per series
  fig/pfas_<series>.png           data, fit and 95 % band of each series
"""
from __future__ import annotations

import argparse
import sys

import pandas as pd

from chowclassifier import ChewData


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Bayesian classification of censored PFAS series.")
    parser.add_argument("--per-site", action="store_true",
                        help="One series per site and compound (11) instead of per compound (4).")
    args = parser.parse_args(argv)

    df = pd.read_csv("data/pfas_censored.csv")
    df["below_detection_limit"] = df["below_detection_limit"].eq("yes")

    namecol, groupcol = ("series", None) if args.per_site else ("compound", "open_water")
    chew = ChewData(df=df, namecol=namecol, timecol="date", ycol="value",
                    groupcol=groupcol, method="bayes", censcol="below_detection_limit",
                    # Concentrations span decades: slopes on the log scale (relative change
                    # per day after the dates are converted), and changes under 0.02 % per
                    # day (about 7 % per year) count as no trend.
                    bayes_kwargs=dict(log_y=True, rope=0.0002))
    chew.run()
    chew.results_df().to_csv("fig/pfas_censored_results.csv")
    for bc in chew.chows:
        bc.plot(filename=f"fig/pfas_{str(bc.name).replace(' ', '_')}.png")
    res = chew.results_df().set_index("name")[["treeclass", "p_class", "p_break"]]
    if args.per_site:
        # The site attributes next to each series' class, to compare classes.
        sites = df.drop_duplicates("series").set_index("series")[["water_body", "distance"]]
        res = res.join(sites)
    print(res.to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
