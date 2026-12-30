"""Compare one hitter with the 2026 league at the same locations.

Usage:  python league_baseline.py savant_data.csv
Needs:  pip install pybaseball pandas matplotlib
Keep this file in the same folder as mcgonigle_zone_chart.py.
"""
import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Rectangle

from mcgonigle_zone_chart import GROUPS, NAME, load, summarize

MONTHS = [("2026-03-01", "2026-03-31"), ("2026-04-01", "2026-04-30"),
          ("2026-05-01", "2026-05-31"), ("2026-06-01", "2026-06-30"),
          ("2026-07-01", "2026-07-31"), ("2026-08-01", "2026-08-31"),
          ("2026-09-01", "2026-09-30"), ("2026-10-01", "2026-10-05")]
COLS = ["game_type", "batter", "stand", "p_throws", "pitch_type", "description",
        "launch_speed_angle", "delta_run_exp", "plate_x", "plate_z",
        "sz_top", "sz_bot"]


def download():
    """Pull one month at a time and keep each one, so a rerun picks up where it stopped."""
    os.makedirs("league_2026", exist_ok=True)
    paths = []
    for start, end in MONTHS:
        path = f"league_2026/{start[:7]}.csv.gz"
        if not os.path.exists(path):
            from pybaseball import statcast
            print("Downloading", start[:7])
            month = statcast(start_dt=start, end_dt=end)
            if month is None or month.empty:
                print("  no data returned")
                continue
            month[COLS].to_csv(path, index=False)
        paths.append(path)
    if not paths:
        sys.exit("Nothing was downloaded.")
    everything = pd.concat([pd.read_csv(p) for p in paths], ignore_index=True)
    everything.to_csv("league_2026/all.csv", index=False)
    return "league_2026/all.csv"


def load_league(path, stand, hitter_id):
    raw = pd.read_csv(path)
    raw = raw[(raw["stand"] == stand) & (raw["batter"] != hitter_id)].copy()
    raw["batter"] = 0  # load() expects a single batter; treat the league as one
    return load(raw.to_csv(path + ".tmp", index=False) or path + ".tmp")


def outer_table(hitter, league, outer_col):
    rows = []
    for hand in ["All", "L", "R"]:
        for group in ["All", "Fastball", "Breaking", "Offspeed"]:
            result = {"pitchers": hand, "type": group}
            for who, df in [("hitter", hitter), ("league", league)]:
                cell = df[(df["col"] == outer_col) & df["row"].isin([1, 2, 3])]
                if hand != "All":
                    cell = cell[cell["p_throws"] == hand]
                if group != "All":
                    cell = cell[cell["pitch_type"].map(GROUPS) == group]
                (whiff, _), (weak, _), (rv, n) = summarize(cell)
                result.update({f"{who}_pitches": n, f"{who}_rv": round(rv, 1),
                               f"{who}_whiff": round(whiff * 100, 1),
                               f"{who}_weak": round(weak * 100, 1)})
            result["rv_diff"] = round(result["hitter_rv"] - result["league_rv"], 1)
            rows.append(result)
    return pd.DataFrame(rows)


def diff_chart(hitter, league):
    diff = np.full((3, 5, 5), np.nan)
    counts = np.zeros((3, 5, 5), dtype=int)
    for r in range(5):
        for c in range(5):
            h = summarize(hitter[(hitter["row"] == r) & (hitter["col"] == c)])
            lg = summarize(league[(league["row"] == r) & (league["col"] == c)])
            for m in range(3):
                diff[m, r, c], counts[m, r, c] = h[m][0] - lg[m][0], h[m][1]

    # Red always means better for the pitcher than usual.
    panels = [("Whiffs per swing", "RdBu_r", 0.2, "{:+.0%}"),
              ("Weak contact per ball in play", "RdBu_r", 0.2, "{:+.0%}"),
              ("Run value per 100 pitches", "RdBu", 6, "{:+.1f}")]
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.8))
    for m, (ax, (label, cmap, limit, fmt)) in enumerate(zip(axes, panels)):
        ax.imshow(diff[m], origin="lower", cmap=cmap, vmin=-limit, vmax=limit, alpha=0.75)
        for r in range(5):
            for c in range(5):
                n = counts[m, r, c]
                if n and not np.isnan(diff[m, r, c]):
                    flag = "*" if n < 10 else ""
                    ax.text(c, r, f"{fmt.format(diff[m, r, c])}{flag}\nn={n}",
                            ha="center", va="center", fontsize=9)
        ax.add_patch(Rectangle((0.5, 0.5), 3, 3, fill=False, lw=2.5))
        ax.set_title(label)
        ax.set_xticks([])
        ax.set_yticks([])
    fig.suptitle(f"{NAME} minus league (catcher's view)   red = better for pitcher")
    fig.tight_layout()
    fig.savefig("mcgonigle_vs_league.png", dpi=150)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    hitter = load(sys.argv[1])
    stand = hitter["stand"].mode()[0]
    league = load_league(download(), stand, hitter["batter"].iloc[0])
    table = outer_table(hitter, league, 1 if stand == "L" else 3)
    table.to_csv("mcgonigle_vs_league.csv", index=False)
    print(table.to_string(index=False))
    diff_chart(hitter, league)
    print("Saved mcgonigle_vs_league.csv and mcgonigle_vs_league.png")
