# Aracaju — Minecraft 1:1 🇧🇷

A real-world recreation of Aracaju, Sergipe, Brazil, for Minecraft Java Edition.

- Scale: 1 block per metre horizontally
- Coverage: all of Aracaju municipality plus surrounding areas (approximately 356 km²)
- Generated chunks: 1,391,718
- Game mode: Creative
- Minecraft Java Edition 1.21.4 or newer (no mods required; keep bundled datapacks)

## Download and installation

Download **all four ZIP archives** from [Releases](https://github.com/MRed1987/Aracaju/releases). Extract them into the same directory so that they form a single `Aracaju 1-1` folder. Move this folder into your Minecraft saves directory (Windows: `%APPDATA%\.minecraft\saves`), then select the world in Singleplayer.

The world was generated from geographic data; building appearances, heights and interiors are approximate where source data is incomplete. Chunk and archive integrity were checked, but the world has not been tested inside the Minecraft client.

## v1.1 — landmark detail update (26 December 2026)

[Download the v1.1 update ZIP](https://github.com/MRed1987/Aracaju/raw/refs/heads/main/Aracaju_v1.1_update.zip) (requires the original v1.0 world).

This update replaces 467 terrain/entity chunks in 17 region files. It prioritizes the Caranguejo monument, the Orla arches, Oceanário, Catedral Metropolitana, Mercado Antônio Franco, Ícone, Aruanã Eco Praia Hotel, Pitú com Pirão da Eliane, and Ilha dos Namorados. The site layouts and architecture are reference-based approximations, not photographic replicas.

Close Minecraft, extract the ZIP, and run `py Apply-Aracaju-v1.1.py "PATH TO Aracaju 1-1"` with Python 3.9+. The installer verifies the original affected chunks, backs up the affected region files and preserves untouched chunks. Use a fresh v1.0 copy; the installer refuses to overwrite changed chunks. The installer and chunk integrity have been tested offline, but the updated world has not been opened in a Minecraft client.

## v1.2 — citywide detail update (26 December 2026)

[Download or build v1.2](https://github.com/MRed1987/Aracaju/tree/main/v1.2) (reproducible builder for a fresh v1.1 world; requires Linux or WSL with Python, g++ and zlib).

All 1,391,718 terrain chunks were examined. The procedural material pass changed 200,818 chunks, including asphalt, sidewalks, roof finishes and rooftop utilities. A further 13 public landmarks were individually modelled or refined, including Batistão, Ponte Aracaju–Barra dos Coqueiros, the historic centre, public parks, airport and shopping centres. All 893 protected terrain/entity chunks around the previously modelled landmarks remain byte-identical to v1.1. The underlying geographic footprint and horizontal scale are unchanged.

The complete prebuilt v1.2 save is available separately from the project owner. The builder in this repository is a small reproducible update rather than the multi-gigabyte save. Details, installation instructions and limitations are in the [v1.2 README](v1.2/README.md).

## v1.3 — Urban Edition (27 December 2026)

[Download the v1.3 incremental patch and optional Aracaju Urban 64 texture pack](https://github.com/MRed1987/Aracaju/tree/main/v1.3).

The patch refines 72 terrain/entity chunks in 9 region files, with 9,086 block edits, 154 additional display entities and 99 new invisible light blocks. Cleans up residual original geometry at three historic facades and the bridge's main navigation span. Includes 82 original 64×64 material textures for Minecraft Java 1.21.4. The v1.3 installer was tested against the original v1.2 chunks and verifies checksum matches before writing; untouched chunks were verified. The Minecraft client and texture pack have not been tested in-game.

## Data and acknowledgements

Generated with [Arnis 3.6.0](https://github.com/louis-e/arnis). Municipal boundary: [IBGE](https://www.ibge.gov.br/cidades-e-estados/se/aracaju.html). Geographic data: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), Overture Maps Foundation, Mapterhorn/Copernicus GLO-30, ESA WorldCover, and Meta/WRI.

