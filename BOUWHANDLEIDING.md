# Bouwhandleiding – Bovenkerk Kampen 1:300

Deze handleiding is automatisch gemaakt uit het model (`python maak_handleiding.py`). Zo klopt ze altijd met de snijbestanden. Een overzicht met foto's en 3D staat in [rapport.html](rapport.html). Hoe het model gemaakt is, lees je in [TECHNISCHE_DOCUMENTATIE.md](TECHNISCHE_DOCUMENTATIE.md).

## Wat heb je nodig
- **3 platen** multiplex van 3 mm, 400 × 300 mm (`snijbestanden/`).
- Optioneel voor het maaswerk: **1 plaatje van 1 mm**, 200 × 150 mm (vliegtuigtriplex of stevig karton; `snijbestanden_maaswerk/`).
- Wat schuurpapier (korrel 180), een pincet en een winkelhaak. Lijm is niet nodig: alles klemt. Wil je het extra stevig, dan mag het wel.

## 1. Proefstrook snijden (eerst doen!)
Op **plaat ?** staat een strookje `PROEF` met sleuven van 2,7 tot 3,2 mm. Snijd alleen dat, en steek er een stukje van je plaat in. De sleuf die **stevig maar zonder forceren** klemt, is jouw maat. Is dat niet 3.0, zet dan `T` in `gen.py` op die maat en genereer alles opnieuw (zie [README.md](README.md#opnieuw-genereren)).

## 2. Lasersnijden
- Open de `.svg` (of `.dxf`) in je lasersoftware. Alles is op ware grootte, in mm.
- **Rood = snijden**, **blauw = graveren** (onderdeelnummer, aan de binnenkant), groen = plaatrand (niet snijden).
- **Goedkoper, zonder gravure**: de bestanden in `bestellen/` hebben geen nummers. Gebruik dan `bestellen/onderdelenkaart.pdf` en schrijf de nummers met potlood op de binnenkant voordat je de onderdelen uit de plaat haalt. Zie `bestellen/PRIJZEN.md`.
- Snijd binnencontouren vóór buitencontouren ("cut inner shapes first").
- Het maaswerk is fijn (stijlen van 0,8 mm): snijd het met lage snelheid/vermogen en laat het in de plaat liggen tot je het nodig hebt.

## Maaswerk (optioneel): eerst in de muren klemmen
Elk maaswerkstuk past **klemmend in zijn raam**: de buitenrand is 0,12 mm groter gesneden. Leg de muur plat op een vlakke plank, **buitenkant naar beneden**, en druk het maaswerk van binnenuit in het raam tot het op de plank rust. Dan ligt het gelijk met de buitenkant. Doe dit vóórdat je de subassemblages bouwt. Klemt het te los, dan een druppel lijm; te strak, dan de rand licht schuren. Het nummer op het maaswerk (M..) hoort bij de muur in de naam (zie `onderdelenlijst_snijbestanden_maaswerk.csv`).

## 3. Waarom subassemblages?
Een muur met onderlipjes moet recht **omlaag** de grondplaat in. Zit er ook een zijlipje in een buurmuur, dan moet hij tegelijk **opzij**, en dat kan niet. Daarom zet je eerst een paar groepen "in de hand" in elkaar, zonder grondplaat, en laat je elk geheel daarna recht omlaag op de grondplaat zakken. Een computercontrole (`montage_check.py`) heeft nagerekend dat deze volgorde echt werkt: geen enkel onderdeel hoeft ergens doorheen.

Algemene tips:
- Alles **klemt**: lipjes gaan stevig in de sleuven. Wil je toch lijmen, doe dat dan met een tandenstoker in de sleuven, niet op de zichtvlakken.
- Klemt iets, schuur dan het **lipje** iets bij, niet de sleuf.
- In de plaatjes zijn de nieuwe onderdelen oranje.

## 4. Subassemblages (eerst in de hand)

### Toren
![Toren](screenshots/sub_toren.png)

Begin met **034 toren N** (bruin in het plaatje). Daarna, in deze volgorde:

1. 037 toren O – vanaf de oostkant aanschuiven
2. 036 toren W – vanaf de westkant aanschuiven
3. 035 toren Z – vanaf de zuidkant aanschuiven

### Kern schip + koor
![Kern schip + koor](screenshots/sub_kern_schip_koor.png)

Begin met **060 lange muur N** (bruin in het plaatje). Daarna, in deze volgorde:

1. 068 spant sluiting -45 – van boven erop zetten
2. 067 spant sluiting 0 – van boven erop zetten
3. 066 spant sluiting 45 – van boven erop zetten
4. 065 spant schip 5 – vanaf de zuidkant aanschuiven
5. 064 spant schip 4 – vanaf de zuidkant aanschuiven
6. 063 spant schip 3 – vanaf de zuidkant aanschuiven
7. 062 spant schip 2 – vanaf de zuidkant aanschuiven
8. 061 spant schip 1 – vanaf de westkant aanschuiven
9. 059 koorsluiting 3 + maaswerk – vanaf de noordkant aanschuiven
10. 058 koorsluiting 2 + maaswerk – vanaf de oostkant aanschuiven
11. 057 koorsluiting 1 + maaswerk – vanaf de zuidkant aanschuiven
12. 056 lange muur Z + maaswerk – vanaf de zuidkant aanschuiven

### Transeptarm N
![Transeptarm N](screenshots/sub_transeptarm_n.png)

Begin met **070 transept N O** (bruin in het plaatje). Daarna, in deze volgorde:

1. 073 spant schild N – van boven erop zetten
2. 072 spant transept N1 – vanaf de westkant aanschuiven
3. 071 transeptgevel N + maaswerk – vanaf de noordkant aanschuiven
4. 069 transept N W + maaswerk – vanaf de westkant aanschuiven

### Transeptarm Z
![Transeptarm Z](screenshots/sub_transeptarm_z.png)

Begin met **075 transept Z O** (bruin in het plaatje). Daarna, in deze volgorde:

1. 078 spant schild Z – van boven erop zetten
2. 077 spant transept Z1 – vanaf de westkant aanschuiven
3. 076 transeptgevel Z + maaswerk – vanaf de zuidkant aanschuiven
4. 074 transept Z W + maaswerk – vanaf de westkant aanschuiven

### Zijbeuk N
![Zijbeuk N](screenshots/sub_zijbeuk_n.png)

Begin met **079 zijbeuk N buitenmuur** (bruin in het plaatje). Daarna, in deze volgorde:

1. 080 zijbeuk N west – vanaf de westkant aanschuiven

### Zijbeuk Z
![Zijbeuk Z](screenshots/sub_zijbeuk_z.png)

Begin met **084 zijbeuk Z buitenmuur** (bruin in het plaatje). Daarna, in deze volgorde:

1. 085 zijbeuk Z west – vanaf de westkant aanschuiven

### Portaal N
![Portaal N](screenshots/sub_portaal_n.png)

Begin met **082 portaal N O** (bruin in het plaatje). Daarna, in deze volgorde:

1. 081 portaal N W – van boven erop zetten
2. 083 portaalgevel N + maaswerk – vanaf de noordkant aanschuiven

### Portaal Z
![Portaal Z](screenshots/sub_portaal_z.png)

Begin met **086 portaal Z W** (bruin in het plaatje). Daarna, in deze volgorde:

1. 087 portaal Z O – van boven erop zetten
2. 088 portaalgevel Z + maaswerk – vanaf de zuidkant aanschuiven

### Bijgebouw N
![Bijgebouw N](screenshots/sub_bijgebouw_n.png)

Begin met **051 bijgebouw N W** (bruin in het plaatje). Daarna, in deze volgorde:

1. 052 bijgebouw N buiten + maaswerk – vanaf de oostkant aanschuiven

### Bijgebouw Z
![Bijgebouw Z](screenshots/sub_bijgebouw_z.png)

Begin met **054 bijgebouw Z W** (bruin in het plaatje). Daarna, in deze volgorde:

1. 055 bijgebouw Z buiten + maaswerk – vanaf de oostkant aanschuiven

## 5. De bouwstappen

### Stap 1 – Grondplaat, toren en bijgebouwen
![stap 1](screenshots/stap_1.png)

Bouw eerst de **toren** en de twee **bijgebouwtjes** als subassemblage (zie hierboven). Zet ze dan recht omlaag in de grondplaat.

| nr | onderdeel | plaat | maat (mm) |
|---|---|---|---|
| 032 | grondplaat | 1 | 168.0 × 284.0 |
| 034 | toren N | 2 | 139.3 × 35.0 |
| 035 | toren Z | 2 | 139.3 × 35.0 |
| 036 | toren W | 2 | 35.0 × 136.3 |
| 037 | toren O | 2 | 139.3 × 35.0 |
| 051 | bijgebouw N W | 3 | 29.6 × 35.2 |
| 052 | bijgebouw N buiten | 3 | 19.7 × 30.0 |
| 054 | bijgebouw Z W | 3 | 29.6 × 35.2 |
| 055 | bijgebouw Z buiten | 3 | 19.7 × 30.0 |
| M01 | maaswerk bijgebouw N buiten | 1 | 10.3 × 5.6 |
| M02 | maaswerk bijgebouw Z buiten | 1 | 5.6 × 10.3 |

### Stap 2 – Kern: lange muren, spanten en koorsluiting
![stap 2](screenshots/stap_2.png)

Zet de **kern** in elkaar (zie subassemblage *Kern schip + koor*). Leg de noordmuur plat, steek de spanten en de koorsluiting erin, en leg de zuidmuur erop. Zet dan het geheel recht omlaag in de grondplaat, tegen de toren aan. Het lukt het makkelijkst als je eerst één kant van de lipjes in de sleuven laat vallen.

| nr | onderdeel | plaat | maat (mm) |
|---|---|---|---|
| 056 | lange muur Z | 1 | 195.0 × 92.3 |
| 057 | koorsluiting 1 | 2 | 12.0 × 92.3 |
| 058 | koorsluiting 2 | 3 | 92.3 × 12.0 |
| 059 | koorsluiting 3 | 3 | 92.3 × 12.0 |
| 060 | lange muur N | 1 | 92.3 × 195.0 |
| 061 | spant schip 1 | 2 | 35.0 × 115.0 |
| 062 | spant schip 2 | 2 | 115.0 × 35.0 |
| 063 | spant schip 3 | 2 | 35.0 × 115.0 |
| 064 | spant schip 4 | 2 | 35.0 × 115.0 |
| 065 | spant schip 5 | 2 | 35.0 × 115.0 |
| 066 | spant sluiting 45 | 1 | 11.5 × 104.4 |
| 067 | spant sluiting 0 | 2 | 104.4 × 11.5 |
| 068 | spant sluiting -45 | 2 | 104.4 × 11.5 |
| M03 | maaswerk lange muur Z | 1 | 8.2 × 24.9 |
| M04 | maaswerk lange muur Z | 1 | 24.9 × 8.2 |
| M05 | maaswerk lange muur Z | 1 | 8.2 × 24.9 |
| M06 | maaswerk lange muur Z | 1 | 8.2 × 24.9 |
| M07 | maaswerk lange muur Z | 1 | 8.2 × 24.9 |
| M08 | maaswerk lange muur Z | 1 | 35.6 × 8.2 |
| M09 | maaswerk lange muur Z | 1 | 35.6 × 8.2 |
| M10 | maaswerk lange muur Z | 1 | 35.6 × 8.2 |
| M11 | maaswerk koorsluiting 1 | 1 | 35.6 × 8.2 |
| M12 | maaswerk koorsluiting 2 | 1 | 35.6 × 8.2 |
| M13 | maaswerk koorsluiting 3 | 1 | 8.2 × 35.6 |
| M14 | maaswerk lange muur N | 1 | 8.2 × 24.9 |
| M15 | maaswerk lange muur N | 1 | 8.2 × 24.9 |
| M16 | maaswerk lange muur N | 1 | 24.9 × 8.2 |
| M17 | maaswerk lange muur N | 1 | 8.2 × 24.9 |
| M18 | maaswerk lange muur N | 1 | 8.2 × 24.9 |
| M19 | maaswerk lange muur N | 1 | 35.6 × 8.2 |
| M20 | maaswerk lange muur N | 1 | 8.2 × 35.6 |
| M21 | maaswerk lange muur N | 1 | 35.6 × 8.2 |

### Stap 3 – Zijbeuken en portalen
![stap 3](screenshots/stap_3.png)

Bouw de **zijbeuken** (zaagtandmuur + westmuur) en de **portalen** (de gegraveerde dubbele deur naar buiten), en zet ze in de grondplaat.

| nr | onderdeel | plaat | maat (mm) |
|---|---|---|---|
| 079 | zijbeuk N buitenmuur | 1 | 108.0 × 61.4 |
| 080 | zijbeuk N west | 2 | 45.0 × 40.0 |
| 081 | portaal N W | 3 | 45.0 × 20.5 |
| 082 | portaal N O | 3 | 20.5 × 45.0 |
| 083 | portaalgevel N | 3 | 21.6 × 61.4 |
| 084 | zijbeuk Z buitenmuur | 2 | 61.4 × 108.0 |
| 085 | zijbeuk Z west | 3 | 40.0 × 45.0 |
| 086 | portaal Z W | 3 | 20.5 × 45.0 |
| 087 | portaal Z O | 3 | 20.5 × 45.0 |
| 088 | portaalgevel Z | 3 | 21.6 × 61.4 |
| M32 | maaswerk zijbeuk N buitenmuur | 1 | 10.2 × 35.3 |
| M33 | maaswerk zijbeuk N buitenmuur | 1 | 35.3 × 10.2 |
| M34 | maaswerk zijbeuk N buitenmuur | 1 | 10.2 × 35.3 |
| M35 | maaswerk zijbeuk N buitenmuur | 1 | 10.2 × 35.3 |
| M36 | maaswerk portaalgevel N | 1 | 23.6 × 8.9 |
| M37 | maaswerk zijbeuk Z buitenmuur | 1 | 35.3 × 10.2 |
| M38 | maaswerk zijbeuk Z buitenmuur | 1 | 10.2 × 35.3 |
| M39 | maaswerk zijbeuk Z buitenmuur | 1 | 10.2 × 35.3 |
| M40 | maaswerk zijbeuk Z buitenmuur | 1 | 10.2 × 35.3 |
| M41 | maaswerk portaalgevel Z | 1 | 8.9 × 23.6 |

### Stap 4 – Kooromgang en zijn dak
![stap 4](screenshots/stap_4.png)

Zet de muurdelen van de **kooromgang** één voor één in de grondplaat. Binnenin zijn geen spanten nodig. Schuif daarna het **dak van de kooromgang** van boven over het koor: het rust op de buitenmuren en klemt om het koor.

| nr | onderdeel | plaat | maat (mm) |
|---|---|---|---|
| 089 | kooromgang dak | 1 | 94.8 × 94.0 |
| 090 | kooromgang 0 | 2 | 49.5 × 45.7 |
| 091 | kooromgang 1 | 3 | 49.5 × 20.3 |
| 092 | kooromgang 2 | 3 | 49.5 × 19.5 |
| 093 | kooromgang 3 | 3 | 18.9 × 49.5 |
| 094 | kooromgang 4 | 3 | 18.6 × 49.5 |
| 095 | kooromgang 5 | 3 | 49.5 × 18.9 |
| 096 | kooromgang 6 | 3 | 49.5 × 19.5 |
| 097 | kooromgang 7 | 3 | 20.3 × 49.5 |
| 098 | kooromgang 8 | 2 | 49.5 × 45.7 |
| M42 | maaswerk kooromgang 0 | 1 | 8.2 × 26.9 |
| M43 | maaswerk kooromgang 0 | 1 | 8.2 × 26.9 |
| M44 | maaswerk kooromgang 1 | 1 | 8.2 × 26.9 |
| M45 | maaswerk kooromgang 2 | 1 | 8.2 × 26.9 |
| M46 | maaswerk kooromgang 3 | 1 | 8.2 × 26.9 |
| M47 | maaswerk kooromgang 4 | 1 | 8.2 × 26.9 |
| M48 | maaswerk kooromgang 5 | 1 | 26.9 × 8.2 |
| M49 | maaswerk kooromgang 6 | 1 | 8.2 × 26.9 |
| M50 | maaswerk kooromgang 7 | 1 | 8.2 × 26.9 |
| M51 | maaswerk kooromgang 8 | 1 | 8.2 × 26.9 |
| M52 | maaswerk kooromgang 8 | 1 | 26.9 × 8.2 |

### Stap 5 – Dakjes van bijgebouwen en zijbeuken, en het doorlopende schipdak
![stap 5](screenshots/stap_5.png)

Leg eerst de schuine **daken van de bijgebouwen** (de westmuur van elk bijgebouw steekt erdoor). Laat dan de **dakjes van de zijbeuken** recht van boven op hun plek zakken: de zaagtandmuur heeft verticale lipjes die door het dakje steken. Leg dan de twee grote **schipdakvlakken** loodrecht op het dakvlak over de spantlipjes. Het hoofddak loopt in één stuk over de viering en ligt over de bovenkant van de zijbeukdakjes.

| nr | onderdeel | plaat | maat (mm) |
|---|---|---|---|
| 001 | dak schip N | 2 | 31.9 × 197.1 |
| 002 | dak schip Z | 2 | 197.1 × 31.9 |
| 012 | dak N zijbeuk 1a | 3 | 42.0 × 18.2 |
| 013 | dak N zijbeuk 1b | 3 | 42.0 × 14.7 |
| 014 | dak N zijbeuk 2a | 3 | 14.7 × 42.0 |
| 015 | dak N zijbeuk 2b | 3 | 42.0 × 14.7 |
| 016 | dak N zijbeuk 3a | 3 | 42.0 × 14.7 |
| 017 | dak N zijbeuk 3b | 3 | 42.0 × 14.7 |
| 018 | dak N zijbeuk 4a | 3 | 14.7 × 42.0 |
| 019 | dak N zijbeuk 4b | 3 | 14.7 × 42.0 |
| 020 | dak N zijbeuk 5a | 1 | 22.6 × 62.5 |
| 021 | dak N zijbeuk 5b | 3 | 62.5 × 22.6 |
| 022 | dak Z zijbeuk 1a | 3 | 42.0 × 18.2 |
| 023 | dak Z zijbeuk 1b | 3 | 14.7 × 42.0 |
| 024 | dak Z zijbeuk 2a | 3 | 14.7 × 42.0 |
| 025 | dak Z zijbeuk 2b | 3 | 42.0 × 14.7 |
| 026 | dak Z zijbeuk 3a | 3 | 14.7 × 42.0 |
| 027 | dak Z zijbeuk 3b | 3 | 42.0 × 14.7 |
| 028 | dak Z zijbeuk 4a | 3 | 14.7 × 42.0 |
| 029 | dak Z zijbeuk 4b | 3 | 14.7 × 42.0 |
| 030 | dak Z zijbeuk 5a | 3 | 62.5 × 22.6 |
| 031 | dak Z zijbeuk 5b | 3 | 62.5 × 22.6 |
| 050 | dak bijgebouw N | 3 | 32.0 × 38.5 |
| 053 | dak bijgebouw Z | 3 | 32.0 × 38.5 |

### Stap 6 – Transeptarmen
![stap 6](screenshots/stap_6.png)

Bouw beide **transeptarmen** (zijmuur, spanten, gevel, tweede zijmuur) en laat ze recht van boven tegen de kern in de grondplaat zakken. Ze haken over de rand van het schipdak, daarom komen ze pas nu.

| nr | onderdeel | plaat | maat (mm) |
|---|---|---|---|
| 069 | transept N W | 2 | 92.3 × 40.0 |
| 070 | transept N O | 3 | 40.0 × 92.3 |
| 071 | transeptgevel N | 2 | 92.3 × 35.0 |
| 072 | spant transept N1 | 2 | 35.0 × 115.0 |
| 073 | spant schild N | 1 | 16.5 × 113.1 |
| 074 | transept Z W | 3 | 40.0 × 92.3 |
| 075 | transept Z O | 3 | 40.0 × 92.3 |
| 076 | transeptgevel Z | 2 | 92.3 × 35.0 |
| 077 | spant transept Z1 | 2 | 115.0 × 35.0 |
| 078 | spant schild Z | 2 | 113.1 × 16.5 |
| M22 | maaswerk transept N W | 1 | 8.2 × 34.6 |
| M23 | maaswerk transept N W | 1 | 34.6 × 8.2 |
| M24 | maaswerk transept N O | 1 | 8.2 × 34.6 |
| M25 | maaswerk transept N O | 1 | 34.6 × 8.2 |
| M26 | maaswerk transeptgevel N | 1 | 18.6 × 63.6 |
| M27 | maaswerk transept Z W | 1 | 34.6 × 8.2 |
| M28 | maaswerk transept Z W | 1 | 8.2 × 34.6 |
| M29 | maaswerk transept Z O | 1 | 34.6 × 8.2 |
| M30 | maaswerk transept Z O | 1 | 8.2 × 34.6 |
| M31 | maaswerk transeptgevel Z | 1 | 18.6 × 63.6 |

### Stap 7 – Balustrade, torendekplaat met spitskruis, overige daken en spits
![stap 7](screenshots/stap_7.png)

Zet de **balustrade** op de uitstekende muurlipjes, daarna de **torendekplaat**, en de **spits**. De spits heeft twee hellingen: een steile naald en daaromheen een flauwe voet. Zet eerst kern B op de dekplaat, schuif de naaldvlakken N en Z tegen zijn lipjes (de inkeping onderin valt over de kern) en leg de voetvlakken N en Z ertegenaan. Laat dan kern A (met het kruisje bovenop) van boven over kern B zakken en zet de naald- en voetvlakken W en O. Steek als laatste de twee puntvinnetjes links en rechts in kern A, net boven de naaldvlakken. Leg dan de koor- en **transeptdaken** loodrecht op het dakvlak over de spantlipjes; de transeptdaken met hun schuine **schild** aan het eind sluiten aan op het schipdak (het schild rust op een klein schildspantje).

| nr | onderdeel | plaat | maat (mm) |
|---|---|---|---|
| 003 | dak koorsluiting | 3 | 15.7 × 32.9 |
| 004 | dak koorsluiting (2) | 3 | 32.9 × 15.7 |
| 005 | dak koorsluiting (3) | 3 | 16.2 × 31.9 |
| 006 | dak transept W a | 2 | 31.9 × 53.3 |
| 007 | dak transept W b | 2 | 31.9 × 53.3 |
| 008 | dak transept O a | 2 | 53.3 × 31.9 |
| 009 | dak transept O b | 3 | 31.9 × 53.3 |
| 010 | dak transept N schild | 3 | 33.3 × 37.4 |
| 011 | dak transept Z schild | 3 | 31.9 × 39.0 |
| 033 | toren dekplaat | 3 | 39.0 × 39.0 |
| 038 | spits naald W | 2 | 46.1 × 14.3 |
| 039 | spits naald O | 3 | 46.1 × 14.3 |
| 040 | spits naald N | 3 | 46.1 × 14.3 |
| 041 | spits naald Z | 3 | 46.1 × 14.3 |
| 042 | spits voet W | 3 | 31.7 × 11.7 |
| 043 | spits voet O | 3 | 11.7 × 31.7 |
| 044 | spits voet N | 3 | 31.7 × 11.7 |
| 045 | spits voet Z | 3 | 31.7 × 11.7 |
| 046 | spits kern A | 1 | 105.0 × 30.7 |
| 047 | spits kern B | 3 | 30.2 × 36.3 |
| 048 | spits punt N | 2 | 6.2 × 18.4 |
| 049 | spits punt Z | 2 | 5.4 × 18.4 |
| 099 | balustrade 0 | 2 | 5.0 × 45.7 |
| 100 | balustrade 1 | 2 | 5.0 × 20.3 |
| 101 | balustrade 2 | 2 | 19.5 × 5.0 |
| 102 | balustrade 3 | 2 | 5.0 × 18.9 |
| 103 | balustrade 4 | 2 | 5.0 × 18.6 |
| 104 | balustrade 5 | 2 | 5.0 × 18.9 |
| 105 | balustrade 6 | 2 | 5.0 × 19.5 |
| 106 | balustrade 7 | 2 | 5.0 × 20.3 |
| 107 | balustrade 8 | 2 | 5.0 × 45.7 |

## 6. Afwerking (optioneel)
- Daken donkergrijs beitsen of schilderen (lei), muren licht beitsen. Doe dat **vóór** het in elkaar zetten, maar niet in de sleuven en op de lipjes (verf maakt ze dikker).
- Achter het maaswerk kun je transparant of matwit folie plakken.
- Uitstekende lipjes op de gevels kun je na het in elkaar zetten vlak schuren.
