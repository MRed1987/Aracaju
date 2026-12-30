# Espaços · Sådan blev rummene fundet

[De 100 udvalgte felter](../v4.8/supplement.csv) ligger uden for de kendte bygningsmidter i v4.7. De omfatter hver 128 × 128 blokke. [Udtrækket](https://github.com/MRed1987/Aracaju/actions/runs/52751727126) læser yderligere 32 blokke på hver side og højderne −1600 til −1511 fra v4.8. Kun døre i feltets kerne tæller. Kortdata bruges til at udelukke områder med kendte bygninger.

I 71 felter fandt vi 152 rum med 14.901 gulvpositioner. 139 rum krydser mindst én chunkgrænse. En kontrol mod alle udtrækkene fandt ingen overlappende gulvpositioner mellem de valgte rum i samme højde.

## Hvad tæller som et rum?

Analysen starter ved en to blokke høj trædør. Den søger en åben plads uden overdækning udenfor og et afgrænset område med to blokkes frihøjde indenfor. Hver gulvposition kræver støtte og registreret byggemateriale over sig. Vinduer, vægge og mulige møbler kontrolleres langs kanten. Kendte ruter, beskyttede chunks og nærliggende gemte objekter indgår i udelukkelsen.

En bygning kan rumme flere rum. Den geometriske kontrol kan ikke fastslå anvendelse, antal etager eller hele bygningens omrids. En overdækning kan være et etagedæk. Møblerne er fortolkninger.

| Resultat pr. undersøgt dør | Antal |
|---|---:|
| Indrettet rum | 152 |
| Tegn på eksisterende inventar eller detaljer langs kanten | 1.067 |
| Adgang udefra ikke bekræftet | 913 |
| Intet egnet lukket område | 805 |
| Dør i udelukket område | 605 |
| Rum overlapper beskyttet område | 248 |
| Usikkert underlag ved døren | 125 |
| Ufuldstændig gulvstøtte eller overdækning | 112 |
| Vægge eller glas ikke bekræftet | 85 |
| Flere døre langs kanten | 10 |
| **I alt** | **4.122** |

## Efterkontrol

- [Bygning og test](https://github.com/MRed1987/Aracaju/actions/runs/52752210988) sammenligner indlæste blokke med udtrækket og tillader kun placering i luft. Hver gruppe kræver fortsat sammenhængende gangareal til døren. Ingen filer med gemte objekter blev ændret.
- 1.441 placeringer, 414 adgangspunkter og 152 døre indgår i servertesten. Den tester bloktyper på kopier af berørte chunks. Klientens grafik, billedhastighed og selve teleportkommandoerne er ikke afprøvet.
- [Geometritest](test_geometry.py) dækker et rum over fire chunks og syv afvisninger. [Sammenligningen](check_survey.py) genberegner rum, gulvareal og overlap fra udtrækket. Kør fra projektets rod med Python, NumPy og SciPy.

```sh
python v4.9/test_geometry.py
python v4.9/check_survey.py survey final49/residential_validation.json
python v4.9/tour.py final49
```

Brug survey til det udpakkede v49-inspection og final49 til v49-residential-validation. Når de midlertidige filer udløber, kan udtrækket gendannes med survey.py og v4.8-arkivet. Rapporter findes også på [udgivelsessiden](https://github.com/MRed1987/Aracaju/releases/tag/v4.9.0).
