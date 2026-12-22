# Cloudburst screening

How hydroplan screens for where a short, intense storm ponds, and what that showed in Chicago and Mumbai. Added in November 2026.

**Update (hydroplan 0.7, December 2026).** The figures below are from the 0.7 reruns. Hollows are now measured on a level fill, not on the fill used for flow routing, which rises slightly across long flats. That changed the bluespots very little: Chicago 7,831 → 7,833 and Mumbai 1,154 → 1,153, with storage less than 0.1% lower. With the new baseline warming of each rainfall record, the 2100 upper storm is 123 mm in Chicago (was 124 mm) and 390 mm in Mumbai (was 384 mm). Ponding and its checks against recorded flooding barely moved. The Chicago run with no drainage allowance was made before 0.7 and wasn't rerun.

**In short.**
- **What it does.** The river screening asks how high rivers rise in a 24-hour, 100-year storm. The cloudburst screening asks where water collects when an hour or two of extreme rain overwhelms the drains. It uses the "bluespot" (fill-and-spill) method behind Copenhagen's cloudburst plan and Denmark's national screening (Balstrøm and Crawford 2018, *Computers & Geosciences* 116:64–73). It's optional and kept apart from the river and sea flooding.
- **The first test was negative.** In Chicago and Mumbai, surface ponding on a 30 m terrain grid does **not** locate recorded flooding better than chance. Chicago's basement floods come from sewer surcharge, not hollows in the terrain. Mumbai's flooding-spot list is too imprecise to test anything. The results are reported here so that students can see why.

## How it works

1. **Bluespots.** Depression filling raises every hollow in the terrain to its spill point. Each connected hollow at least 0.1 m deep somewhere is a bluespot, and the difference between filled and true ground, times the cell area, is how much it holds.
2. **Runoff.** The cloudburst storm, for example the 100-year, 1-hour rainfall, becomes runoff cell by cell with the same curve numbers as the river screening. Built-up land is mostly impervious and sheds almost all of it. A **drainage allowance**, the rain the drains carry over the storm, is subtracted on built-up land only.
3. **Fill and spill.** Every cell drains along the flow paths to the first bluespot downstream. Bluespots are filled in order from upstream to downstream; each holds up to its capacity, and the rest spills to the next bluespot below its spill point, or off the area.
4. **Depth.** A part-filled bluespot rises to the level that holds its water; a full one to its spill level. Ponding is counted where it's more than 0.05 m deep.
5. **Climate cases.** The storm is uplifted at the 1-hour rate, which is steeper than the daily rate: 15% per °C in the central tier and up to 28% per °C in the upper tier (ARR 2024). A 1-hour storm therefore grows much faster than a 24-hour one.

Run it by adding `--cloudburst-mm`, `--cloudburst-hours` and `--drainage-mm` to `hydroplan region run`. The run writes `pluvial_depth_*` rasters, the `pluvial_*` fields in `cases.csv` and `summary["cloudburst"]`. `compare` and `compare-points` take `--component pluvial`, or `--component any` for ponding or river and sea flooding together.

**What it leaves out:**
- **Timing:** the storm falls at once.
- **Flow between hollows:** spilled water doesn't wet the land it crosses.
- **The pipes:** apart from the uniform allowance, the sewer network isn't represented.
- **Small hollows:** anything smaller than the 30 m grid is missed, such as underpasses, sunken courtyards and basement stairwells.

## Results

| | Chicago | Mumbai |
|---|---|---|
| 100-year, 1-hour storm | 80 mm (NOAA Atlas 14, Midway) | 208 mm, from the 600 mm daily value by IMD's one-third rule, P₁ = P₂₄ (1/24)^⅓. The peak hour on 26 July 2005 was 190 mm |
| Drainage allowance | 47 mm, the 5-year, 1-hour storm the combined sewers handle | 25 mm, the original drain design; BRIMSTOWAD's 50 mm/h upgrade reached about half the main drains *(reported)* |
| Bluespots | 7,833, 23,600 ha, holding 269 million m³ | 1,153, 6,500 ha, holding 32 million m³ |
| Ponded today | 5,740 ha (3,130 ha built-up); about 150,000 residents | 4,100 ha (970 ha built-up); about 580,000 residents |
| Ponded, 2100 upper case | 12,570 ha with 123 mm (+54%) | 4,400 ha with 390 mm (+88%) |
| Bluespots full today | 3,401 of 7,833 | 1,119 of 1,153 |

- **Chicago** has large hollows that a 1-hour storm only partly fills, so ponding grows steadily with the storm.
- **Mumbai's** hollows are nearly all full in the present-day storm, and the rest runs off to the creeks and the sea. Its ponded area barely grows with climate change, but the volume that runs off more than doubles, which the method can't place.

### Against recorded flooding

| Check | Within 30 m | Chance | Within 250 m | Chance |
|---|---|---|---|---|
| Chicago, 7,866 basement reports (July 2023): cloudburst ponding | 3% | 5% | 54% | 73% |
| … ponding with no drainage allowance (sewers already full; run before 0.7) | 7% | 10% | 64% | 78% |
| … river-method flooding | **38%** | 17% | **52%** | 31% |
| … either | 39% | 20% | 78% | 81% |
| Mumbai, 57 flooding spots: cloudburst ponding | 7% | 7% | 40% | 37% |
| … river-method flooding | 35% | 46% | 89% | 80% |

- **In Chicago, ponding sits away from the reports.** Removing the drainage allowance doubles the ponded area (12,000 ha, in the run before 0.7) but doesn't help. The deepest hollows the method fills are quarries, rail and expressway cuts, and forest-preserve lowlands along the Des Plaines, mostly not where people have basements. Basement flooding is sewer surcharge through house connections, spread across whole neighbourhoods. The river method did better because it floods broad, low flats, which on this lake plain are where the sewers back up.
- **In Mumbai, the checks can't separate either method from chance.** Ponding matches chance. The river method does worse than chance within 30 m and slightly better within 250 m, but the spot list's coordinates are about 1 km off (see [mumbai.md](mumbai.md)).

## What would make it work

- **Finer terrain.** Bluespots that matter for streets and basements are metres across; a 1–2 m lidar DEM is the usual input (Denmark uses 0.4 m). Chicago has 3DEP 1 m lidar; Mumbai has none open.
- **Burned-in buildings.** Raising buildings in the terrain makes streets the flow paths, as in the Danish screening.
- **Sewer catchments.** Assigning runoff to sewer catchments and their capacity instead of a uniform allowance; this needs MWRD or BMC data.
- **Better observations.** Chicago's 311 reports are good for this if paired with building data, for example by checking whether reports fall in blocks whose ground is lower than nearby streets.

## Reproduce

```bash
bash tools/runs/run_cloudburst.sh               # Chicago and Mumbai with cloudburst screening, and the point checks
bash tools/runs/chicago_cloudburst_nodrain.sh   # Chicago sensitivity: no drainage allowance
```
