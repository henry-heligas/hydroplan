# Rainfall records and their baseline warming

A design storm read from a rainfall record carries the climate of the years the record covers. hydroplan scales it by
the warming between that baseline and each case's warming level, so the baseline has to be the warming of the
record's own years: the mean global surface temperature over its data years, in °C above 1850–1900.

## How the values were worked out

- **Data years** come from each record's own documentation: station lists in NOAA Atlas 14, the Illinois State Water
  Survey's bulletins, the PAGASA and UP DREAM reports, the Indian Meteorological Department station papers.
- **Central** is the mean of the Indicators of Global Climate Change (IGCC) four-dataset annual series over those years
  ([Forster et al. 2026](https://essd.copernicus.org/articles/18/3889/2026); data
  [ClimateIndicator/data v2026.06.02](https://github.com/ClimateIndicator/data)). The series reproduces the paper's
  own figures: 1.256 °C for 2016–2025 against the published 1.26.
- **Low and high** are the lowest and highest mean across four datasets (IGCC, HadCRUT 5.1, NOAAGlobalTemp 6.0,
  Berkeley Earth) and across the plausible years where a record's years are not published.
- **A lower baseline leaves more warming to add**, so the low end is the cautious one.

Each run reports its record and, for every climate case, the rain uplift at the high, central and low baseline, with
the developed land flooded at each read off the rainfall stress test (rain only, present-day sea level). That costs no
extra flood runs.

## The records

Name a record with `--set rain_record=KEY` on `hydroplan region run`. It sets `baseline_gwl_c` to the record's central
value, unless you set `baseline_gwl_c` yourself.

| Key | Record | Data years | Low | Central | High |
|---|---|---|---|---|---|
| `noaa-atlas14-vol3` | NOAA Atlas 14 Vol. 3, Puerto Rico and the US Virgin Islands | stations 1899–2004; St Thomas stations 1972–2003 | 0.37 | 0.47 | 0.59 |
| `noaa-atlas14-vol6` | NOAA Atlas 14 Vol. 6, California | 18 stations near San Diego–Tijuana, 1850–2010, median end 2006 | 0.25 | 0.31 | 0.39 |
| `noaa-atlas14` | NOAA Atlas 14, volume not named | typically about 54 years ending 2004–2010 | 0.24 | 0.35 | 0.50 |
| `isws-bulletin75` | Illinois State Water Survey Bulletin 75 | 1948–2017, trend-adjusted to represent 2017 | 0.92 | 1.14 | 1.27 |
| `era5-1991-2020` | ERA5 reanalysis via the Open-Meteo archive | 1991–2020 | 0.79 | 0.87 | 0.97 |
| `pagasa-mactan` | PAGASA Mactan rainfall-intensity record (Cebu) | 37 years, between 1972–2008 and 1980–2016 | 0.51 | 0.66 | 0.82 |
| `pagasa-science-garden` | PAGASA Science Garden (Metro Manila) | from 1961; end year not published | 0.37 | 0.50 | 0.66 |
| `pagasa-davao` | PAGASA Davao | 26 years, ending 2000–2014 | 0.46 | 0.65 | 0.87 |
| `pagasa-lumbia` | PAGASA Lumbia (Cagayan de Oro) | 26 years, ending 2000–2014 | 0.46 | 0.65 | 0.87 |
| `imd-mumbai` | IMD Colaba and Santacruz (Mumbai) | Colaba 1901–2004, Santacruz 1950–2004 | 0.19 | 0.33 | 0.49 |
| `generic-late-20th-century` | Source unknown | a 30-year window between 1961 and 2010 | 0.35 | 0.49 | 0.68 |

Notes on particular records:

- **NOAA Atlas 14.** No station selection tested reaches 0.6 °C, the value hydroplan used before 0.7, and none comes
  near the 0.8–1.0 °C the README once gave. Data end in December 2004 for Vol. 3
  ([NOAA Atlas 14 Vol. 3](https://www.weather.gov/media/owp/oh/hdsc/docs/Atlas14_Volume3.pdf),
  [Vol. 6](https://www.weather.gov/media/owp/oh/hdsc/docs/Atlas14_Volume6.pdf)).
- **Bulletin 75.** Its values are trend-adjusted to represent 2017
  ([ISWS Bulletin 76 abstract](https://www.ideals.illinois.edu/items/132431)), so the central is IGCC's human-induced
  warming in 2017 (likely 0.9–1.4 °C), not the mean of 1948–2017 (0.51 °C), which would apply only to an unadjusted
  record. The bulletin's own text could not be fetched; the 1948–2017 data years come from the
  [companion report](https://ideals.illinois.edu/items/110212).
- **ERA5.** Copernicus publishes 0.88 °C for ERA5's 1991–2020 offset (Global Climate Highlights 2025). hydroplan now
  asks Open-Meteo for ERA5 by name: its default blends in the IFS forecast model from 2017, and its documentation
  advises ERA5 alone for climate work ([Open-Meteo historical weather API](https://open-meteo.com/en/docs/historical-weather-api)).
- **PAGASA records.** No fetched document gives their start and end years; the windows are bounds from the station
  start dates and the report dates ([PAGASA Science Garden](https://pubfiles.pagasa.dost.gov.ph/pagasaweb/files/cad/CLIMATOLOGICAL%20EXTREMES%20(as%20of%202025)/Science%20Garden.pdf),
  [Mactan](https://pubfiles.pagasa.dost.gov.ph/pagasaweb/files/cad/CLIMATOLOGICAL%20EXTREMES%20(as%20of%202025)/Mactan.pdf),
  [Davao](https://pubfiles.pagasa.dost.gov.ph/pagasaweb/files/cad/CLIMATOLOGICAL%20EXTREMES%20(as%20of%202025)/Davao.pdf);
  UP DREAM reports for [Davao](https://dream.upd.edu.ph/assets/Publications/UP-DREAM-River-Reports/FMC/DREAM-Flood-Forecasting-and-Flood-Hazard-Mapping-for-Davao-River-Basin.pdf)
  and [Cagayan de Oro](https://dream.upd.edu.ph/assets/Publications/UP-DREAM-River-Reports/FMC/DREAM-Flood-Forecasting-and-Flood-Hazard-Mapping-for-Cagayan-de-Oro-River-Basin.pdf)).
  Science Garden's record length was not found, so it is the weakest value here.
- **Mumbai.** The 600 mm design value averages the two stations' 100-year estimates, so the baseline averages their
  means, 0.25 and 0.41 °C ([Current Science 106(5), 2014](https://www.currentscience.ac.in/Volumes/106/05/0698.pdf)).

## Your own record

Find the years the record's data cover, then average the IGCC annual series over them; for a multi-station record,
weight each station's years by its data years. Give the low and high from the other datasets if you can.
