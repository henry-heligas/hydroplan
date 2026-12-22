# Local knowledge

The studies are built from satellite data and global models. People who live in these places know things those sources miss: settlements left off the population maps, how high past floods rose, and the drains, pumps and walls that decide who actually floods. The hub page's **Add local knowledge** tab collects that knowledge, and the instructor reviews it before it goes into the next runs. This is the human half of the hybrid method described in [population.md](population.md#local-knowledge).

## How it works

1. **Contribute.** A student or resident opens the hub's "Add local knowledge" tab, or follows the "add it to the study" link on any study page, which opens the tab with that study chosen. They fill in:
   - **what kind of knowledge:** a missing or undercounted settlement, a past flood, a defence, a place where the map is wrong, or something else;
   - **where:** a place name, and coordinates if they have them;
   - **details:** when it happened, how deep the water was and how many households, where relevant, plus a description in their own words;
   - **how they know it.**

   Consent is required. Credit by name is optional; otherwise the contribution stays anonymous.
2. **Review.** Editors of the hub (the instructor) see every contribution in a review table, and mark each one as accepted, needs checking, or not used, with an optional note the contributor can read.
3. **Use.** The instructor downloads the accepted entries as GeoJSON, or Claude reads them directly from the page's database. Then:

   ```bash
   uv run python -I tools/local_knowledge.py local_knowledge_accepted.geojson --out data/local
   ```

   This writes `data/local/<site>/community/` layers:
   - **`flood_marks.geojson`:** score the run against it with `hydroplan compare-points out/<site> data/local/<site>/community/flood_marks.geojson --name community-floods --label-field place`, as with San Diego's high-water marks.
   - **`settlements.geojson`:** compare its household counts with the population maps' figures nearby.
   - **`unlocated.json`:** entries with only a place name, to be located by hand.

## Who sees what

| | Contributor | Other contributors | Editors (instructor) |
|---|---|---|---|
| Their own contributions | read, add, remove | — | read, review |
| Other people's contributions | — | — | read, review |
| Review decisions on their own entries | read | — | read, write |

This is enforced by the page's database rules, not just hidden in the page. Two caveats on those rules:
- **They are rules, not encryption:** anyone who can publish a new version of the hub could change them.
- **They need an account:** contributors must be signed in to claude.ai and have Contributor access to the hub.

Settlement locations can expose residents to eviction, so they stay out of the published pages. Only aggregated, reviewed findings are described there, without names unless the contributor asked for credit.

## Ethics in brief

- Ask contributors not to name or photograph private people.
- Treat every entry as a lead to check, not a fact. The review step exists for this.
- Report back. When contributions change a study, say so on its page, so contributors can see their knowledge was used.

## Trying it locally

```bash
uv run python tools/site_pages/preview.py
```

This builds the pages and serves them at http://127.0.0.1:8000/studies_hub.html#contribute. A small stand-in for claude.ai stores entries in your browser and applies the same access rules. Use the corner toolbar to switch between Student A, Student B, the Instructor and a signed-out visitor; "Reset data" clears it. Nothing leaves your machine.
