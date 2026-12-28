# Aracaju v2.8 — Citywide Renewal

Preserves the full v2.7 standalone Minecraft Java 1.21.4 city, including protected hand-built landmarks, all previously saved entities, traffic and coastal systems. This is a whole-world geometry audit and conservation-minded improvement, not a survey of private interiors or exact facade material.

- Detects rooms beneath existing constructed roofs from actual NBT, with prior furniture-aware floor detection and smaller qualifying interiors. Six deterministic room themes. Prioritizes coherent two-piece furniture groups after a local connectivity flood proves that nearby walkable cells stay connected. Avoids door and ladder vicinity; does not remove existing furniture.
- On unglazed generic walls only, checks an existing solid bay, an enclosed floor area and actual outdoor clearance before replacing one wall block with glass. No facade projection, roof height or footprint change. Flat wool roof interiors are changed to the same dye colour concrete (existing edges and all measured/curated landmark chunks retained).
- Protects the earlier landmark exclusion coordinates and every previous entity-bearing terrain chunk. All other non-block metadata and heightmaps independently compared, all existing entity regions preserved, all chunk positions unchanged.
- Reports empty/rejected rooms transparently, including unsupported or narrow spaces. No claim that every real building or room has verified exact furniture. Decorative bedroom furniture is not functional beds.
- Real copied-game-chunk tests on official Mojang Java 1.21.4 server after explicit EULA authorization, followed by full ZIP integrity verification. No mods needed.
- Embedded before/after cutaways are offline visualizations of saved blocks (approximate block shape/colours, roof omitted); no Minecraft client screenshot or FPS test.

The GitHub workflow verifies the exact prior SHA-256, compiles the full-region C++ audit and independent verifier, runs a synthetic fixture, builds the full world, creates previews and clickable sample interiors, tests representative new blocks in the game engine, then publishes the standalone ZIP only if all gates pass.
