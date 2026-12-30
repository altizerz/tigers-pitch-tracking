"""Strike zone charts for one hitter from a Baseball Savant Statcast Search CSV.

Usage:  python mcgonigle_zone_chart.py savant_data.csv
Needs:  pip install pandas matplotlib
"""
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Rectangle

NAME = "Kevin McGonigle"
MIN_SAMPLE = 10  # boxes with fewer chances than this are flagged with *

SWINGS = {"swinging_strike", "swinging_strike_blocked", "foul", "foul_tip",
          "hit_into_play"}
WHIFFS = {"swinging_strike", "swinging_strike_blocked", "foul_tip"}
# foul_tip counts as a whiff, matching Savant. Bunts are left out.

# 5x5 grid: the middle 3x3 is the strike zone, the outer ring is off the plate.
X_EDGES = np.linspace(-0.83 * 5 / 3, 0.83 * 5 / 3, 6)   # feet
Z_EDGES = np.linspace(-1 / 3, 4 / 3, 6)                  # 0 = zone bottom, 1 = top


def load(path):
    df = pd.read_csv(path)
    if "game_type" in df:
        df = df[df["game_type"] == "R"]  # regular season only
    if df["batter"].nunique() != 1:
        sys.exit("The CSV should contain exactly one batter.")
    df = df.dropna(subset=["plate_x", "plate_z", "sz_top", "sz_bot"]).copy()
    df["height"] = (df["plate_z"] - df["sz_bot"]) / (df["sz_top"] - df["sz_bot"])
    df["col"] = pd.cut(df["plate_x"], X_EDGES, labels=False)
    df["row"] = pd.cut(df["height"], Z_EDGES, labels=False)
    df["swing"] = df["description"].isin(SWINGS)
    df["whiff"] = df["description"].isin(WHIFFS)
    in_play = df["description"].eq("hit_into_play")
    df["tracked"] = in_play & df["launch_speed_angle"].notna()
    df["weak"] = in_play & df["launch_speed_angle"].isin([1, 2, 3])
    return df


def summarize(cell):
    """Return (value, sample size) for each of the three measures."""
    swings, tracked, n = cell["swing"].sum(), cell["tracked"].sum(), len(cell)
    return [
        (cell["whiff"].sum() / swings if swings else np.nan, swings),
        (cell["weak"].sum() / tracked if tracked else np.nan, tracked),
        (cell["delta_run_exp"].mean() * 100 if n else np.nan, n),
    ]


def draw(df, title, outfile):
    grids = np.full((3, 5, 5), np.nan)
    counts = np.zeros((3, 5, 5), dtype=int)
    for r in range(5):
        for c in range(5):
            cell = df[(df["row"] == r) & (df["col"] == c)]
            for m, (value, n) in enumerate(summarize(cell)):
                grids[m, r, c], counts[m, r, c] = value, n

    panels = [("Whiffs per swing", "Reds", "{:.0%}"),
              ("Weak contact per ball in play", "Reds", "{:.0%}"),
              ("Run value per 100 pitches\n(negative favors pitcher)", "RdBu_r", "{:+.1f}")]
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.8))
    for m, (ax, (label, cmap, fmt)) in enumerate(zip(axes, panels)):
        limits = {"vmin": -10, "vmax": 10} if m == 2 else {"vmin": 0, "vmax": 0.8}
        ax.imshow(grids[m], origin="lower", cmap=cmap, alpha=0.75, **limits)
        for r in range(5):
            for c in range(5):
                n, v = counts[m, r, c], grids[m, r, c]
                if n:
                    flag = "*" if n < MIN_SAMPLE else ""
                    ax.text(c, r, f"{fmt.format(v)}{flag}\nn={n}",
                            ha="center", va="center", fontsize=9)
        ax.add_patch(Rectangle((0.5, 0.5), 3, 3, fill=False, lw=2.5))
        ax.set_title(label)
        ax.set_xticks([])
        ax.set_yticks([])
    fig.suptitle(f"{title} (catcher's view)   * = under {MIN_SAMPLE} chances")
    fig.tight_layout()
    fig.savefig(outfile, dpi=150)
    plt.close(fig)
    print("Saved", outfile)


GROUPS = {"FF": "Fastball", "SI": "Fastball", "FC": "Fastball",
          "SL": "Breaking", "ST": "Breaking", "SV": "Breaking", "CU": "Breaking",
          "KC": "Breaking", "CS": "Breaking",
          "CH": "Offspeed", "FS": "Offspeed", "FO": "Offspeed", "SC": "Offspeed"}


def outer_third(df):
    """Break down in-zone pitches on the outer third by pitch type."""
    outer_col = np.where(df["stand"] == "L", 1, 3)  # catcher's view
    outer = df[(df["col"] == outer_col) & df["row"].isin([1, 2, 3])].copy()
    outer["group"] = outer["pitch_type"].map(GROUPS).fillna("Other")

    rows = []
    hands = [("All", outer)] + [(f"vs {h}HP", g) for h, g in outer.groupby("p_throws")]
    for hand, pitches in hands:
        for level, column in [("group", "group"), ("pitch", "pitch_type")]:
            for name, cell in pitches.groupby(column):
                (whiff, swings), (weak, bip), (rv, n) = summarize(cell)
                rows.append({"pitchers": hand, "level": level, "type": name,
                             "pitches": n, "rv_per_100": round(rv, 1),
                             "swings": swings, "whiff_pct": round(whiff * 100, 1),
                             "in_play": bip, "weak_pct": round(weak * 100, 1),
                             "small_sample": "*" if n < 30 else ""})
    table = pd.DataFrame(rows)
    table.to_csv("mcgonigle_outer_third.csv", index=False)
    print("\nOuter third (* = under 30 pitches)")
    print(table.to_string(index=False))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    data = load(sys.argv[1])
    print(f"{len(data)} pitches, {data['swing'].sum()} swings, "
          f"run value {data['delta_run_exp'].sum():+.1f}")
    draw(data, f"{NAME}: all pitches", "mcgonigle_all.png")
    for hand, group in data.groupby("p_throws"):
        draw(group, f"{NAME}: vs {hand}HP", f"mcgonigle_vs_{hand}HP.png")
    outer_third(data)
