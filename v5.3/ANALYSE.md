# Jardins · Haveindgange

[De 43 besøgspunkter](RUNDTUR.md) fordeler sig på 22 af de 50 gadeudsnit fra Ruas. [Oversigten](details.csv) indeholder koordinaterne på selve lågerne og særskilte kommandoer til at stå to blokke foran dem.

## Placering og materialer

De 1.023 mulige midterpunkter på græs overlapper ofte hinanden. [Udvælgelsen](gardens.py) prioriterer større plæner nær glaspartier og højst tre indgange med mindst 16 blokkes indbyrdes afstand i hvert udsnit. Lågen vender mod den kortlagte gade. Algoritmen undgår vejfelter, beskyttede områder og nærliggende døre, hegn, mure og beplantning. Der er ikke opmålt matrikler eller dokumenteret forbindelse hele vejen ud til et fortov.

| Træ | Søjler | Blomster | Indgange |
|---|---|---|---:|
| Gran | Mursten | Margueritter | 18 |
| Mørk eg | Sandsten | Valmuer | 14 |
| Akacie | Hvid beton | Kornblomster | 11 |

De 15 brede indgange har et hegnsfag på hver side af lågen. De 28 smalle indgange har søjler direkte ved lågen. Der er i alt 86 hækblokke og 116 blomster. Der er ingen lukkede indhegninger. Udformningen er et skøn ud fra det gemte terræn.

## Kontrol

[Bygningen](https://github.com/MRed1987/Aracaju/actions/runs/52960798935) læste blokke fra v5.2.0 med verificeret SHA-256 og genbrugte geografiske markeringer fra den tidligere kortlægning. Alle 447 nye blokke erstatter luft. I de 48 berørte chunks blev 5.262.913 øvrige blokke bevaret. Ingen entity-regioner blev ændret.

[Kontrolscriptet](check53.py) sammenholder ændringerne med testpunkter fra v5.0, v5.1 og v5.2. For hver låge kontrolleres retning, åben tilstand og 14 luftblokke langs en passage på fem felter inklusive selve lågen. [Rundturen](tour53.py) kræver, at alle 1.049 forventede kontroller matcher serverrapporten og at ZIP-filens CRC-kontrol er bestået.

De seks [før- og efterillustrationer](https://github.com/MRed1987/Aracaju/releases/tag/v5.3.0) viser også blomster, hegn og åbne låger som hele blokke. Brug plantegningen i rundturen til at se åbningen. Klientens grafik, manuel betjening og ydelse er ikke testet.

Kortdata © [OpenStreetMap-bidragydere](https://www.openstreetmap.org/copyright), ODbL 1.0.
