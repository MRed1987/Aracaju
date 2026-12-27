# Aracaju 1:1 — Ultimate Coast Edition v2.1.0

A complete standalone Minecraft Java Edition **1.21.4** save. No prior version, mods, Python or compiler required for the release archive.

## New refinements
- All **1,391,718 terrain chunks** examined; 132,876 improved by the street continuity pass (89,388 asphalt and 748,287 pavement blocks), across 694 region files.
- Local refinements: 6,148 block edits, 2,454 new detailed block displays, replacing 218 old sculpture displays.
- Rebuilt Caranguejo sculpture and 12 fine-modelled palms around the coast and hotel.
- New poolside parasols, seating and loungers at Aruanã Eco Praia Hotel; dining details and warm lamps at Pitú com Pirão da Eliane; Ícone nameplate; two-level tour boat and additional shade on Ilha dos Namorados.
- 112 original 128-pixel material textures including a 16-frame still-water animation.
- 22 guided aerial viewpoints: `/function aracaju:tour`.

## Installation
Extract the release ZIP, back up any older world with the same folder name, move `saves/Aracaju Ultimate` into the Minecraft saves directory, and choose the world in Java Edition 1.21.4 Singleplayer. **Keep the arnis_tall datapack**. Start with moderate render distance; densely detailed sites use vanilla block displays and may require more resources.

## Reproducible street continuity pass
This source is for technical inspection or reproducing the citywide stage against the v2.0 world, not a required installation step. Linux or WSL with C++17 and zlib:

```bash
g++ -std=c++17 -O3 -pthread street_continuity.cpp -lz -o street_continuity
./street_continuity "/path/to/v2.0/Aracaju Ultimate/region" /path/to/temporary-region-build protected_chunks.txt 7
```

The program writes **only changed region files** into the output directory, preserving the input. Verify the output before merging it into a copy. Do not reapply to the prebuilt v2.1 world. The bespoke landmark and resource-pack work is included in the complete v2.1 save separately from the citywide pass.

## Validation
See [validation.json](validation.json). All terrain chunk positions were verified; 6,725 protected chunks outside the intended manual revision zones remained byte-identical. All new display entities were parsed and checked for unique UUIDs. The game client was not run; decorative assets and unmapped facades/interiors remain interpretive rather than surveyed or photogrammetric. Included previews are offline renders of the saved world, not screenshots from the game.

Geodata © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Original generator [Arnis](https://github.com/louis-e/arnis). Unofficial Minecraft fan project.