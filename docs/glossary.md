# Glossary

Key terms used in the hydroplan studies, written for readers without a hydrology background. The study pages show these definitions when you tap an underlined term. `tools/site_pages.py` reads this file: each `###` heading is a term, and the paragraph under it is its definition.

## Flood hazard

### 100-year flood
A flood with a 1% chance of being equalled or exceeded in any given year, also called the 1%-annual-chance flood. It is not a flood that happens once a century: over a 30-year mortgage the chance of at least one is about 26%. Most flood maps and planning rules use it as the standard.

### Return period
The average time between events of a given size, the inverse of the annual chance. A 100-year event has a 1% annual chance; a 25-year event 4%.

### Design storm
The rainfall a flood study assumes, here the 100-year, 24-hour total at the site. It is a planning benchmark, not a forecast of any real storm.

### Riverine flooding
Flooding when rivers, streams, gullies or drains overflow their banks after heavy rain. In these studies it comes from the HAND method.

### Coastal flooding
Flooding from the sea when water levels rise above normal, from high tides, storm surge or waves. In these studies it comes from the bathtub method.

### Pluvial flooding
Flooding where rain falls, before it reaches a channel: water ponding in streets, underpasses and low spots because drains can't carry it away. The screening method here doesn't represent it well, especially where it depends on pipes and pumps.

### Flood extent
The area that floods, shown as a map outline. Most of the checks in these studies compare extents.

### Flood depth
How deep the water is at each place. Depths are harder to get right than extents and are only validated at one site (San Diego).

### Climate-emergent flood zone
Land that is dry in today's 100-year flood but floods in a future climate case. Planning to today's flood line leaves it exposed.

## Terrain and drainage

### DEM
Digital elevation model: a grid of ground heights. Everything in these studies starts from one. A DEM's cell size (30 m, 10 m) limits the smallest features it can show.

### Surface model
A DEM that records the top of whatever is there, including roofs and tree canopy. The Copernicus DEM is a surface model, so it makes cities and forests look higher than the ground and hides low streets and floodplains.

### Bare-earth DEM
A DEM with buildings and trees removed, showing the ground itself. FABDEM and lidar DEMs are bare-earth.

### Lidar
Laser scanning from aircraft. It measures ground height to within a few centimetres, and its bare-earth DEMs are the best terrain for flood work.

### Copernicus DEM
A free global surface model at 30 m, made for the EU's Copernicus programme from the German TanDEM-X radar satellite mission. It is the toolset's default terrain.

### FABDEM
Forest And Buildings removed DEM: a bare-earth version of the Copernicus DEM made with machine learning by the University of Bristol. It is free for non-commercial use only (CC BY-NC-SA 4.0).

### Catchment
The land that drains to a given point on a river, also called a watershed or drainage basin. Its size (drainage area, in km²) sets how big the river's floods get.

### Flow routing
Working out which way water runs from every cell of a DEM, downhill to the next cell (the D8 method picks the steepest of the eight neighbours). Adding up the cells upstream of each point gives its drainage area.

### Stream burning
Lowering mapped channels (drains, gullies) into the DEM before flow routing, so water follows the real channels even where the DEM can't see them. The true ground heights are still used to measure flood depth.

### Strahler order
A ranking of channels by size: headwater streams are order 1; where two order-1 streams meet they form order 2, and so on. The maps draw higher-order channels wider.

### Nallah
A drain or channelised stream in South Asia; Mumbai has hundreds of open nallahs carrying rain to the creeks.

### Upstream inflow
Water from catchment outside the study box that drains into it. The toolset routes a coarser DEM over a larger area to add that catchment where a river enters.

## Rainfall and runoff

### Cloudburst
A short, very intense downpour, often 50–150 mm or more in an hour or two, that overwhelms drains before rivers have time to rise. Copenhagen's cloudburst of 2 July 2011 dropped more than 100 mm in about two hours.

### Bluespot
A hollow in the terrain where water collects in a cloudburst because it has no surface outlet until it fills: an underpass, a sunken street, a courtyard, a low block. The cloudburst screening fills bluespots with runoff and spills the overflow downhill to the next.

### Drainage allowance
The rain the drains are assumed to carry away during a cloudburst, subtracted before the rest ponds. Here it's the storm the sewers were designed for, such as Chicago's 5-year, 1-hour storm.

### Runoff
The part of the rain that flows over the ground instead of soaking in. Paved city land produces much more runoff than forest.

### PAGASA
The Philippine Atmospheric, Geophysical and Astronomical Services Administration, the national weather agency. Its rainfall-intensity-duration-frequency curves give the design rainfall for each weather station.

### Habagat
The south-west monsoon in the Philippines, from about June to September. Combined with a passing typhoon it can bring days of heavy rain, as in Metro Manila in August 2012.

### Curve number
A number from 30 to 100 (the SCS Curve Number method) that sets how much rain becomes runoff, from soil type and land cover. Higher means more runoff.

