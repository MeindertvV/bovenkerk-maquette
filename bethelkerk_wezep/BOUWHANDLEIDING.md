# Bouwhandleiding – Bethelkerk Wezep 1:100

Deze handleiding is automatisch gemaakt uit het model (`python maak_handleiding.py`). Zo klopt ze altijd met de snijbestanden. Een overzicht met foto's en 3D staat in [rapport.html](rapport.html). Hoe het model gemaakt is, lees je in [TECHNISCHE_DOCUMENTATIE.md](TECHNISCHE_DOCUMENTATIE.md).

> Niets van dit pakket is al echt gesneden of gebouwd. Alle controles zijn berekeningen op het model. Snijd daarom eerst de proefstrook.

## Wat heb je nodig
- **2 platen** multiplex (of MDF) van 3 mm, 400 × 300 mm (`snijbestanden/`).
- Wat schuurpapier (korrel 180), een pincet en een winkelhaak. Lijm is niet nodig: alles klemt. Wil je het extra stevig, dan mag het wel.

## 1. Proefstrook snijden (eerst doen!)
Op **plaat 1** staat een strookje met sleuven van 2,7 tot 3,2 mm. Snijd alleen dat, en steek er een stukje van je plaat in. De sleuf die **stevig maar zonder forceren** klemt, is jouw maat. Is dat niet 3.0, zet dan `T` in `gen.py` op die maat en genereer alles opnieuw (`python bouw_alles.py`).

## 2. Lasersnijden
- Open de `.svg` (of `.dxf`) in je lasersoftware. Alles is op ware grootte, in mm.
- **Rood = snijden**, **blauw = graveren**, groen = plaatrand (niet snijden).
- Blauw is: het onderdeelnummer (aan de binnenkant), de **dakpanbanen** op de mansardekap, de letters *Hersteld Hervormde Kerk*, de deuromlijsting en de borstweringen onder de ramen (aan de buitenkant). Onderdelen met gevelgravure liggen daarom gespiegeld op de plaat en hebben geen nummer: zoek ze op in `bestellen/onderdelenkaart.pdf`.
- **Goedkoper, zonder nummers**: de bestanden in `bestellen/` hebben geen nummergravure (de gevelgravure blijft). Gebruik dan de onderdelenkaart en schrijf de nummers met potlood op de binnenkant voordat je de onderdelen uit de plaat haalt.
- Snijd binnencontouren vóór buitencontouren ("cut inner shapes first"). De wangen van de dakkapellen en de banken zijn klein: laat ze in de plaat liggen tot je ze nodig hebt.

## 3. Waarom subassemblages?
Een muur met onderlipjes moet recht **omlaag** de grondplaat in. Zit er ook een zijlipje in een buurmuur, dan moet hij tegelijk **opzij**, en dat kan niet. Daarom zet je de kerkzaal, de aanbouw en de kap eerst "in de hand" in elkaar, zonder grondplaat, en laat je elk geheel daarna recht omlaag op de grondplaat zakken. Een computercontrole (`montage_check.py`) heeft nagerekend dat deze volgorde echt werkt: geen enkel onderdeel hoeft ergens doorheen.

Algemene tips:
- Alles **klemt**: lipjes gaan stevig in de sleuven. Wil je toch lijmen, doe dat dan met een tandenstoker in de sleuven, niet op de zichtvlakken.
- Klemt iets, schuur dan het **lipje** iets bij, niet de sleuf.
- In de plaatjes zijn de nieuwe onderdelen oranje.

## 4. Subassemblages (eerst in de hand)

### Kerkzaal
![Kerkzaal](screenshots/sub_kerkzaal.png)

Begin met **037 zaal zuidwestmuur** (bruin in het plaatje). Daarna, in deze volgorde:

1. 040 zaal zuidoostmuur – vanaf de zuidoostkant aanschuiven
2. 039 zaal noordoostmuur – vanaf de noordwestkant aanschuiven
3. 038 zaal noordwestmuur – vanaf de noordwestkant aanschuiven

### Aanbouw
![Aanbouw](screenshots/sub_aanbouw.png)

Begin met **056 aanbouw zuidoost** (bruin in het plaatje). Daarna, in deze volgorde:

1. 062 aanbouw noordwest 2 – van boven erop zetten
2. 061 aanbouw raamgevel – vanaf de noordoostkant aanschuiven
3. 060 aanbouw noordwest 1 – van boven erop zetten
4. 059 aanbouw entreegevel – vanaf de noordoostkant aanschuiven
5. 058 aanbouw portaalwand – van boven erop zetten
6. 057 aanbouw noordoost – vanaf de noordoostkant aanschuiven
7. 055 aanbouw zuidwest – vanaf de noordwestkant aanschuiven

