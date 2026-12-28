# Aracaju 1:1 — Living Traffic Edition v2.5.0

A complete standalone Minecraft Java Edition **1.21.4** save. No mods, mod loader or plugin; the world automatically enables its bundled vanilla datapacks and embedded resource pack. Do not remove the extended-height Arnis datapack.

## New in this edition

- 53 moving voxel vehicles: 15 buses, 28 cars, 8 horse-drawn carts and 2 boats.
- 26 closed circuits across 14 districts; 6,573.8 m of mapped routes, 8,409 animation keyframes (4 ticks per update).
- Swept-footprint route checks at 26,291 sample points, using actual world pavement and water surfaces. Buses and carts pause for approximately 3.2 seconds per circuit; cart legs alternate between two models.
- Four AI villagers with professions in the public Mercado Antônio Franco area.
- Ten original 3D item-display models with 424 cuboids; in-world resources.zip contains all models and textures. Cars use four liveries.
- All existing terrain region entries preserved byte-for-byte, with additions to entity regions only. All previous buildings, landmarks and interiors are retained. The Arnis pack metadata is corrected for the specific 1.21.4 format.

## Install / play

Unzip the release archive. Copy **saves/Aracaju Ultimate** into your Minecraft Java 1.21.4 `saves` directory. Back up or rename any older world of the same name first. On Windows use `%APPDATA%\.minecraft\saves`. Start Java Edition 1.21.4 and open the save in Singleplayer. Accept the embedded world resource pack when prompted. Use render distance 8–12 and simulation distance 6–8 chunks initially. The city is very large; be patient during first loading.

Vehicles run automatically in loaded simulation chunks. Try the bus near Ícone, car near Aruanã, cart at Mercado Antônio Franco or boat at Ilha dos Namorados. The city navigation menu is `/function aracaju:tour`. The no-cheat trigger `/trigger traffic_menu` opens the traffic controls. Move within 5 m of a vehicle and use `/trigger traffic_board` to attempt to mount, `/trigger traffic_leave` to dismount. Admin commands `/function traffic:pause` and `/function traffic:resume` pause / resume traffic.

## Evidence and limits

A local official Mojang Minecraft Java 1.21.4 server opened copied real world chunks and all four datapacks. Tests measured movement of the Ícone bus (21.80 m), Aruanã car (10.37 m), Mercado cart (11.31 m), and Ilha boat (16.09 m) over the server's test run. The server persisted their custom item-model components and 4-tick display interpolation. See `server_test_results.json` and `traffic_validation.json`. The server test was representative, not a simultaneous in-client test of all 53 vehicles. The original city contains legacy display decoding warnings during some chunk loads and the local environment could not contact Mojang's account services. No client graphics, passenger mounting or client FPS test was conducted. The model preview is an offline render, not a Minecraft screenshot.

The vehicles are moving **item-display models**, not real physics vehicles; routing is deterministic, they do not have uncontrolled AI steering, and there is no claimed complete simulation of the actual public bus network. The routes have not been independently measured against municipal transit schedules. They simulate scripted travel, stops, turns and local separation. Routes lacking suitable pavement were not added. The village citizens use Minecraft's own AI rather than scripted animation. Each region is activated by normal chunk loading. No force-loading is installed in the shipping world.

Geodata © OpenStreetMap contributors (ODbL), Arnis 3.6.0; see prior release and package README for full base-map attributions. Unofficial fan project, not affiliated with Mojang/Microsoft. The vehicle models and textures are newly created original assets.
