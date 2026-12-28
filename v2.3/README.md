# Mercado Municipal Antônio Franco — v2.3

The historic market in the complete Aracaju 1:1 Minecraft Java 1.21.4 save, rebuilt on its existing mapped position and 54 × 53 m voxel footprint. All earlier landmarks and other markets remain intact. This is a photo-referenced model, not a measured architectural survey.

## Reconstruction
- Smooth tapered rust-red bell/clock tower, four disc clock faces, hour and minute markers, arched portico, pale cornices, circular ornaments and pyramidal cap. Approximate 29 m height.
- Ochre exterior, brick-red plinths, arched gateways, commercial storefronts, roof terrace with decorative lattice balustrades, striped pitched metal roof, skylight strips, terracotta courtyard awnings, roof trusses, fixtures and walkable courtyard.
- 32 deliberately varied craft/food stalls: hanging hammocks, woven-basket forms, folded textiles, pottery, souvenirs and spice displays. Caçarola-inspired terrace dining, Portuguese signage, seasonal pennants.
- 11,167 new block-display details and 49 text displays (11,216 verified unique IDs). 976 original v2.2 market displays retired, 14,741 block editing operations, 16 terrain chunks and 16 entity chunks changed. Details use distance culling to reduce rendering overhead. Client performance is not measured.
- Four additional tour destinations, 31 total, including the updated courtyard, entrance, artisan aisle, terrace and panorama.

## Validation
Base ZIP verified SHA-256 `ca2f98ce74d67fdf5f9456051453e75a2093206464aaee246752d3c5ad7940c2`. Original region existence and original 12-bit heightmaps retained; all block columns outside the market footprint checked, all nonmarket entities within the affected region preserved, 2,016 untouched chunks in the two affected region files verified byte-for-byte, walkable cross-aisles and five arrival coordinates checked. See [antonio_validation.json](antonio_validation.json).

## Reference sources
- [OpenStreetMap market footprint](https://www.openstreetmap.org/way/193467602), © OpenStreetMap contributors (ODbL).
- [Prefeitura de Aracaju — historic market and clock tower photos](https://www.aracaju.se.gov.br/noticias/87635/prefeitura_reabre_os_mercados_antonio_franco_e_thales_ferraz_nesta_quarta%2C_19.html).
- [Prefeitura de Aracaju — centenary craft market documentation](https://www.aracaju.se.gov.br/noticias/115249/de_vitrine_da_modernidade_a_guardiao_da_memoria_mercado_antonio_franco_celebra_100_anos.html).
- [Prefeitura de Aracaju — family stall businesses](https://www.aracaju.se.gov.br/noticias/115158/entre_boxes_e_geracoes_negocios_em_familia_mantem_viva_historia_centenaria_do_mercado_antonio_franco.html).
- 2024 aerial and street façade photos from Pulsar Imagens. Reference photos were used for architecture and material studies, not redistributed.

The exact stall placement, contents, terrace furniture, dimensions above ground, cart signage, clock-hand position and seasonal decoration are artistic interpretations. Preview files are independently rendered from saved block/entity data, not game screenshots. The Minecraft client was not run; dense displays may impact FPS.

## Reproducible build
Requires Python with NumPy and SciPy, Blender for previews. In a separate directory, save the original exact v2.2 full ZIP as `base.zip`, verify the SHA-256 above, extract into `package/`, and extract the original save's `resources.zip` into `textures/`. Run `python antonio.py`, followed by `python finish.py`, then `python export.py` and `blender -b -P render.py -- antonio aerial` (other cuts: craft, craft_detail, courtyard). Never run the builder twice on the same extracted save. These scripts are not necessary for playing the packaged release.