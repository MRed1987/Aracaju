# v4.7 · Tilstand i Aracaju

[Statusregister](STATUS.md) · [Kørsel på GitHub](https://github.com/MRed1987/Aracaju/actions/runs/52747138352) · [Spilbar v4.6](https://github.com/MRed1987/Aracaju/releases/tag/v4.6.0)

Analysen læser det SHA-256-kontrollerede arkiv uden at ændre verdenen. Den dækker alle 1.432 terrænfiler, 1.391.718 chunks og 37.579.152 sektioner med blokdata. 836 filer med gemte objekter er også læst.

## Første prioritet til v4.8

Tjek først boligerne omkring X 1575–1632 og Z 165–236. OSM 848516309, 848516306 og 848516324 ligger tæt og har alle lys, dør og glas. Kontrollér gulve, frihøjde, indretning med trapper og plader samt adgang fra gaden i den faktiske 3D-geometri, før der placeres noget. Spring eksisterende indretning over. Udvid derefter til de øvrige kandidater.

| Resultat | Fortolkning |
|---|---|
| [8.145 bygningsaftryk](results/buildings.csv) | Af 8.261 poster i osm_neighborhoods.json kunne 8.145 måles med unikke OSM-id'er. 116 opfyldte ikke betingelserne for geometri, raster eller terrændækning. Datakilden er et udsnit af byen. |
| 39 af 39 bygninger fra v4.6 | Alle genfundet med sengeblokke. Det bekræfter sammenfald i vandret plan. |
| [18 boliger til eftersyn](results/review.csv) | Kendt boligtype, 40–400 blokkolonner, dør og glas, uden fund af seng, udvalgt inventar eller tæppe. Frasorteret ved overlap med v2.4-beskyttelse, rutechunks, gemte objekter i samme chunk eller v4.6-id'er. Andre typer møbler kan stadig være til stede. |
| [63 tætte chunks](results/dense.csv) | Mindst 100 gemte objekter pr. chunk. Flest i (271, −502) med 1.664, dvs. X 4336–4351 og Z −8032 til −8017. Brug til klienttest. Antal objekter viser ikke billedhastighed. |
| [125.099 gemte objekter](results/summary.json) | 84.378 block displays, 40.562 item displays, 135 text displays, 16 landsbyboere og 8 tropiske fisk. Objekter, der kun opstår under spil, er ikke med. |
| [1.690 chunks med rutepunkter](results/crosscheck.json) | 30.524 trafikpunkter og 6.938 gangpunkter fra projektets ruteudtræk. 398 chunks indeholder også en dør. Det siger intet om faktiske sammenstød eller antal køretøjer. |

## Sådan læses målingerne

Hver blokkolonne tæller højst én gang pr. kategori på tværs af alle højder. Dør og glas kan sidde i forskellige etager eller i overlappende geometri. Inventar (fixture) omfatter tønde, ovn, bogreol, kiste og arbejdsbord. Foliage tæller løv, småtræer og mangroverødder. Light tæller lysblokke, lanterner og sølanterner. Indretning med specialmodeller kræver separat visuel kontrol.

Koordinater i bygningslisten er afrundede geometriske centre. De er ikke sikre teleportmål. Felterne cx og cz er chunkkoordinater. Tile angiver mindste X og Z i et 256 × 256 blokområde. Der er ikke udført en ny klienttest, kontrol af alle etagers tilgængelighed, sammenligning med fotografier eller komplet kollisionsanalyse.

## Gentag analysen

Kør [workflowet](../.github/workflows/audit-v47.yml) manuelt på GitHub. Det producerer v47-inventory med summary.json, buildings.csv og den fulde chunks.csv, som opbevares i 30 dage pr. kørsel. Pak ud i out og kør følgende fra projektets rod.

```sh
python v4.7/tools/summarize.py out
awk -F, 'NR==1 || $13>=100' out/chunks.csv > out/dense.csv
g++ -O3 -std=c++20 v4.7/scan.cpp -lz -o scan
python v4.7/tests/test_scan.py
```

Den lokale test bruger syntetiske regioner med negative koordinater, 4 og 5 bit pr. blok, ubrugte materialer og flere bloktyper over hinanden. Begge tests bestod.

Geografi og bygningsudtræk © [OpenStreetMap-bidragydere](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Kortgrundlaget følger med v4.6. Se også [projektets kilder](../README.md).
