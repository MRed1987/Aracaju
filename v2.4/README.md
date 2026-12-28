# Aracaju 1:1 — Ultimate Living City Edition v2.4.0

A standalone Minecraft Java Edition **1.21.4** save. Keep the included `arnis_tall` datapack. Extract the release archive and move `saves/Aracaju Ultimate` into Minecraft's saves directory. No mods, compiler or previous archive needed for the prebuilt release.

## Citywide indoor pass

All **1,391,718** existing terrain chunks scanned; **305,363 qualifying connected indoor floor areas** furnished (not a count of individual buildings). 3,802,645 furniture blocks, 3,104,572 carpet blocks, 761,516 invisible light blocks and 955,702 ladder blocks span 150,803 new links between aligned floors. Independently verified **8,624,435 changed block states**, exactly 213,336 changed terrain chunks in 828 regions. The verifier compared every changed block state, checked every original chunk position, verified unchanged heightmaps and no edits to top surfaces, and confirmed the only non-air replacements were 150,803 internal floor blocks replaced by ladders. 7,666 protected chunks stayed byte-identical throughout the procedural stage.

The pass uses the existing floor, roof and wall geometry, rejects unverified/open boundaries and tiny/narrow spaces, and places furniture groups, bookshelves, counters, seats, carpets and lights inside existing rooms. It preserves existing doorway clearances; it does not guarantee that each modelled room has a complete ground-level access route. The pass is intentionally conservative about external walls, existing furnishings and buildings crossing region/protection boundaries. The room count includes floors of multi-storey structures. Some eligible areas receive lighting rather than furniture if placement is constrained.

## Bespoke interiors

- Aruanã Eco Praia Hotel: Sollo-inspired timber dining fixtures, place settings, chairs and three sample guestroom layouts with beds, linens, nightstands and desks; based on public hotel descriptions/reference photographs, not a measured floor plan.
- Pitú com Pirão da Eliane: Preserve all previous facade and dining detail, add four additional dining groups and fourteen masonry-adjacent shelves with vessels.
- Ícone: 24 fictional floor areas across two existing tower shells, with lounges, dining groups, bedrooms, additional living areas, 24 kitchen installations, 24 extra bedrooms, 48 new partition runs, desks, cabinetry and two internal ladder shafts connecting 12 floors each. These are illustrative, **not actual private apartment plans**.
- 6,005 new deterministic block displays, validated against previous entity records; all previous non-new entities preserved.
- 41 guided destinations via `/function aracaju:tour`, including new interior samples, with solid footing and block clearance verified.

Reference sources consulted: [Hotel Premium rooms](https://aruanahotel.com.br/apartamentos/premium/), [hotel services](https://aruanahotel.com.br/servicos/), [Sollo restaurant](https://aruanahotel.com.br/gastronomia/restaurante-sollo/), [2025 Pitú dining reference](https://www.dicasdami.com.br/2025/03/pitu-com-pirao-da-eliane-aracaju-se.html?m=1). No source photographs are included.

## Reproducible build against fresh v2.3.0 archive

Use Linux with a C++17 compiler, zlib, Python 3, NumPy, SciPy; Blender is optional for previews. Preserve the pristine base ZIP. The scripts use the expected local paths.

1. Place verified v2.3.0 release archive at `base.zip` (SHA-256 e601fb5b8f2a6d6d6035766cee8c085b8b8bae17d4ad85feacc647f549d4b43c) and extract to `package/`.
2. Run `g++ -std=c++17 -O3 -pthread interiors.cpp -lz -o interiors`.
3. Run `./interiors "package/saves/Aracaju Ultimate/region" built protected_chunks.txt 7 > build.log 2>&1`.
4. Run `python manual.py` and `python icone_access.py`.
5. Extract original manual terrain region files from the base archive to `original_manual/` (r.12.-7.mca, r.5.3.mca and r.8.-16.mca).
6. Run `g++ -std=c++17 -O3 -pthread verify.cpp -lz -o verify`; then `./verify "package/saves/Aracaju Ultimate/region" built protected_chunks.txt original_manual > verify.log 2>&1`.
7. Run `python merge.py`. This verifies the manual edits are in protected chunks and merges them into the citywide stage, preserves every other compressed chunk, checks arrival clearance and updates tour metadata.
8. Run `python icone_details.py` for the additional fictional tower fit-out, after merging.
9. Optionally extract the included resource pack into `textures/`, run `python preview_export.py`, then use `blender -b --python preview_render.py -- <name> <name>` for each of the five view names listed in the exporter. Rendered views are of actual saved geometry; they use cropped render volumes and the Ícone view uses a cutaway.
10. Run `python package_release.py` to create the full archive in `/workspace/shared/`. Use an existing writable output directory or adjust that path for your build.

## Limits

The horizontal geographic 1:1 scale and all previous geographic coverage are retained. The interiors are procedural and manually composed interpretations, not a measured survey. Not every building, apartment or small room is furnished. Actual doors, geometry, access and furniture placement depend on the source map. Offline archive, chunk, block-state, entity and teleport clearance checks passed; no Minecraft client test has been performed. Fine sub-block displays look realistic but are decorative, not full collision objects. High density can affect performance. See `living_city_validation.json` for the detailed verification.

Original map generated with Arnis; geographic data © OpenStreetMap contributors and other sources documented at repository root.