### Kap
![Kap](screenshots/sub_kap.png)

Begin met **035 dekplaat** (bruin in het plaatje). Daarna, in deze volgorde:

1. 054 kapspant zuidoost – vanaf de zuidwestkant aanschuiven
2. 053 kapspant noordwest – vanaf de zuidwestkant aanschuiven
3. 052 kapspant 2 – vanaf de zuidwestkant aanschuiven
4. 051 kapspant 1 – vanaf de zuidwestkant aanschuiven
5. 050 dakkapel ZW 5 voorkant – vanaf de zuidwestkant aanschuiven
6. 049 dakkapel ZW 4 voorkant – vanaf de zuidwestkant aanschuiven
7. 048 dakkapel ZW 3 voorkant – vanaf de zuidwestkant aanschuiven
8. 047 dakkapel ZW 2 voorkant – vanaf de zuidwestkant aanschuiven
9. 046 dakkapel ZW 1 voorkant – vanaf de zuidwestkant aanschuiven
10. 034 dakkapel ZW 5 wang O – vanaf de noordoostkant aanschuiven
11. 033 dakkapel ZW 5 wang W – vanaf de noordoostkant aanschuiven
12. 024 dakkapel NO 5 wang O – vanaf de noordoostkant aanschuiven
13. 023 dakkapel NO 5 wang W – vanaf de noordoostkant aanschuiven
14. 045 dakkapel NO 5 voorkant – vanaf de noordoostkant aanschuiven
15. 032 dakkapel ZW 4 wang O – vanaf de noordoostkant aanschuiven
16. 031 dakkapel ZW 4 wang W – vanaf de noordoostkant aanschuiven
17. 022 dakkapel NO 4 wang O – vanaf de noordoostkant aanschuiven
18. 021 dakkapel NO 4 wang W – vanaf de noordoostkant aanschuiven
19. 044 dakkapel NO 4 voorkant – vanaf de noordoostkant aanschuiven
20. 030 dakkapel ZW 3 wang O – vanaf de noordoostkant aanschuiven
21. 029 dakkapel ZW 3 wang W – vanaf de noordoostkant aanschuiven
22. 020 dakkapel NO 3 wang O – vanaf de noordoostkant aanschuiven
23. 019 dakkapel NO 3 wang W – vanaf de noordoostkant aanschuiven
24. 043 dakkapel NO 3 voorkant – vanaf de noordoostkant aanschuiven
25. 028 dakkapel ZW 2 wang O – vanaf de noordoostkant aanschuiven
26. 027 dakkapel ZW 2 wang W – vanaf de noordoostkant aanschuiven
27. 018 dakkapel NO 2 wang O – vanaf de noordoostkant aanschuiven
28. 017 dakkapel NO 2 wang W – vanaf de noordoostkant aanschuiven
29. 042 dakkapel NO 2 voorkant – vanaf de noordoostkant aanschuiven
30. 026 dakkapel ZW 1 wang O – vanaf de noordoostkant aanschuiven
31. 025 dakkapel ZW 1 wang W – vanaf de noordoostkant aanschuiven
32. 016 dakkapel NO 1 wang O – vanaf de noordoostkant aanschuiven
33. 015 dakkapel NO 1 wang W – vanaf de noordoostkant aanschuiven
34. 041 dakkapel NO 1 voorkant – vanaf de noordoostkant aanschuiven
35. 014 mansard NO strook 6 – schuin van boven (noordoostkant), loodrecht op het dakvlak, erop leggen
36. 013 mansard NO strook 5 – schuin van boven (noordoostkant), loodrecht op het dakvlak, erop leggen
37. 012 mansard NO strook 4 – schuin van boven (noordoostkant), loodrecht op het dakvlak, erop leggen
38. 011 mansard NO strook 3 – schuin van boven (noordoostkant), loodrecht op het dakvlak, erop leggen
39. 010 mansard NO strook 2 – schuin van boven (noordoostkant), loodrecht op het dakvlak, erop leggen
40. 009 mansard NO strook 1 – schuin van boven (noordoostkant), loodrecht op het dakvlak, erop leggen
41. 008 mansard ZW strook 6 – schuin van boven (zuidwestkant), loodrecht op het dakvlak, erop leggen
42. 007 mansard ZW strook 5 – schuin van boven (zuidwestkant), loodrecht op het dakvlak, erop leggen
43. 006 mansard ZW strook 4 – schuin van boven (zuidwestkant), loodrecht op het dakvlak, erop leggen
44. 005 mansard ZW strook 3 – schuin van boven (zuidwestkant), loodrecht op het dakvlak, erop leggen
45. 004 mansard ZW strook 2 – schuin van boven (zuidwestkant), loodrecht op het dakvlak, erop leggen
46. 003 mansard ZW strook 1 – schuin van boven (zuidwestkant), loodrecht op het dakvlak, erop leggen
47. 002 mansard ZO – schuin van boven (zuidoostkant), loodrecht op het dakvlak, erop leggen
48. 001 mansard NW – schuin van boven (noordwestkant), loodrecht op het dakvlak, erop leggen

