# GIS handoff packages

`hydroplan package CONFIG --out DIR` turns a finished run into a folder a GIS user can open without knowing hydroplan. The configs for the public study, Mumbai, are in `handoff/configs/`: `mumbai.json` packages the study's run folder, and `mumbai-demo.json` the demo, from the study's frozen data (below). A config for a client's project lives in that project's own folder, never in this repository: pass its path, e.g. `hydroplan package <project>/HYDROLOGY/<site>.hydroplan.json --out handoff/<site>`. The built packages go to `handoff/<site>/`, which git ignores; rebuild them with:

```bash
uv run hydroplan package handoff/configs/mumbai.json --out handoff/mumbai
uv run hydroplan package handoff/configs/mumbai-demo.json --out handoff/mumbai-demo
```

## What a package holds

| Item | Contents |
|---|---|
| `<site>.qgz` | The map: a QGIS project of the package (below). The same project is stored in `<site>.gpkg` |
| `<site>.gpkg` | **Results:** `planning_zones`, `flood_extents`, `flood_sources`, `basins`, `streams` (styled in QGIS). **Rasters:** `r_flood_depth_<case>` for each planning role, `r_planning_zones`, `r_stream_order`, `r_hand_m`, `r_climate_emergent_flood`. **Validation:** `val_<comparison>_agreement` (1 both, 2 run only, 3 reference only), `val_<comparison>_observations`, `val_<comparison>_waterways`. **References:** `ref_*`, clipped to the site. **Tables:** `cases`, `basin_table`, `stress_test`, `ensemble`, `validation_scores`, `layer_catalog`, `handoff_meta` |
| `rasters/` | Every run raster as a GeoTIFF in the package CRS, with `.qml` styles |
| `README.md` | How to open the map, set-up, validation summary, caveats, the layer catalogue with sources and licences, key codes, credits |
| `recipes/` | How each input file was made and how to make it again (config `"recipes"`) |
| `report.html`, CSVs, `summary.json` | The run's report and tables |

Everything is reprojected from the run's local equal-area grid to the CRS in the config: a UTM zone, so distances and areas are in metres and the EPSG code is standard. Area statistics in the tables come from the original equal-area grid.

## The map

