# Displacement by disasters: the global picture

The Mumbai study's [displacement page](mumbai.md) counts how many times floods and storms have forced people to leave their homes. This page explains where those numbers come from and what they can and can't tell you. Compiled in October 2026; figures are from the sources linked, and the yearly splits by hazard were added up from IDMC's event file saved in `data/reference/idmc/`.

## What IDMC is

The Internal Displacement Monitoring Centre (IDMC), part of the Norwegian Refugee Council and based in Geneva, has tracked people forced to move within their own country since 1998, and disaster displacement since 2008. It publishes the Global Internal Displacement Database (GIDD), checked annual figures for every country, and the Internal Displacement Updates (IDU), provisional figures added daily as events happen. Most numbers come from national disaster agencies, the Red Cross and UN agencies, and IDMC compiles them. [IDMC data portal](https://www.internal-displacement.org/database/displacement-data/)

## Worldwide totals

- **2025: 29.9 million disaster displacements**, down 35% from 2024 but still 13% above the average of the previous ten years. Conflict caused more displacements than disasters (32.3 million), the first time on record. [GRID 2026](https://www.internal-displacement.org/global-report/grid2026/)
- **2024: 45.8 million disaster displacements in 163 countries and territories**, the highest since records began in 2008. The United States alone recorded 11 million, the most ever for one country. [GRID 2025](https://www.internal-displacement.org/global-report/grid2025/) Most came from hurricanes Milton (5.9 million) and Helene (2.5 million). [GIDD, United States](https://data.humdata.org/dataset/idmc-idp-data-usa)
- **13.6 million people were still living in displacement because of disasters at the end of 2025**, out of 82.2 million internally displaced people worldwide. [GRID 2026](https://www.internal-displacement.org/global-report/grid2026/)
- **The Philippines alone accounted for 36% of 2025's disaster displacements**, and a third of the year's total came in November, when typhoons Kalmaegi (Tino) and Fung-wong (Uwan) struck. [GRID 2026](https://www.internal-displacement.org/global-report/grid2026/)

## Floods and storms dominate

| Year | All disasters | Storms | Floods | Storms + floods |
|---|---|---|---|---|
| 2024 | 45.8 million | 25.8 million (56%) | 18.5 million (40%) | 96% |
| 2025 | 29.9 million | 18.0 million (60%) | 7.8 million (26%) | 86% |

Earthquakes made up most of the rest in 2025 (2.4 million), with wildfires at 0.7 million. [GIDD disaster events, all countries](https://data.humdata.org/dataset/idmc-internal-displacements-new-displacements-associated-with-disasters)

## Data caveats

- **Movements, not people.** A family that evacuates before a typhoon and again after a second one counts twice. The yearly totals can't be read as "people displaced".
- **Pre-emptive evacuations are included.** Good early warning raises the number. IDMC counted 2.4 million pre-emptive evacuations in 2025, mostly in Chile and Cuba, and calls this "a significant underestimate" because many countries don't report them separately. [GRID 2026](https://www.internal-displacement.org/global-report/grid2026/)
- **Typhoon floods count as storms.** IDMC files an event under its trigger, so river flooding caused by a typhoon is "storm". "Flood" means floods without a named storm, such as monsoon rain.
- **Figures are mostly national or provincial.** City-level numbers exist only when a local agency reported one, so a study often can't say how many movements happened in the city itself.
- **Reporting is uneven.** Countries with active disaster agencies, like the Philippines, report every evacuation, while small events in other places may be missing. Provisional IDU figures can change before the annual GIDD release.

## Getting the data

The country files are free to download without logging in from the Humanitarian Data Exchange (HDX), for example [GIDD for the Philippines](https://data.humdata.org/dataset/idmc-idp-data-phl) and [IDU for the Philippines](https://data.humdata.org/dataset/phl-idmc-idu-events). IDMC's own [API](https://helix-tools-api.idmcdb.org/external-api/) needs a registered `client_id`. The data may be reused with credit to IDMC under a Creative Commons Attribution 3.0 IGO licence. [IDMC terms of use](https://www.internal-displacement.org/terms-of-use/)