## 5. De bouwstappen

### Stap 1 – Grondplaat en kerkzaal (vier muren)
![stap 1](screenshots/stap_1.png)

Bouw de **kerkzaal** in de hand: vier muren met vingers op de hoeken (zie subassemblage *Kerkzaal*). Laat de doos recht omlaag in de grondplaat zakken.

| nr | onderdeel | plaat | maat (mm) |
|---|---|---|---|
| 036 | grondplaat | 1 | 223.0 × 268.0 |
| 037 | zaal zuidwestmuur | 2 | 198.0 × 35.0 |
| 038 | zaal noordwestmuur | 1 | 112.0 × 35.0 |
| 039 | zaal noordoostmuur | 2 | 35.0 × 198.0 |
| 040 | zaal zuidoostmuur | 2 | 112.0 × 35.0 |

### Stap 2 – Aanbouw (muren in een ketting) en de pijlers bij de westhoek
![stap 2](screenshots/stap_2.png)

Zet de acht muren van de **aanbouw** in de hand aan elkaar (zie subassemblage *Aanbouw*): het is een open ketting die om de kerkzaal heen loopt. Laat de ketting recht omlaag in de grondplaat zakken; de korte muur bij het grote raam komt tegen de noordoostmuur van de zaal. Zet dan de drie lichtgrijze **pijlers** bij de westhoek, vóór de noordwestgevel, aan weerszijden van de twee smalle ramen.

| nr | onderdeel | plaat | maat (mm) |
|---|---|---|---|
| 055 | aanbouw zuidwest | 2 | 54.0 × 35.0 |
| 056 | aanbouw zuidoost | 1 | 35.0 × 207.0 |
| 057 | aanbouw noordoost | 2 | 35.0 × 82.0 |
| 058 | aanbouw portaalwand | 1 | 35.0 × 15.0 |
| 059 | aanbouw entreegevel | 1 | 115.0 × 35.0 |
| 060 | aanbouw noordwest 1 | 2 | 24.0 × 35.0 |
| 061 | aanbouw raamgevel | 2 | 35.0 × 33.0 |
| 062 | aanbouw noordwest 2 | 1 | 35.0 × 56.0 |
| 093 | pijler 1 | 2 | 6.0 × 48.0 |
| 094 | pijler 2 | 2 | 48.0 × 6.0 |
| 095 | pijler 3 | 2 | 48.0 × 6.0 |

Plaatsen: 093 van boven erop zetten; 094 van boven erop zetten; 095 van boven erop zetten.

### Stap 3 – Interieur: podium, preekstoel, orgel en banken
![stap 3](screenshots/stap_3.png)

Zet het **interieur** in de zaal, alles recht van boven in de grondplaat: voorin (noordwest) de drie wanden van het **podium** en de **podiumvloer** erop, de **preekstoel** ervoor en het **witte paneel** op het podium tegen de voormuur; rechts daarvan de drie wanden van het **orgel** met de **orgelkap** en de **orgelbank**. Links voorin de twee **kerkenraadsbanken** (dwars gedraaid), tegen de voormuur bij de twee smalle ramen. Daarna de 15 **banken** (6,5 m): één blok, met vrije ruimte langs beide zijmuren. Werk van voor naar achter. Achterin, in de zuidoostmuur aan de zuidwestkant, zit de deuropening naar de consistorie.

