# Aracaju 1:1 — City Life Edition v2.6.0

A standalone Minecraft Java Edition **1.21.4** world, without mods, plugins or mod loaders. The city preserves all original geography, architecture, interiors and the 53 moving vehicles added in v2.5. The bundled datapack and resource pack contain all new functionality and models.

## New city life

- **9 working traffic signals and 9 zebra crossings** on verified level road surfaces. The signals change red/amber/green, and route vehicles stop on red and amber and continue on green. Pedestrian crossing waits for the red phase, the clearance interval and an empty crossing; it does not start if a vehicle is detected in the crossing. Signal phase is local to each scripted route (not a municipal traffic-controller simulation).
- **8 operating bus stops**, including seven shelters and one compact sign. Buses hold for 30 updates (approximately six seconds, in addition to earlier route dwell), then depart. Signs show EMBARQUE while an arriving bus is waiting, and switch back on departure.
- **37 moving pedestrian displays:** 18 at crossings, 19 along 15 pavement/market promenade routes, 835.8 metres of walking circuits. Original animated person models use five outfits and two gait poses.
- **8 native AI merchant villagers with 24 trade offers** in the Antônio Franco market, in addition to four existing villagers. Buy fruit, bread, fish, ceramic pots, flowers, textiles, spices and vegetables using ordinary Minecraft emeralds.
- 18 new original 3D models with 292 cuboids; 71 new entities. All previous buildings, interiors, 53 moving vehicles, and all 1,432 original terrain region entries are preserved. No new terrain block edits.

## Install

Download the full world ZIP, not the GitHub source-code archives. Extract it and move **saves/Aracaju Ultimate** into your Minecraft Java Edition 1.21.4 saves directory. Back up or rename any previous world with the same folder name. Windows: `%APPDATA%\.minecraft\saves`. Preserve the bundled Arnis extended-height datapack and the embedded resource pack. Start in Singleplayer with 8–12 chunk render distance, 6–8 simulation distance.

Traffic and pedestrians run automatically within loaded chunks. Use **`/trigger city_menu`** for a clickable list of bus stops and signals, **`/trigger traffic_menu`** for traffic and boarding controls, and **`/function aracaju:tour`** for the city landmarks. Admin pause/resume functions also pause/resume the new signal cycles and animated walkers.

## Verified in the official Minecraft 1.21.4 server

The private, local, official 1.21.4 server loaded all four datapacks and real copied Ícone and market chunks. Observed:

- All three signal-model references loaded and changed correctly.
- Bus moved **0 m on red or amber**; moved 2.46 m after green.
- Occupied crossing did not permit a pedestrian crossing. After clearance, a pedestrian moved 1.54 m while the bus stayed behind the stop line.
- Bus stayed at the bus-stop gate throughout its dwell test, advanced after the programmed timer, moved 4.10 m, and the boarding indicator changed both ways.
- An autonomous pedestrian moved 6.217 m during five seconds of normal resumed server ticking.
- A native market villager loaded the intended apple, melon and berry offers.

See `server_test_results.json` and `city_validation.json`. This is a representative test of the actual Minecraft game motor with copied real chunks, not a simultaneous client test of all 71 new entities. The shipping save is independent of test state and has no forced-loading, server settings or EULA file. Legacy render-data and network authentication warnings can occur on the older world or isolated server; no new function load errors were observed. Actual player boarding, trading UI and client-side rendering/FPS remain untested. The visual preview is offline geometry of a representative red-light state, not a client screenshot.

New stop/signal locations and walking routines are **fictional simulation features**, chosen from actual safe pavement geometry; they are not a survey of the real municipal bus stops or traffic network. Moving vehicles and most pedestrians are scripted item-display models without physics/collision; native villagers retain Minecraft AI and trading. Not all city streets contain traffic. The prior 1:1 horizontal geographic coverage remains unchanged.

## Reproduce

Place the extracted v2.4 save under `v24/package`, the v2.5 build overlay under `v25/overlay`, and the v2.5 route/map and NBT helpers at their documented local paths. Run `plan_streets.py`, `plan_walkers.py`, `models.py`, and `build.py` in v26. For the private server fixture, read Mojang's EULA, explicitly opt in, and supply the official 1.21.4 server JAR verified by its SHA-1; no server binary is distributed here. To reproduce the test, run `ACCEPT_MOJANG_EULA=1 python v26/test_server.py`. The user authorized the original local test. Publication uses the standalone overlay ZIP and verifies every original region entry.

Geodata © OpenStreetMap contributors (ODbL), Arnis 3.6.0; see prior releases for full sources and attributions. All new vehicle/street/pedestrian item models and textures are original. Unofficial Minecraft fan project, not affiliated with Mojang/Microsoft.
