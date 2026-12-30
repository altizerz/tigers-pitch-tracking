"""Check whether each pattern shows up in both halves of the season.

Usage:  python halves.py tigers_first_half.csv tigers_second_half.csv
Keep it with the other scripts and the league_2026 folder.
"""
import io
import sys

import numpy as np
import pandas as pd

import league_baseline as lb
from lineup import read_team, get_names
from mcgonigle_zone_chart import load, summarize

SPLIT = "2026-07-01"
MIN_PITCHES = 30  # per half, across a pattern's boxes

# (row, col): rows 0 below, 1 low, 2 middle, 3 high. Columns are catcher's view.
PATTERNS = [
    ("McKinstry", "L", "middle band", [(2, 2), (1, 2), (2, 1)], "rv"),
    ("Keith", "L", "down and in", [(2, 3), (1, 2), (1, 3)], "rv"),
    ("Dingler", "R", "high middle", [(3, 2)], "rv"),
    ("Torkelson", "R", "chase below, middle", [(0, 2)], "whiff"),
    ("Greene", "L", "chase below, outer", [(0, 1)], "whiff"),
    ("Báez", "R", "low middle", [(1, 2)], "rv"),
]


def compare(hitter, league, boxes):
    """Hitter minus league, box by box, weighted by the hitter's chances."""
    diffs, weights = [[], [], []], [[], [], []]
    for r, c in boxes:
        h = summarize(hitter[(hitter["row"] == r) & (hitter["col"] == c)])
        lg = summarize(league[(league["row"] == r) & (league["col"] == c)])
        for m in range(3):
            if h[m][1] and not np.isnan(lg[m][0]):
                diffs[m].append(h[m][0] - lg[m][0])
                weights[m].append(h[m][1])
    values = [np.average(d, weights=w) if w else np.nan
              for d, w in zip(diffs, weights)]
    return values, [sum(w) for w in weights]


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    team = read_team(sys.argv[1:])
    names = get_names(team)
    everything = pd.read_csv("league_2026/all.csv")
    # The league file has no dates, so rebuild each half from the monthly files.
    halves = {}
    for label, months in [("first", [3, 4, 5, 6]), ("second", [7, 8, 9, 10])]:
        frames = []
        for month in months:
            try:
                frames.append(pd.read_csv(f"league_2026/2026-{month:02d}.csv.gz"))
            except FileNotFoundError:
                pass
        path = f"league_2026/{label}.csv"
        pd.concat(frames, ignore_index=True).to_csv(path, index=False)
        halves[label] = path

    rows = []
    for last, stand, what, boxes, test in PATTERNS:
        ids = [i for i, n in names.items() if last in n]
        if len(ids) != 1:
            print(f"Skipped {last}: found {len(ids)} matching names")
            continue
        mine = team[(team["batter"] == ids[0]) & (team["stand"] == stand)]
        results = []
        for label in ["first", "second"]:
            dates = mine["game_date"].astype(str)
            part = mine[dates < SPLIT] if label == "first" else mine[dates >= SPLIT]
            if part.empty:
                values, counts = [np.nan] * 3, [0] * 3
            else:
                hitter = load(io.StringIO(part.to_csv(index=False)))
                league = lb.load_league(halves[label], stand, ids[0])
                values, counts = compare(hitter, league, boxes)
            results.append((values, counts))
            rows.append({"hitter": last, "pattern": what, "half": label,
                         "pitches": counts[2],
                         "rv_diff_per_100": round(values[2], 1),
                         "whiff_diff": round(values[0] * 100, 1), "swings": counts[0],
                         "weak_diff": round(values[1] * 100, 1),
                         "balls_in_play": counts[1]})
        if min(n[2] for _, n in results) < MIN_PITCHES:
            verdict = "too few pitches"
        elif test == "rv":
            verdict = "holds" if all(v[2] < 0 for v, _ in results) else "does not hold"
        else:
            verdict = "holds" if all(v[0] > 0 for v, _ in results) else "does not hold"
        rows[-1]["verdict"] = rows[-2]["verdict"] = verdict

    table = pd.DataFrame(rows)
    table.to_csv("halves_check.csv", index=False)
    print(table.to_string(index=False))
