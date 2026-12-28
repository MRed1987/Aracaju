from pathlib import Path
import json
s=json.loads(Path('overlay/renewal_validation.json').read_text());b=s['build'];v=s['independent_verification'];t=json.loads(Path('server_test_results.json').read_text());p=json.loads(Path('release_validation.json').read_text())
assert t['success'] and p['archive_crc_passed']
n=lambda k:f'{b[k]:,}'
text=f"""## Complete standalone world • Minecraft Java Edition 1.21.4
Download the full {p['bytes']/1e9:.2f} GB world ZIP below, **not** the source-code archives. No mods, previous version or patch required. Extract and move `saves/Aracaju Ultimate` into your saves folder. Backup any prior edition.

## Citywide architectural and interior renewal
- Audited every **{s['world_chunks']:,} original terrain chunk in {s['world_regions']:,} region files**, including {n('protected')} deliberately protected chunks. The scan detected {n('areas')} enclosed floor areas; these are not unique buildings or surveyed rooms.
- **{n('furniture')} new furniture blocks**, {n('accents')} decorative accents and {n('lights')} new invisible lights. Six procedural room themes: living, kitchens, decorative bedrooms, offices, shops and small washrooms. Existing furniture was included in room detection and saved.
- {n('newly_enhanced')} floor areas received additional furniture. {n('empty_before')} detected areas had no recognized furniture initially; {b['empty_before']-b['empty_after']:,} received new furniture. {n('empty_after')} detected areas still lack recognized furniture because the safe placement and circulation tests could not find a suitable site. {n('rejected')} other uncertain candidate areas were skipped.
- **{n('windows')} inferred facade glazing blocks** in eligible unglazed generic wall runs and {n('roofs')} same-dye-colour wool-to-concrete flat roof replacements. No footprint, roof height or existing measured facade was moved; changes are visually plausible interpretations, not a citywide facade survey.
- {n('changed_chunks')} changed chunks in {n('changed_regions')} regions. Independent NBT/block-state comparison verified all new blocks, unchanged chunk membership, unchanged metadata/heightmaps and zero changed protected chunks. All {p['unchanged_entity_regions']} existing entity region files were preserved.
- {len(s['visits'])} new clickable example interiors in /function aracaju:tour; earlier landmark interiors, traffic, market, coast and festival entities and datapacks preserved.

## Real game validation
Verified {len(t['tests'])} representative new block types/locations and a tour arrival's headroom in copied real chunks on a private official Minecraft Java 1.21.4 server. Existing coast and traffic packs loaded. The full ZIP passed CRC integrity validation. SHA-256: `{p['sha256']}`.

**Important:** this is a citywide geometry audit and procedural refurbishment, not a measured interior/facade survey. Some small, open, inaccessible, protected or ambiguous spaces are intentionally unchanged; not every real building or room has verified furniture. Bedrooms and other motifs are decorative interpretations. Client visuals/FPS have not been tested; previews are offline renders of the actual block states, not game screenshots.

[Technical source](https://github.com/MRed1987/Aracaju/tree/main/v2.8). © OpenStreetMap contributors; original world generated with Arnis 3.6.0. Unofficial Minecraft fan project.
"""
Path('release-notes.md').write_text(text)
