# Aracaju 1:1 — Living City v3.1.0

A standalone Minecraft Java Edition **1.21.4** save, based on the verified v3.0.0 world. No mods, plugins or external server needed. All original terrain files, buildings, interiors, landmarks and the embedded resource pack are preserved.

## What's new

- Additional scripted cars, buses and/or carts on geographically sourced street circuits, subject to actual saved-world surface checks and existing-route separation. OSM directed road topology determines the source circuits; smoothed route geometry is accepted only when the complete vehicle-footprint sweep is on supported clear road blocks. Entirely new routes are considered before local density increases. Actual installed counts are reported below by the release build.
- Buses on matched circuits wait at the nearest checked frame to a mapped bus-stop node (within 15 m) for approximately six seconds; a compact sign is added only where the mapped location has checked clearance, and displays EMBARQUE while a bus is waiting.
- Additional scripted walking routes on clear supported pavement adjacent to the accepted road circuits, where space permits. Original animated models from the bundled resource pack are reused.
- New menu `/trigger live_menu` with route destinations and pause/resume controls, accessible from `/function aracaju:tour`. Existing vehicle, coastal, and festival systems remain. New actors advance only through loaded chunks; there is no force-loading in the shipping world.

Install by extracting the complete release ZIP and moving `saves/Aracaju Ultimate` into your Java 1.21.4 saves directory. Back up or rename any older world first, and keep the bundled Arnis extended-height datapack and resource pack.

## Evidence and limits

Source: © OpenStreetMap contributors, ODbL 1.0, see `osm_streets.json`. Street geometry and one-way tags are used to choose closed simulation circuits, but these are not an official municipal bus route, schedule, traffic survey or traffic physics engine. The actors are scripted moving item displays with checked footprints, not physically drivable vehicles. Existing routes and assets are retained. The official private 1.21.4 server tests representative actual changed chunks, movement, bus dwell if applicable, and pause/resume. Client graphics and FPS are not tested. Maps are offline plots of source roads and accepted saved-world paths, not gameplay screenshots.

The build validates the previous release SHA-256, preserves every existing terrain region member and prior entity records, and publishes only after the standalone archive CRC and release upload checks succeed.
