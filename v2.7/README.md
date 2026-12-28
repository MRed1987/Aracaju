# Aracaju 1:1 — Coast & São João Edition v2.7.0

A standalone, no-mod Minecraft Java Edition **1.21.4** extension to the published checksum-verified v2.6 city. All prior terrain, buildings, interiors, landmarks, 53 vehicles, city-life traffic systems and native market merchants remain. The build downloads and checks the exact v2.6 archive, copies only needed regions for inspection, and creates a new archive; it never edits the earlier release.

## New edition

- Coastal beach groups, original striped umbrellas, loungers, towels, coolers and seated visitors; additional moving beach pedestrians.
- Operational scripted cyclists, sailboats and small motorboats. All routes are closed and constrained to validated flat paved/sand/water surfaces with swept-footprint checks and separation from older movement circuits. No boats are placed on land.
- Guests on original public dining chair cushions at Aruanã and Pitú (only if actual cushions and clearance can be verified). Periodic two-pose drinking animation, not an actual NPC restaurant reservation system.
- Simulated São João squares near the waterfront/central public-looking open spaces: stalls, animated dancers, straw hats, stage, bandeirinhas, lamps and vanilla trading villagers with emerald offers. The lamps install true vanilla invisible light blocks only in verified empty air while the site is loaded.
- /trigger coast_menu for destinations and pause/resume controls, also available via the previous /function aracaju:tour. All animated entities only advance when their next chunk is loaded; no server or mod is needed to play.
- All scenery, route positions and seasonal event layouts are interpretive additions to existing terrain, *not* an actual survey of official bicycle lanes, business clientele, boat routes or event layout. Moving figures are scripted item-display models, not physical vehicles; merchants are actual stationary vanilla villagers. No music, external sound asset or copyrighted recording is included.

## Reproducible build and quality gates

    python -m pip install numpy scipy pillow
    python v2.7/test_planner.py
    python v2.7/build.py --base Aracaju_Ultimate_City_Life_v2.6.zip --work build-v27
    ACCEPT_MOJANG_EULA=1 python v2.7/test_server.py --base Aracaju_Ultimate_City_Life_v2.6.zip --work build-v27 --jar server-1.21.4.jar
    python v2.7/build.py --base Aracaju_Ultimate_City_Life_v2.6.zip --work build-v27 --package

The EULA opt-in is for the isolated private official server test only; do not run the test without accepting Mojang's EULA. The test uses copied real chunks, binds to 127.0.0.1 and never modifies the shipping world. The final package is released only after representative game-server motion, model, trade, lighting (if safe positions) and pause checks, full archive CRC checks and preservation of old terrain region files. Client graphics, FPS, physical boarding, actual trading UI, and other client interactions are not tested. See the release reports for actual placed counts, skipped locations and measurements.

The preview maps show checked block-surface classifications and placed routes. The model sheet is an offline render of the actual new custom resource-pack cuboids; neither is a Minecraft screenshot.

© OpenStreetMap contributors (ODbL); original world generated with Arnis 3.6.0. Original custom models and textures. Unofficial Minecraft fan project, not affiliated with Mojang/Microsoft.
