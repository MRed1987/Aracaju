import json
from pathlib import Path
s=json.loads(Path('compact_inventory_validation.json').read_text());p=json.loads(Path('release_validation.json').read_text());t=json.loads(Path('server_test_results.json').read_text());assert t['success'] and p['archive_crc_passed']
r=s['scan'];b=s['placements']
Path('release-notes.md').write_text(f"""## Complete standalone world • Minecraft Java Edition 1.21.4
Download the full {p['bytes']/1e9:.2f} GB world ZIP below, **not** the source-code archives. No mods, previous version or patch required. Extract and move `saves/Aracaju Ultimate` into your saves folder. Back up any prior edition.

A compact-room follow-up to the verified citywide v2.8 renewal: all 379,406 new furniture blocks, 76,605 accents, 31,915 lamps, facade/roof changes, landmarks, transport and all previous content remain.

- Rescanned {r['regions']:,} regions that contained previously unresolved accepted floor areas. Detected {r['empty']:,} areas without recognized inventory; **{r['shelves']:,} additional areas** received compact inventory: {b.get('wall',0):,} wall shelves and {b.get('cabinet',0):,} slim cabinets ({s['display_entities']:,} original vanilla block-display components).
- Independent actual block-state and clearance checks confirmed each display is confined to a suitable indoor cell, against an existing wall. All previous entity chunks preserved. All 1,432 original terrain region entries unchanged from v2.8.
- {r['unresolved']:,} of the newly detected empty areas still lacked a suitable verified position. This repeat scan is not a one-to-one room census and its denominator may differ from v2.8. Uncertain/open/very small/protected spaces remain deliberately unresolved.
- Official Minecraft Java 1.21.4 server confirmed a representative actual shelf/cabinet display block-state, scale, tags and unobstructed headroom. Full ZIP CRC validation passed. SHA-256: `{p['sha256']}`.

Compact inventory comprises small decorative, non-colliding block displays, not functional storage containers. The layouts and inferred facades are procedural interpretations, not a measured survey. Actual client graphics and FPS remain untested. The image is an offline model illustration from the actual display dimensions. No claim that every room in all real buildings is exactly reproduced or furnished.

[Technical source](https://github.com/MRed1987/Aracaju/tree/main/v2.8.1). © OpenStreetMap contributors; original world generated with Arnis 3.6.0. Unofficial Minecraft fan project.
""")
