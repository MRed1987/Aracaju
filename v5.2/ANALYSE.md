# Pátios · Indgange og indkørsler

I [rundturen](RUNDTUR.md) kan du besøge alle 50 ændringer. [Oversigten](details.csv) knytter hvert sted til et kortobjekt og en blok i verdenen.

## Udvælgelse

Vi undersøgte [50 gadeudsnit fra Coberturas](https://github.com/MRed1987/Aracaju/actions/runs/52917378463). I 30 af dem var der plads til 23 træer på græs og ny belægning ved 24 eksisterende døre. To indgange fik også tag og én fik en ny ramme. Fliserne følger terrænets højde.

I en [særskilt gennemgang](https://github.com/MRed1987/Aracaju/actions/runs/52917949069) undersøgte vi 134 korte indkørsler. Tre fik en åben carport på 5 × 5 blokke. For hver carport kontrollerede vi, at en passage på tre blokke i bredden, tre i højden og seks i længden var fri, inklusive tilkørslen.

## Kontrol

[Bygning og servertest](https://github.com/MRed1987/Aracaju/actions/runs/52918188054) tog udgangspunkt i den verificerede v5.1.0-fil. I 69 ændrede chunks blev 1.012 blokke ændret og 7.601.164 blokke bevaret. Ingen entity-regioner blev ændret.

- [check52.py](check52.py) sammenholder ændringer med de to terrænudtræk og testpunkterne fra v5.0 og v5.1. 905 blokke udfylder luft, 100 erstatter belægning og syv indgår i dørrammen. Ingen ændringer overlapper tidligere testpunkter eller felter markeret som vej eller beskyttet område.
- [tour52.py](tour52.py) sammenholder alle 1.520 forventede blokprøver med svarene fra Minecraft Java 1.21.4 og kræver en bestået CRC-kontrol af ZIP-filen. For hvert besøgspunkt kontrolleres luft ved fødder og hoved.

## Begrænsninger

Gadenavne og indkørsler følger kortdata fra © [OpenStreetMap-bidragydere](https://www.openstreetmap.org/copyright), ODbL 1.0. Træer, belægning og overdækninger er tilpasset spillets geometri. Placering og udseende er ikke bekræftet på de enkelte ejendomme. De otte [før- og efterbilleder](https://github.com/MRed1987/Aracaju/releases/tag/v5.2.0) er forenklede projektioner af gemte blokke. Grafik, ydelse og teleportering er ikke afprøvet i klienten.
