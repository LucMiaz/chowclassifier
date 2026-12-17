#!/usr/bin/env python3
"""
example_censored.py
===================
Bayesian classification of censored series: four PFAS in surface water, with
values below the detection limit (non-detects).

The data (data/pfas_censored.csv) are an anonymised extract of the PFASGIS
database: 1,885 measurements (ng/L) of PFOS, PFOA, PFHxS and PFHxA at 26 sites
("S01" ...), with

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

Estuaries and coastal sites qualify with PFOS only (their other series are
too short or almost all non-detects), so open water has one compound and
inland water four.

For a non-detect, ``value`` holds the detection limit: BayesChow reads a
censored row's value as the limit below which the true value lies (Tobit
likelihood), instead of dropping it or replacing it by half the limit.

Usage
-----
  pip install "chowclassifier[bayes]"
  cd example && python example_censored.py [--by compound|water_body|open_water|distance|region|site]

By default each compound is one series (4 series: all its sites together,
coloured by water body). With another ``--by`` each compound is split by that
column: ``--by open_water`` gives 5 series (PFOS inland, PFOS open water, ...),
``--by water_body`` 10, ``--by distance`` 12 and ``--by site`` 59 (slow: about half an hour).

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
    parser.add_argument("--by", default="compound",
                        choices=["compound", "water_body", "open_water", "distance", "region",
                                 "site"],
                        help="Column that splits each compound into series (default compound: "
                             "one series per compound, 4).")
    args = parser.parse_args(argv)

    df = pd.read_csv("data/pfas_censored.csv")
    df["below_detection_limit"] = df["below_detection_limit"].eq("yes")
    # Compounds differ by orders of magnitude in level and detection limit, so
    # a series never mixes two of them.
    if args.by == "compound":
        df["series"], groupcol = df["compound"], "water_body"
    else:
        df["series"] = df["compound"] + " " + df[args.by].astype(str)
        groupcol = "site" if args.by != "site" else "water_body"
    if args.by == "open_water":
        df["series"] = df["compound"] + df["open_water"].map({"yes": " open water", "no": " inland"})

    chew = ChewData(df=df, namecol="series", timecol="date", ycol="value",
                    groupcol=groupcol, method="bayes", censcol="below_detection_limit",
                    # Concentrations span decades: slopes on the log scale (relative change
                    # per day after the dates are converted), and changes under 0.02 % per
                    # day (about 7 % per year) count as no trend.
                    bayes_kwargs=dict(log_y=True, rope=0.0002))
    chew.run()
    chew.results_df().to_csv("fig/pfas_censored_results.csv")
    for bc in chew.chows:
        bc.plot(filename=f"fig/pfas_{str(bc.name).replace(' ', '_')}.png")
    print(chew.results_df()[["name", "treeclass", "p_class", "p_break"]].to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
