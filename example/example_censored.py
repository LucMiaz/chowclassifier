#!/usr/bin/env python3
"""
example_censored.py
===================
Bayesian classification of censored series: PFOS in surface water, with
values below the detection limit (non-detects).

The data (data/pfos_censored.csv) are an anonymised extract of the PFASGIS
database: 1,827 PFOS measurements (ng/L) at 53 sites ("S01" ...), with

  series                    site (anonymised)
  region                    country, as a number
  water_body, open_water    river / lake (inland), estuary / coastal sea (open)
  distance_to_coast_km      great-circle distance to the coast
  river_distance_to_sea_km  distance to the sea along the river (rivers only)
  depth_m                   sampling depth, when reported
  date, compound, value, unit
  below_detection_limit     "yes" for a non-detect
  detection_limit           method detection limit (MDL) of the measurement

For a non-detect, ``value`` holds the detection limit: BayesChow reads a
censored row's value as the limit below which the true value lies (Tobit
likelihood), instead of dropping it or replacing it by half the limit.

Usage
-----
  pip install "chowclassifier[bayes]"
  cd example && python example_censored.py [--by water_body|open_water|region|series]

By default each water body is one series (4 series: all its sites
together); ``--by open_water`` gives 2 (inland, open water), ``--by region``
one per region, and ``--by series`` the 53 sites (slow: about half an hour).

Outputs
-------
  fig/pfos_censored_results.csv   class, probabilities and slopes per series
  fig/pfos_<series>.png           data, fit and 95 % band of each series
"""
from __future__ import annotations

import argparse
import sys

import pandas as pd

from chowclassifier import ChewData


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Bayesian classification of censored PFOS series.")
    parser.add_argument("--by", default="water_body",
                        choices=["water_body", "open_water", "region", "series"],
                        help="Column whose values define the series (default water_body: 4).")
    args = parser.parse_args(argv)

    df = pd.read_csv("data/pfos_censored.csv")
    df["below_detection_limit"] = df["below_detection_limit"].eq("yes")
    # The other site column is the sub-group, shown in the plots.
    groupcol = "water_body" if args.by == "series" else "series"

    chew = ChewData(df=df, namecol=args.by, timecol="date", ycol="value",
                    groupcol=groupcol, method="bayes", censcol="below_detection_limit",
                    # Concentrations span decades: slopes on the log scale (relative change
                    # per day after the dates are converted), and changes under 0.02 % per
                    # day (about 7 % per year) count as no trend.
                    bayes_kwargs=dict(log_y=True, rope=0.0002))
    chew.run()
    chew.results_df().to_csv("fig/pfos_censored_results.csv")
    for bc in chew.chows:
        bc.plot(filename=f"fig/pfos_{str(bc.name).replace(' ', '_')}.png")
    print(chew.results_df()[["name", "treeclass", "p_class", "p_break"]].to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
