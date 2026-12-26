# Aracaju v1.2 — citywide refinement
Requires a fresh v1.1 world. This directory contains the reproducible builder, not the complete prebuilt world. Keep the v1.0 world and v1.1 patch available to prepare the input. For Windows, the complete five-part v1.2 save is available separately from the project owner.

## Build (Linux / Windows Subsystem for Linux)
Install Python 3.9+, g++ and zlib development headers (for Ubuntu: `sudo apt install python3 g++ zlib1g-dev`). Download this directory in full (e.g. using the repository's Download ZIP option).
Close Minecraft. Use a fresh v1.1 save which has not been opened or modified. Keep at least 9 GiB of free disk space on the output filesystem, and run:

```bash
python3 Apply-Aracaju-v1.2.py "/path/to/Aracaju 1-1" "/path/to/Aracaju v1.2"
```

The builder creates a new copy, scans the original region files, and installs the landmark NBT patches after validating their SHA-256 checksums. The source is never overwritten. The city-level processing and all landmark data were validated offline; the combined installer has not been run end-to-end on Windows/WSL. Do not remove the world's datapacks.

## What's new
- All 1,391,718 terrain chunks checked; 200,818 refined by the citywide material pass.
- 10,350,178 road surface blocks, 1,690,133 sidewalk blocks, 2,059,175 roof blocks, 5,619 pairs of rooftop utility blocks processed.
- 13 additional individually modelled or refined landmarks: Palácio Olímpio Campos, Igreja Santo Antônio, Museu da Gente Sergipana, Ponte do Imperador, Largo da Gente Sergipana, Batistão, Aeroporto Santa Maria, Ponte Aracaju–Barra dos Coqueiros, Parque da Sementeira, Parque dos Cajueiros, Orla Pôr do Sol, Shopping Jardins, and RioMar.
- The 893 protected terrain/entity chunks around the previously modelled landmarks are byte-identical to v1.1.
- Full coverage and horizontal 1:1 scale preserved.

These are geographic and reference-based approximations, not a photographic replica. Individual generic buildings and interiors are not custom recreated. Chunk integrity and positions were checked, but the complete save has not been opened in a Minecraft client.

Geographic data: © OpenStreetMap contributors (https://www.openstreetmap.org/copyright); OSM data was used for footprints. Satellite imagery and photographs were consulted as visual reference only; none are included in this repository.
