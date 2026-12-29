# Aracaju 1:1 — Architectural Realism v3.0.0

A complete standalone Minecraft Java Edition 1.21.4 save (no mods). Based on the validated complete v2.9.0 world with two independent architectural passes.

- Examine every original terrain chunk; refine actual raised building exteriors only where a covered floor, exterior clearance and continuous wall are detected. Existing glazing receives masonry sills; inferred glazing aligns vertically and respects existing windows and doors; roof-edge bands and durable roofing use restrained materials. No arbitrary building footprint or height changes.
- Reconcile the original Arnis coordinates against the saved area metadata and open OSM building ways with explicit height, storey and architectural tags. Compare actual roof and surrounding ground heights, record discrepancies, and adapt safe existing roof/wall materials only for high-confidence footprint matches with explicit colour/material tags.
- Preserve all previous hand-built/protected landmarks and every entity-bearing chunk. Existing interior geometry, road network, world coverage, resource pack and traffic systems remain. No structural changes are made merely to close a height discrepancy; source tags are incomplete and may be inaccurate.
- Includes geographic audit CSV, original extracted OSM tagged geometry (ODbL), regional architecture statistics, verification reports, and before/after offline renders of the actual saved geometry. Building floor estimates are heuristic, not independently surveyed.
- `/function architecture:tour` opens selected spectator viewpoints; `/gamemode creative` returns to Creative. Earlier tour functions remain.
- Representative checks use the official private Minecraft 1.21.4 server; client graphics and frame rate are not yet tested. Previews are offline renderings, not actual game screenshots.

**Installation:** extract the complete ZIP, back up any earlier edition, move `saves/Aracaju Ultimate` into your Minecraft Java 1.21.4 saves directory. Keep all bundled datapacks including `arnis_tall`.

Data: © OpenStreetMap contributors, ODbL 1.0; https://www.openstreetmap.org/copyright and https://opendatacommons.org/licenses/odbl/1-0/. The included source tag extract and derivative geographic audit are available under ODbL. Original world generated using Arnis and the sources credited in the project README.
