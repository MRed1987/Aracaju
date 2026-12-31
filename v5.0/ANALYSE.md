# Ruas · Udvendige ændringer

[Udgivelse og fem facadediagrammer](https://github.com/MRed1987/Aracaju/releases/tag/v5.0.0) · [34 besøgspunkter](RUNDTUR.md) · [50 gadeudsnit](streets.csv)

## Omfang

I 34 udsnit har 157 murstykker fået ændret materiale. I 27 udsnit er der plantet 704 blomster i 176 korte rækker. 15 udsnit har begge typer ændringer. Rua Cristóvão de Barros, Rua Nicolau Pungitori, Rua Vereador João Menezes Oliveira og Rua Bosco Seabra blev bevaret som i v4.9.

De 50 felter er adskilte udsnit på 192 × 192 blokke omkring navngivne vejstykker med korttypen residential og en længde over 140 meter. Ét vejstykke repræsenterer ikke nødvendigvis hele gaden. Udvælgelsen er reproducerbar og dækker et udsnit af byen. Den kan ikke bruges til en færdiggørelsesprocent.

## Metode

- Hent [gadeudtrækket](https://github.com/MRed1987/Aracaju/actions/runs/52880111194) fra v4.9 med kontrolleret SHA-256. Kendte bygningsaftryk, de tidligere beskyttede chunks og områder ved ruter og gemte objekter holdes udenfor. Afstanden til kortlagte vejmidter afhænger af vejtypen. Afstandene er skøn.
- Find lige murstykker på 3–20 blokke med åben luft mod gaden og vindue eller dør tæt ved i samme plan. Skift kun almindelige murmaterialer med mur over. Bevar højde, glas og døre. Flere murstykker kan tilhøre samme bygning.
- Find fritliggende jord eller græs i nærheden af bygninger. Hold afstand til døre, træer og eksisterende blomster. Placér 3–5 lave blomster på samme niveau uden at erstatte andre blokke.
- Kontroller hver placering mod de oprindelige data. Farverne og bedene er designvalg. Diagrammerne viser den pågældende væg i ét plan og udelader genstande foran væggen. Der er ikke foretaget fotomatch eller klienttest.

## Kontrol

[GitHub-kørslen](https://github.com/MRed1987/Aracaju/actions/runs/52880539894) sammenligner alle ændrede chunks med planen. 2.209 blokke er ændret, og 33.597.279 øvrige positioner i de kontrollerede sektioner er uændrede. Ingen regionsfiler med gemte objekter er ændret. Kontrollen på serveren omfatter blokkene og 68 luftpositioner ved rundturens 34 stop.

Efterkontrollen kan gentages fra projektets rod. Udpak v50-inspection i streets og v50-residential-validation i final50. Efter udløb kan streets genskabes med streets.py og v4.9-arkivet. Rapporter findes også på udgivelsessiden.

```sh
python v5.0/control.py streets final50/residential_validation.json
python v5.0/tour.py final50
```

Kortgrundlag © [OpenStreetMap-bidragydere](https://www.openstreetmap.org/copyright), ODbL 1.0.