### Stormwater storage
The volume of water (m³) that ponds, tanks or green infrastructure would need to hold to keep runoff at today's level as rainfall increases. Also called detention.

## The screening method

### HAND
Height Above Nearest Drainage: how far each cell sits above the channel it drains to. Land with a small HAND is close to the water and floods first. The toolset floods every cell whose HAND is below the river's flood stage.

### Flood stage
How high the river rises above its channel in the design flood, in metres. In the toolset it grows with drainage area and runoff; the value quoted for each site (1 m to 7 m) is for a 10 km² catchment and is set by calibration.

### Bathtub model
A simple coastal method: flood every low cell that is connected to the sea and lies below the coastal water level. It ignores defences, waves and how long the high water lasts.

### Coastal level
The sea level assumed during the 100-year coastal flood, in metres above mean sea level. It combines tide and storm surge.

### Screening model
A fast, simple model that shows where flooding is likely and how it changes with climate, to decide where detailed study is needed. It is not a substitute for an engineering flood study.

## Coast and tides

### Mean sea level
The average height of the sea over many years (MSL). The heights in these studies are measured from it.

### Chart datum
The low-water level that nautical charts and tide tables measure from. At Mumbai, mean sea level is 2.5 m above chart datum.

### MHWS
Mean high water springs: the average height of high tide at spring tides, the largest tides of the month.

### Storm surge
A rise of the sea caused by a storm's winds and low pressure pushing water onto the coast. It adds to the tide.

### Wave setup and run-up
Breaking waves raise the average water level at the shore (setup) and rush up the beach or cliff beyond it (run-up). FEMA's wave (VE) zones mark where run-up is dangerous.

### Tide gauge
An instrument that records sea level at a port, often for over a century. Records give the highest observed levels and the long-term trend.

### Land subsidence
The ground itself sinking, usually because groundwater is pumped out faster than it refills. Parts of Metro Manila sink 1–4 cm a year, faster than the sea is rising, so the relative rise is several times the global figure.

