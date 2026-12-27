# Aracaju v1.3 — Urban visual polish
This is an incremental update for the v1.2 save and an optional original urban texture pack. It is not a new geographical generation.

## World update
- 72 terrain/entity chunks, 9 affected region files. 9,086 block changes; 154 new vanilla block-display entities.
- Cleanup of the original procedural facades at Palácio Olímpio Campos, Museu da Gente Sergipana, and Igreja Santo Antônio; details on plazas, paving and waterfront seating.
- Cleanup of obsolete low bridge supports in the navigation span of Ponte João Alves.
- 99 new invisible vanilla light blocks for night-time illumination.
- All existing designated v1.1 protected chunks preserved.

Download the entire v1.3 directory. Close Minecraft. Run the Python 3.9+ installer on a fresh v1.2 save:

```powershell
py Apply-Aracaju-v1.3.py "C:\path\to\Aracaju 1-1"
```

The installer validates raw chunk SHA-256 checksums, refuses to replace modified affected chunks, backs up affected region files, and preserves everything else. No C++ compiler is needed for this incremental patch.

## Aracaju Urban 64 (optional)
Copy `Aracaju_Urban_64.zip` to `.minecraft/resourcepacks/`, and enable it under Options → Resource Packs in Minecraft Java Edition 1.21.4. The pack targets resource-pack format 46 and may show a version warning in other versions. It contains 82 newly generated, original 64×64 textures for asphalt, paving, concrete, stone, terracotta, wood, glass and related architectural materials. No vanilla texture artwork is included. The pack is optional, requires no mods and affects other worlds if enabled globally.

The world data and installer were tested offline. The pack and resulting world have not been opened in a Minecraft client. Online reference photographs informed the landmark geometry; no photographs are redistributed. The map uses geographic and architectural approximations rather than a photographic reproduction of every building.
