# Where did Tigers hitters get beat in 2026?

Detroit hitters compared with league hitters batting from the same side, location by location.

**Main finding:** against pitches in the middle band of the zone, Zach McKinstry did worse than other left-handed batters and made more weak contact, in both halves of the season.

## Files
- `mcgonigle_zone_chart.py`: strike zone charts for one hitter
- `league_baseline.py`: compares a hitter with the league at the same locations
- `lineup.py`: ranks the biggest gaps across Tigers hitters
- `halves.py`: checks whether patterns appear in both halves of the season
- `mckinstry_dive.py`: McKinstry's middle band by pitch group and count
- `.csv` and `.png` files: summary results and charts

## Data
2026 regular-season Statcast data from Baseball Savant. Raw data files are not included.
To rerun the scripts, export the Tigers data from Statcast Search; usage is described at the top of each script.
Install: `pip install pybaseball pandas numpy matplotlib`
