"""McKinstry's middle band by pitch group and count, compared with the league.

Usage:  python mckinstry_dive.py tigers_first_half.csv tigers_second_half.csv
Keep it with the other scripts. It downloads the league again, with counts.
"""
import os
import sys

import numpy as np
import pandas as pd

import league_baseline as lb
from lineup import read_team, get_names
from mcgonigle_zone_chart import GROUPS, load

BOXES = [(2, 2), (1, 2), (2, 1)]  # middle-middle, low-middle, outer-middle (bats L)


def prepare(path):
    df = load(path)
    df = df[df.set_index(["row", "col"]).index.isin(BOXES)].copy()
    df["group"] = df["pitch_type"].map(GROUPS).fillna("Other")
    df["count"] = np.select([df["strikes"] > df["balls"], df["balls"] > df["strikes"]],
                            ["pitcher ahead", "hitter ahead"], "even")
    return df


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    team = read_team(sys.argv[1:])
    ids = [i for i, n in get_names(team).items() if "McKinstry" in n]
    if len(ids) != 1:
        sys.exit("Could not find McKinstry in the team files.")

    # The first league download did not keep balls and strikes.
    lb.COLS = lb.COLS + ["balls", "strikes"]
    here = os.getcwd()
    os.makedirs("counts", exist_ok=True)
    os.chdir("counts")
    league_path = os.path.abspath(lb.download())
    os.chdir(here)

    league = pd.read_csv(league_path)
    league = league[(league["stand"] == "L") & (league["batter"] != ids[0])].assign(batter=0)
    league.to_csv("counts/lefties.csv", index=False)
    league = prepare("counts/lefties.csv")
    team[(team["batter"] == ids[0]) & (team["stand"] == "L")].to_csv("counts/hitter.csv", index=False)
    hitter = prepare("counts/hitter.csv")

    # What the league did on the same pitch group, in the same box and count.
    keys = ["row", "col", "group", "count"]
    expected = league.groupby(keys)["delta_run_exp"].mean().rename("expected").reset_index()
    hitter = hitter.merge(expected, on=keys, how="left").dropna(subset=["expected", "delta_run_exp"])
    hitter["diff"] = hitter["delta_run_exp"] - hitter["expected"]

    rows = []
    for split in [None, "group", "count"]:
        groups = [("all", hitter)] if split is None else hitter.groupby(split)
        for name, part in groups:
            rows.append({"split": split or "total", "value": name, "pitches": len(part),
                         "rv_diff_per_100": round(part["diff"].mean() * 100, 1),
                         "runs_vs_league": round(part["diff"].sum(), 1)})
    table = pd.DataFrame(rows)
    table.to_csv("mckinstry_dive.csv", index=False)
    print(table.to_string(index=False))
