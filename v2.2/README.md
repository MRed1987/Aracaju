# Aracaju Ultimate Mercados — v2.2

An incremental, reference-based reconstruction of the central markets on the complete v2.1 geographic world. Java Edition 1.21.4; the attached complete release ZIP is the recommended download. No mods or previous versions required.

## New details

- Mercado Antônio Franco: retained the square market and central courtyard; rebuilt the ochre tapered clock tower, four clock faces, arch trim, pottery and textile stalls.
- Mercado Thales Ferraz: retained the curved mapped roof footprint (2,294 m²); rebuilt arcaded market shell, pale roof and furnished courtyard.
- Passarela das Flores: covered walkway, florists, colorful bouquets, blue awnings, lighting and signage.
- Mercado Maria Virgínia Leite Franco (formerly Albano Franco): retained the 11,397 m² mapped roof footprint; three barrel-vault bays, skylights, exposed trusses, 138 hanging light fixtures, permanent counters and produce/seafood/spice stalls.

191 new stalls, 5,797 new block-display details and 16 text displays; 5 new tour destinations (27 total). Verified 5,813 distinct new entity UUIDs, 112 modified terrain chunks, 84 modified entity chunks, and 1,463 unchanged region/entity files by CRC and size. All original 1,391,718 terrain chunk positions remain present.

## Coordinates (Minecraft X, Z)

- Antônio Franco: 5967, -11632
- Thales Ferraz: 5967, -11732
- Passarela das Flores: 5967, -11678
- Maria Virgínia Leite Franco: 5960, -11920

## References and limits

Geodata © OpenStreetMap contributors (ODbL), [market building way 193467602](https://www.openstreetmap.org/way/193467602) and [market building way 93088264](https://www.openstreetmap.org/way/93088264). Actual existing market footprint used for Thales Ferraz. [Prefeitura de Aracaju historic market photos](https://www.aracaju.se.gov.br/noticias/87635/prefeitura_reabre_os_mercados_antonio_franco_e_thales_ferraz_nesta_quarta%2C_19.html); [Passarela das Flores](https://www.aracaju.se.gov.br/noticias/93003/dia_de_finados_gera_boas_expectativas_para_comerciantes_da_passarela_das_flores.html); [Mercado Antônio Franco visitor guide](https://guia.melhoresdestinos.com.br/mercado-antonio-franco-em-aracaju.html); [Mercado Maria Virgínia Leite Franco guide](https://guia.melhoresdestinos.com.br/mercado-maria-virginia-leite-franco-em-aracaju.html). Photos used as architecture and material references, not embedded. Interior stall plans, stock, colours and precise façade details are artistically interpreted, not surveyed. Rendered previews are offline visualizations of saved blocks/entities, not screenshots. Game client not tested. Dense block displays can affect FPS.

## Source and validation

The scripts document the saved-world editing workflow; they are not needed to play. They require Python, NumPy, SciPy, Pillow (preview map) and Blender for offline renders. For a test build, work on a fresh extracted copy of the exact v2.1 release, named `package/`, keep the original ZIP and extract pristine copies of the four changed region/entity files under `original/`. Run `inspect_map.py` before editing, then `markets.py`, `repair.py`, `market_polish.py`, `thales_polish.py`, `repair.py`, `verify.py`. Never rerun the builders against an already upgraded save. The release also includes updated level name, tour commands, documentation, and previews. See [market_validation.json](market_validation.json).