| nr | onderdeel | plaat | maat (mm) |
|---|---|---|---|
| 065 | podium voorkant | 2 | 13.0 × 30.0 |
| 066 | podium zijkant zuidwest | 2 | 13.0 × 12.0 |
| 067 | podium zijkant noordoost | 2 | 13.0 × 12.0 |
| 068 | podium vloer | 2 | 30.0 × 15.0 |
| 069 | preekstoel | 1 | 14.0 × 18.0 |
| 070 | wit paneel | 2 | 12.0 × 18.0 |
| 071 | orgel front | 1 | 36.0 × 18.0 |
| 072 | orgel zijkant zuidwest | 1 | 9.0 × 36.0 |
| 073 | orgel zijkant noordoost | 1 | 9.0 × 36.0 |
| 074 | orgel kap | 2 | 12.0 × 18.0 |
| 075 | orgelbank | 1 | 11.0 × 8.0 |
| 076 | bank 01 | 1 | 12.0 × 65.0 |
| 077 | bank 02 | 1 | 12.0 × 65.0 |
| 078 | bank 03 | 1 | 12.0 × 65.0 |
| 079 | bank 04 | 1 | 65.0 × 12.0 |
| 080 | bank 05 | 1 | 65.0 × 12.0 |
| 081 | bank 06 | 1 | 65.0 × 12.0 |
| 082 | bank 07 | 2 | 65.0 × 12.0 |
| 083 | bank 08 | 2 | 65.0 × 12.0 |
| 084 | bank 09 | 2 | 65.0 × 12.0 |
| 085 | bank 10 | 2 | 12.0 × 65.0 |
| 086 | bank 11 | 2 | 65.0 × 12.0 |
| 087 | bank 12 | 2 | 12.0 × 65.0 |
| 088 | bank 13 | 2 | 65.0 × 12.0 |
| 089 | bank 14 | 2 | 12.0 × 65.0 |
| 090 | bank 15 | 2 | 12.0 × 65.0 |
| 091 | kerkenraadsbank 1 | 2 | 18.0 × 12.0 |
| 092 | kerkenraadsbank 2 | 2 | 12.0 × 18.0 |

Plaatsen: 065 van boven erop zetten; 066 van boven erop zetten; 067 van boven erop zetten; 068 van boven erop zetten; 069 van boven erop zetten; 070 van boven erop zetten; 071 van boven erop zetten; 072 van boven erop zetten; 073 van boven erop zetten; 074 van boven erop zetten; 075 van boven erop zetten; 076 van boven erop zetten; 077 van boven erop zetten; 078 van boven erop zetten; 079 van boven erop zetten; 080 van boven erop zetten; 081 van boven erop zetten; 082 van boven erop zetten; 083 van boven erop zetten; 084 van boven erop zetten; 085 van boven erop zetten; 086 van boven erop zetten; 087 van boven erop zetten; 088 van boven erop zetten; 089 van boven erop zetten; 090 van boven erop zetten; 091 van boven erop zetten; 092 van boven erop zetten.

### Stap 4 – Daken van de aanbouw (afneembaar)
![stap 4](screenshots/stap_4.png)

Leg de twee **daken van de aanbouw** erop. Het noordoostelijke deel heeft aan de entreekant de **luifel** boven de deuren. Alle muurlipjes steken door het dak. Ze klemmen, maar je kunt ze er weer recht af trekken om binnen te kijken.

| nr | onderdeel | plaat | maat (mm) |
|---|---|---|---|
| 063 | dak aanbouw zuidoost | 2 | 207.0 × 54.0 |
| 064 | dak aanbouw noordoost | 2 | 92.0 × 170.0 |

Plaatsen: 063 van boven erop zetten; 064 van boven erop zetten.

### Stap 5 – De kap: in de hand gebouwd en er als geheel op gezet (afneembaar)
![stap 5](screenshots/stap_5.png)

Bouw de **kap** in de hand (zie subassemblage *Kap*): leg de **dekplaat** ondersteboven, steek de vier **kapspanten** erin, zet de tien **dakkapel-voorkanten** met hun pen in de tongen van de dekplaat en schuif de twintig **wangen** op de lipjes van de voorkanten. Leg dan de **dakvlakken** en de **stroken** tussen de dakkapellen erop (loodrecht op het dakvlak over de spantlipjes; hun bovenrand steekt in de dekplaat). Draai de kap om en zet hem recht van boven op de zaal: de kapspanten zakken binnen de muren en houden hem op zijn plek. **De kap is er altijd weer recht af te tillen**, dan zie je het interieur.

