"""Run the league comparison for every Tigers hitter and rank the biggest gaps.

Usage:  python lineup.py tigers_first_half.csv tigers_second_half.csv
Keep it with mcgonigle_zone_chart.py, league_baseline.py and the league_2026 folder.
"""
import io
import os
import sys

import matplotlib.pyplot as plt
import pandas as pd

import league_baseline as lb
from mcgonigle_zone_chart import load, summarize

MIN_HITTER = 500  # pitches seen from one side of the plate to be included
MIN_BOX = 40      # pitches in a box before it can be ranked


def read_team(paths):
    frames = []
    for path in paths:
        frame = pd.read_csv(path)
        if len(frame) >= 25000:
            print(f"WARNING: {path} may be cut off. Download a shorter date range.")
        frames.append(frame)
    return pd.concat(frames, ignore_index=True).drop_duplicates(
        ["game_pk", "at_bat_number", "pitch_number"])


def get_names(team):
    per_batter = team.groupby("batter")["player_name"]
    if per_batter.nunique().max() == 1:
        return per_batter.first().to_dict()
    from pybaseball import playerid_reverse_lookup
    found = playerid_reverse_lookup(team["batter"].unique().tolist(), key_type="mlbam")
    return {r.key_mlbam: f"{r.name_last.title()}, {r.name_first.title()}"
            for r in found.itertuples()}


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    team = read_team(sys.argv[1:])
    names = get_names(team)
    path = "league_2026/all.csv"
    if not os.path.exists(path):
        path = lb.download()
    os.makedirs("lineup", exist_ok=True)

    rows = []
    for (batter, stand), pitches in team.groupby(["batter", "stand"]):
        if len(pitches) < MIN_HITTER:
            continue
        name = names.get(batter, str(batter))
        hitter = load(io.StringIO(pitches.to_csv(index=False)))
        league = lb.load_league(path, stand, batter)
        for r in range(5):
            for c in range(5):
                h = summarize(hitter[(hitter["row"] == r) & (hitter["col"] == c)])
                lg = summarize(league[(league["row"] == r) & (league["col"] == c)])
                n = h[2][1]
                if n < MIN_BOX:
                    continue
                diff = h[2][0] - lg[2][0]
                inside = c == (3 if stand == "L" else 1)
                outside = c == (1 if stand == "L" else 3)
                side = ("inner third" if inside else "outer third" if outside
                        else "middle" if c == 2
                        else "off plate inside" if (c == 4) == (stand == "L")
                        else "off plate outside")
                height = ["below zone", "low", "middle height", "high", "above zone"][r]
                rows.append({"hitter": name, "bats": stand,
                             "location": f"{height}, {side}", "pitches": n,
                             "rv_diff_per_100": round(diff, 1),
                             "runs_vs_league": round(diff * n / 100, 1),
                             "whiff_diff": round((h[0][0] - lg[0][0]) * 100, 1),
                             "weak_diff": round((h[1][0] - lg[1][0]) * 100, 1),
                             "balls_in_play": h[1][1]})
        lb.NAME = f"{name} (bats {stand})"
        lb.diff_chart(hitter, league)
        plt.close("all")
        safe = "".join(ch for ch in name if ch.isalnum())
        os.replace("mcgonigle_vs_league.png", f"lineup/{safe}_{stand}.png")
        print("Done:", lb.NAME)

    if not rows:
        sys.exit("No hitter had enough pitches.")
    # Most negative first: the most runs a pitcher gained there compared with usual.
    table = pd.DataFrame(rows).sort_values("runs_vs_league")
    table.to_csv("lineup/all_boxes.csv", index=False)
    top = table[table["runs_vs_league"] < 0].groupby(["hitter", "bats"]).head(3)
    top = top.sort_values(["hitter", "bats", "runs_vs_league"])
    top.to_csv("lineup/top_gaps.csv", index=False)
    print(top.to_string(index=False))
