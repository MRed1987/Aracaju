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

## Data and acknowledgements

Generated with [Arnis 3.6.0](https://github.com/louis-e/arnis). Municipal boundary: [IBGE](https://www.ibge.gov.br/cidades-e-estados/se/aracaju.html). Geographic data: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), Overture Maps Foundation, Mapterhorn/Copernicus GLO-30, ESA WorldCover, and Meta/WRI.