| nr | onderdeel | plaat | maat (mm) |
|---|---|---|---|
| 001 | mansard NW | 2 | 111.9 × 27.2 |
| 002 | mansard ZO | 2 | 111.9 × 27.2 |
| 003 | mansard ZW strook 1 | 2 | 57.2 × 27.2 |
| 004 | mansard ZW strook 2 | 2 | 10.1 × 27.2 |
| 005 | mansard ZW strook 3 | 2 | 10.1 × 27.2 |
| 006 | mansard ZW strook 4 | 2 | 10.1 × 27.2 |
| 007 | mansard ZW strook 5 | 2 | 10.1 × 27.2 |
| 008 | mansard ZW strook 6 | 2 | 41.2 × 27.2 |
| 009 | mansard NO strook 1 | 2 | 57.2 × 27.2 |
| 010 | mansard NO strook 2 | 2 | 10.1 × 27.2 |
| 011 | mansard NO strook 3 | 2 | 27.2 × 10.1 |
| 012 | mansard NO strook 4 | 2 | 27.2 × 10.1 |
| 013 | mansard NO strook 5 | 2 | 10.1 × 27.2 |
| 014 | mansard NO strook 6 | 2 | 27.2 × 41.2 |
| 015 | dakkapel NO 1 wang W | 2 | 25.2 × 8.8 |
| 016 | dakkapel NO 1 wang O | 2 | 23.4 × 9.5 |
| 017 | dakkapel NO 2 wang W | 2 | 23.4 × 9.5 |
| 018 | dakkapel NO 2 wang O | 2 | 23.4 × 9.5 |
| 019 | dakkapel NO 3 wang W | 2 | 25.2 × 8.8 |
| 020 | dakkapel NO 3 wang O | 2 | 23.4 × 9.5 |
| 021 | dakkapel NO 4 wang W | 2 | 9.5 × 23.4 |
| 022 | dakkapel NO 4 wang O | 2 | 23.4 × 9.5 |
| 023 | dakkapel NO 5 wang W | 2 | 23.4 × 9.5 |
| 024 | dakkapel NO 5 wang O | 2 | 23.4 × 9.5 |
| 025 | dakkapel ZW 1 wang W | 2 | 25.2 × 8.8 |
| 026 | dakkapel ZW 1 wang O | 2 | 23.4 × 9.5 |
| 027 | dakkapel ZW 2 wang W | 2 | 23.4 × 9.5 |
| 028 | dakkapel ZW 2 wang O | 2 | 25.2 × 8.8 |
| 029 | dakkapel ZW 3 wang W | 2 | 23.4 × 9.5 |
| 030 | dakkapel ZW 3 wang O | 2 | 25.2 × 8.8 |
| 031 | dakkapel ZW 4 wang W | 2 | 23.4 × 9.5 |
| 032 | dakkapel ZW 4 wang O | 2 | 9.5 × 23.4 |
| 033 | dakkapel ZW 5 wang W | 2 | 23.4 × 9.5 |
| 034 | dakkapel ZW 5 wang O | 2 | 23.4 × 9.5 |
| 035 | dekplaat | 1 | 112.0 × 185.0 |
| 041 | dakkapel NO 1 voorkant | 2 | 26.5 × 16.8 |
| 042 | dakkapel NO 2 voorkant | 2 | 26.5 × 16.8 |
| 043 | dakkapel NO 3 voorkant | 2 | 26.5 × 16.8 |
| 044 | dakkapel NO 4 voorkant | 2 | 26.5 × 16.8 |
| 045 | dakkapel NO 5 voorkant | 2 | 26.5 × 16.8 |
| 046 | dakkapel ZW 1 voorkant | 2 | 26.5 × 16.8 |
| 047 | dakkapel ZW 2 voorkant | 2 | 26.5 × 16.8 |
| 048 | dakkapel ZW 3 voorkant | 2 | 26.5 × 16.8 |
| 049 | dakkapel ZW 4 voorkant | 2 | 16.8 × 26.5 |
| 050 | dakkapel ZW 5 voorkant | 2 | 26.5 × 16.8 |
| 051 | kapspant 1 | 2 | 106.8 × 32.5 |
| 052 | kapspant 2 | 2 | 106.8 × 32.5 |
| 053 | kapspant noordwest | 2 | 25.9 × 32.5 |
| 054 | kapspant zuidoost | 2 | 33.9 × 32.5 |

## 6. Afwerking (optioneel)
- Banken en orgel licht beitsen (eiken), podium en preekstoel baksteenrood, de pijlers lichtgrijs. Mansardekap en dekplaat donker bruingrijs beitsen (de echte kap heeft donkere leien/shingles), muren roodbruin of licht laten (baksteen), de dakkapel-voorkanten en de rand van het aanbouwdak crème (de echte dakkapellen zijn met licht metaal bekleed). Doe dat **vóór** het in elkaar zetten, maar niet in de sleuven en op de lipjes: verf maakt ze dikker.
- Achter de ramen kun je transparant of matwit folie plakken.
- Uitstekende lipjes op de gevels kun je na het in elkaar zetten vlak schuren.
