# Undersøgelse af tæt bebyggelse og områder uden for bygningsregisteret

## Hvor mange objekter bør vi fjerne?

Ingen alene på baggrund af optællingen. [De 63 undersøgte chunks](density.json) indeholder 23.476 gemte objekter. Antallet i hver filpost stemmer med optællingen fra positionerne i v4.7. En visningsenhed kan være et enkelt stolben eller et stykke af en facade. Sletning efter antal kan derfor beskadige bygninger.

| Chunk (X, Z) | Antal | Fund i verdensfilen |
|---|---:|---|
| 271, −502 | 1.664 | Ícone. 996 visningsenheder med mærket icone_fictional_interiors og 668 med icone_fictional_detail. |
| 372, −727 | 1.385 | Mercado Antônio Franco. 1.378 blokvisninger, 2 tekstvisninger og 5 landsbyboere. |
| 269, −502 | 1.368 | Ícone. 1.224 interiørdele og 144 øvrige detaljer. |

Registreringen viser op til fire hyppige mærker og fem materialer pr. chunk. Mærker kan overlappe. Kameraets retning, afstand og synlighed skal med i en måling på klienten, før en ændring kan begrundes med billedhastighed. Der er ikke fjernet nogen objekter.

## Hvor skal næste gennemgang starte?

Første felt går fra X 2560 til 2687 og fra Z −11008 til −10881. Her findes 12 chunks, som opfylder søgekriterierne. Begynd ved chunk 160, −686. Koordinaterne beskriver terrænet og må ikke bruges direkte til teleportation.

[De 100 højest prioriterede felter](supplement.csv) er beregnet af [extend.py](extend.py) med de to CSV-filer fra v4.7. Kør fra projektets rod med kommandoen `python v4.8/extend.py out`, hvor out indeholder buildings.csv og chunks.csv fra [analysen](../v4.7/README.md).

1. Frasortér chunks med en registreret bygningsmidte i samme chunk eller i op til fire chunks afstand i begge akser.
2. Kræv dør og glas i samme chunk. Frasortér registrerede senge, stiger, tæpper, udvalgt inventar, gemte objekter, rutepunkter og tidligere beskyttede chunks.
3. Gruppér de 12.923 fund i 5.024 felter på hver 128 × 128 blokke. Sortér efter antal fund og derefter koordinater.

En dør og en rude kan tilhøre to forskellige bygninger. Afgræns bygningen fra den faktiske dør, kontrollér vægge, gulv og tag på begge sider af chunkgrænser, og kontrollér andre møbler samt adgangsveje inden en eventuel ændring. Der er ikke lavet automatiske ændringer i disse felter.

Kilder er den gemte v4.6-verden og det medfølgende kortgrundlag © [OpenStreetMap-bidragydere](https://www.openstreetmap.org/copyright), ODbL 1.0.
