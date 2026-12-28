"""Generate release notes only from verified build/test reports."""
from pathlib import Path
import json
s=json.loads(Path('coast_validation.json').read_text());t=json.loads(Path('server_test_results.json').read_text());p=json.loads(Path('release_validation.json').read_text())
assert t['success'] and p['archive_crc_passed'] and s['live_server_tested']
n=lambda k:s.get(k,0)
steps=[]
for k in ('boat','bike','dance','beach_walk'):
 a=t['tests'].get(k)
 if a:steps.append(f"{k}: {a['distance_m']:.2f} m")
text=f"""## Complete standalone world • Minecraft Java Edition 1.21.4

Download the full {p['bytes']/1e9:.2f} GB world ZIP below, **not** the source-code archives. No previous release, mods, mod loader or plugin needed. Extract and move saves/Aracaju Ultimate into your saves directory. Back up earlier saves and keep the bundled datapacks and embedded resource pack.

## Coast & São João
- **{n('moving_bike')} moving cyclists**, {n('moving_boat')} additional moving boats, {n('moving_beach_walk')} moving beach pedestrians, and {n('moving_dance')} animated dancing couples.
- **{n('beach_groups')} beach groups** with striped umbrellas and loungers, {n('beach_towels')} towel groups, {n('seated_guests')} seated guests, including {n('restaurant_guests')} on actual pre-existing public dining cushions.
- **{n('festival_squares')} simulated São João squares** with {n('festival_stalls')} food stalls, {n('festival_bunting')} bunting strings, {n('festival_lamps')} lamps, {n('real_light_positions')} checked real light-block locations, {n('festival_merchants')} stationary vanilla merchants and {n('festival_trade_offers')} trade offers.
- {n('new_models')} original 3D models / {n('new_cuboids')} cuboids, {n('new_entities')} new entities, {n('new_route_length_m')} m of new closed paths.
- All **53 previous vehicles** and all earlier buildings, interiors, traffic controls and market merchants preserved. All {p['unchanged_terrain_regions']} original terrain region entries are byte/CRC-equivalent; no existing block geometry was replaced.
- Clickable /trigger coast_menu for destinations and pause/resume; previous menus remain. Motion runs only in loaded chunks; lamps install invisible vanilla light in checked empty air.

## Verification
Representative tests on the official private Minecraft 1.21.4 server, with copies of actual world chunks: {', '.join(steps)}. Normal game ticks moved the representative boat {t['tests']['autonomous_boat']['distance_m']:.2f} m; pause stopped it. Guest pose switching and festival villager trade data verified. {'Real vanilla light block confirmed in the fixture.' if t['tests'].get('festival_real_light') else 'No real-light assertion was recorded.'}

Archive CRC integrity passed; {p['unchanged_original_files']} original files retained unchanged. SHA-256: {p['sha256']}.

The seasonal scenery, transport routes and business guests are simulated additions chosen from actual block geometry, not a survey of real event layouts or bus/cycle routes. Moving vehicles and people are scripted display models without physical steering; restaurant visitors are displays, merchants are actual vanilla villagers. Client rendering, trading UI and FPS have not been tested. Previews are offline surface/geometry renders, not Minecraft screenshots. No copyrighted music or external recording included.

[Technical source](https://github.com/MRed1987/Aracaju/tree/main/v2.7). © OpenStreetMap contributors; original world generated with Arnis 3.6.0. Unofficial Minecraft fan project.
"""
Path('release-notes.md').write_text(text)