### Sea-level rise
The rise of mean sea level as oceans warm and expand and as glaciers and ice sheets melt. The studies use IPCC AR6 global projections (Chapter 9, Table 9.9: [AR6 WG1 Chapter 9](https://www.ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_Chapter09.pdf) [ref S2127]).

## Climate

### Global warming level
How much warmer the world is than in 1850–1900, averaged over 20 years (GWL). The toolset sets each climate case by its warming level, so it doesn't matter which year or scenario gets there. Long-term warming reached about 1.4 °C by 2025: human-induced warming was 1.37 °C (Forster et al. 2026, *Indicators of Global Climate Change 2025*: [IGCC 2025](https://essd.copernicus.org/articles/18/3889/2026/) [ref S2102]), and Copernicus's long-term estimates are 1.38–1.41 °C (*Global Climate Highlights 2025*: [C3S](https://climate.copernicus.eu/sites/default/files/custom-uploads/GCH-2025/GCH2025-full-report.pdf) [ref S2107]). The toolset uses 1.38 °C.

### SSP
Shared Socioeconomic Pathway: an IPCC scenario of how society, energy use and emissions might develop. SSP1-2.6 is low emissions, SSP2-4.5 intermediate, SSP3-7.0 high and SSP5-8.5 very high.

### CMIP6
The sixth Coupled Model Intercomparison Project: the coordinated set of climate-model experiments behind the IPCC's 2021 assessment (AR6). The studies use the warming paths of 34 of its models.

### Climate model
A computer simulation of the atmosphere, oceans, land and ice that solves the physics of the climate on a global grid, typically 50–250 km across.

### Ensemble
A set of runs from many climate models or scenarios. The spread across them shows how uncertain a projection is.

### Climate sensitivity
How much the world eventually warms when CO₂ doubles. The IPCC's likely range is 2.5–4 °C; some CMIP6 models run hotter than that.

### Model screening
Leaving out models whose simulated recent warming doesn't match observations. The studies keep models within 0.25 °C of the present long-term warming level in 2025.

### Clausius–Clapeyron rate
Warmer air can hold about 7% more water vapour per degree of warming, so heavy rain tends to get about that much heavier: IPCC AR6 projects extreme daily rainfall to intensify by about 7% for each 1 °C of global warming (Summary for Policymakers, B.2.4: [AR6 WG1 SPM](https://www.ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_SPM.pdf) [ref S2120]). Short, intense bursts can increase faster.

### Rainfall uplift
The percentage increase applied to the design storm for a climate case, from its warming level and an uplift rate per degree of global warming. The rates are those of Australian Rainfall and Runoff v4.2 (2024), Book 1, Chapter 6, Tables 1.6.1 and 1.6.5 ([ARR v4.2 Book 1](https://www.arr-software.org/pdfs/ARR_190514_Book1_V4.2.pdf) [ref S2144]): for a 24-hour storm, 8% per °C central, with a likely range of 2–15%; for a storm of 1 hour or less, 15% per °C, likely 7–28%.

### High-end storyline
A low-likelihood, high-impact case, for stress testing what would be hardest to undo, not a forecast. Its warming is 4.4 °C, the SSP5-8.5 best estimate for 2081–2100 (IPCC AR6 WG1, Summary for Policymakers, Table SPM.1: [AR6 WG1 SPM](https://www.ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_SPM.pdf) [ref S2120]). Its sea level is the 83rd percentile of AR6's low-confidence SSP5-8.5 projections, 1.60 m by 2100 relative to 1995–2014 (IPCC AR6 WG1, Chapter 9, Table 9.9: [AR6 WG1 Chapter 9](https://www.ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_Chapter09.pdf) [ref S2127]); it is the dashed curve of Figure SPM.8. AR6 reports results at 4 °C of warming and says a rise approaching 2 m by 2100 cannot be ruled out, but it does not pair 4 °C with 2 m.

### IPCC AR6
The Sixth Assessment Report of the Intergovernmental Panel on Climate Change (2021–2023), the most recent full assessment of climate science.

## People and displacement

### Exposure
People or property inside a hazard area, here the modelled flood extent. Being exposed doesn't mean being harmed: that depends on depth, warning, building type and the ability to cope.

### Displacement
People forced to leave their homes by a disaster, whether evacuated before it or made homeless by it. IDMC counts displacements as movements, so one person moved twice counts twice.

### IDMC
The Internal Displacement Monitoring Centre in Geneva, which records displacement by conflict and disasters in every country in its Global Internal Displacement Database.

### Gridded population
A map that spreads census counts over a grid of cells, usually about 100 m, using satellite-mapped buildings and land cover. Examples are GHS-POP from the European Commission and WorldPop from the University of Southampton.

### Informal settlement
Housing built without formal land title or planning permission, often dense, on marginal land such as riverbanks, floodplains and shorelines. Censuses and gridded population maps tend to undercount the people living there.

### Very dense area
In these studies, a cell with more than 30,000 residents per km² on the main population map. Gridded population is least reliable at these densities, so the pages report how many exposed people live in them.

## Checking the results

### Validation
Comparing model results with independent information, such as official flood maps, satellite images or records of real floods, to see how far to trust them.

### Calibration
Adjusting a model setting (here the flood stage or coastal level) until results best match a reference map. A calibrated value then needs checking against data that wasn't used to set it.

### Leave-one-out
A calibration check: set the value using all but one reference, then score the one left out.

### Hit rate
The share of the reference's flooded area that the model also floods. 1 means nothing was missed.

### False alarm ratio
The share of the model's flooded area that the reference doesn't flood. 0 means no false alarms.

### CSI
Critical success index: the overlap of the two flood maps divided by everything either one floods. 1 is a perfect match and 0 no overlap at all. It's the main score in these studies.

### Error bias
Run-only area divided by reference-only area. Above 1 the model overpredicts, below 1 it underpredicts.

### Skill
How much better than chance the model locates recorded floods: the hit rate compared with the share of land that would be hit by flooding placed at random.

### Reference map
An independent flood map used for checking, such as FEMA's flood zones, Project NOAH's hazard maps or JRC's global map. Most are models themselves, so agreement shows consistency, not truth.

### JRC GloFAS
The European Commission's global river flood hazard maps at about 90 m, from the Global Flood Awareness System. Available everywhere, but coarse.

### Project NOAH
The Philippines' national hazard-mapping programme, now run by the University of the Philippines. Its flood maps show 5-, 25- and 100-year flooding in three depth classes for every province, and are the main reference for the four Philippine studies.

### FEMA flood zones
The US Federal Emergency Management Agency's official flood maps (FIRMs). The 1% zones (A, AE, VE) mark the 100-year flood; BFE is the base flood elevation.

## Planning and outputs

### Planning zones
Six land categories the toolset derives from the flood results to guide land use: Blue network, Conserve, Adapt, Limit disturbance, Green infrastructure opportunity, and Preferred development.

### Blue network
Channels and the land right beside them, to keep free for water.

### Conserve
Land that floods deeply in the future climate case; keep it as open space that can flood.

### Adapt
Land that floods shallowly; build only with raised floors, flood-proofing or other adaptation.

### Limit disturbance
Steep land where clearing and building raise runoff and landslide risk.

### Green infrastructure opportunity
Dry, low-slope land well placed for ponds, wetlands or parks that store runoff.

### Preferred development
Land outside the flood zones and off steep slopes.

### Stress test
Re-running the model with rainfall raised step by step (0 to +60%) to see where flooding or storage needs change sharply. Also called decision scaling.

### GeoPackage
An open file format (.gpkg) that holds many GIS layers, vectors and rasters, in one file. Each study's handoff is one GeoPackage.

### CRS
Coordinate reference system: how map coordinates relate to places on Earth. The handoffs use each site's UTM zone, so distances are in metres.