Every package holds a QGIS project, `<site>.qgz`, and the same project inside `<site>.gpkg` (in QGIS's Browser panel, expand the GeoPackage and open the project under it). Its layer paths are relative, so the folder can be moved or zipped as it is. Groups, from the top of the layer list:

| Group | Layers | Shown at first |
|---|---|---|
| Streets and railways | references styled `streets` and `railways`, drawn above the flooding, faint | yes |
| The model's drainage | `streams` by Strahler order, wider and deeper in tone with each order, order 1 one grid cell wide (the run leaves its channel cells out of `flood_sources`); a second style, "one grid cell wide", is in the layer's Styles menu; `basins` | streams |
| Where the flooding comes from | `flood_sources`, one layer per planning case; one at a time | today's |
| How far the flooding reaches | `flood_extents` | no |
| Planning zones | `planning_zones` | no |
| Checks against other data, Reference layers | `val_*` vectors and references without a style | no |
| Ground | references styled `waterways`, `coastline`, `water`, `sea`, `land` | yes |
| Sources, licences and credits | `layer_catalog` | |

The ground is the "99% invisible basemap" of the City Connectivity paper's Figure 1: water #F2F5F7 and rivers #E7ECF0 barely off white land, so the flooding reads first. Street and railway widths are metres on the ground, as urban-morpho-engine's style library draws them, so the network thickens as one zooms in; minor streets show from 1:25,000 and secondary roads from 1:60,000. Street names are the style library's too, 10 m tall on the ground, so they come in from about 1:7,500. The channels follow the owner's drawings of channels by Strahler order: the tone deepens with the order (#9EC3CF, #76A9B9, #4F8FA2, #2A6A7D for orders 1 to 4) and the width grows evenly with it, 0.2 + 0.15 × order in points at the least, and in metres on the ground from one grid cell for order 1, with the highest order on top. Every layer carries its CRS, and QGIS measures on that CRS's ellipsoid, in metres and hectares. The map carries the print portfolio's furniture as QGIS canvas decorations: a scale bar bottom left (QGIS's "tick down" style, the nearest it has to the portfolio's ranked ticks), the open-circle north mark bottom right and the credits between them. Every layer's credit and licence are also in its properties (Layer Properties > Information), in `layer_catalog` and in each table's GeoPackage description. A config's `"disclaimer"` is in each of the run's own layers' properties too, as a usage constraint.

Rasters in the GeoPackage (`r_*`, `val_*_agreement`) are not in the project; add them from the Browser panel.

## Writing a config

```json
{
  "site": "mumbai",                          // file name of the GeoPackage
  "title": "Mumbai (Greater Mumbai), India",
  "run": "out/mumbai",                       // the run folder, or a run's GeoPackage alone (below)
  "summary": "…/summary.json",               // the run's summary: needed when "run" is a GeoPackage
  "bbox": [lon0, lat0, lon1, lat1],          // the area; otherwise the run's plan.json
  "epsg": 32643,                             // target CRS
  "doc": "docs/mumbai.md",                   // where the full write-up is
  "intro": "One paragraph for the README.",
  "settings": ["..."],                       // how the run was set up (README)
  "validation_summary": ["..."],             // headline scores (README)
  "caveats": ["..."],                        // shown first in the README and in handoff_meta
  "depth_caveat": "...",                     // attached to every depth layer in the catalogue
  "validation_notes": {"<compare folder>": "what it compared against"},
  "references": [{"layer": "ref_...", "path": "...", "source_layer": null, "where": null,
                  "description": "...", "source": "...", "licence": "...", "caveat": "",
                  "redistribute": true,              // false: leave it out, list it with "url"
                  "url": "where to view or request it"}],
  "scores_only": ["<compare folder>"],       // keep the scores, leave out maps, points and lines
  "not_included": ["data deliberately left out, and why"],
  "study_licence": "licence for the study's own results",
  "results_licence": "optional: the short licence of the run's own layers, for the catalogue and each layer's properties",
  "disclaimer": "what the results must not be used for (\"\" for none), at the top of the README's \"Read first\", in the map's description, in each result layer's usage constraint and in handoff_meta",
  "use_note": true,                          // the README's research-use sentence; a sentence of your own replaces it, "" for none
  "heading": "optional: the README's heading, else '<title>: flood screening handoff'",
  "attribution": ["credit line", "..."],     // the credit the run's own layers need, one line or several ([] for none)
  "map": {"title": "...", "sources_group": "...", "case_titles": {"present/existing": "Today"},
          "credit": "optional: the map's credit text, else every credit line",
          "notice": "optional: a short line drawn above the credit, e.g. what the map must not be used for"},
  "recipes": ["…/hydroplan.gpkg.json"]       // copied to recipes/
}
```

A reference may also give `"title"` (its name on the map), `"attribution"` (its credit line), `"style"` (one of `streets`, `railways`, `waterways`, `coastline`, `water`, `sea`, `land`: it is then drawn on the map) and `"label": {"field": "name", "where": "<filter>"}` (names along a line, in italic blue). The README lists every credit line once, under "Credits".

**A run's GeoPackage alone.** A study can keep a frozen copy of its run's GeoPackage, with the run's `summary.json` in its records, instead of the whole run folder. Name the GeoPackage as `"run"`, with `"summary"` and `"bbox"`. The package then holds the result layers and the references, and leaves out the rasters, the comparisons, the run's tables and its report. `handoff/configs/mumbai-demo.json` is one: the Mumbai demo, built from `docs/mumbai/data/` (the files the study's drawings were drawn from, frozen, with their recipes):

```bash
uv run hydroplan package handoff/configs/mumbai-demo.json --out handoff/mumbai-demo
```

Every `compare`, `compare-points` and `compare-network` result in the run's `compare/` folder is packaged and scored automatically, except those named in `scores_only`, which keep only their scores. Reference rasters keep their values. Reference vectors are clipped to the run's area with a fast rectangle clip, so province-wide polygons stay small.

## Licences

The packages are built for coursework and research. Reference layers keep their own licences, listed per layer in `layer_catalog` and the README:
- FEMA, USGS and CoSMoS data: public domain.
- JRC and EOS-RS: CC BY 4.0.
- UNOSAT: CC BY-SA.
- OpenStreetMap: ODbL.

**References that may not be passed on.** Mark such a reference `"redistribute": false` and give a `"url"` where to view or request it. The package leaves it out and lists it in the README under "Referenced, not included". A comparison against it would reproduce it too: an agreement map's "both" and "reference only" cells are the reference's extent, and scored points and lines carry its geometry. So name those comparisons in `scores_only`. Their scores stay in `validation_scores`, and their maps, points and lines are left out. The build refuses a withheld reference without a `url` and a `scores_only` name the run doesn't have.

The study's own results carry the licence set in `study_licence`; without one, the README asks users to check with the study owner before republishing.
