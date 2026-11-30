# Technische documentatie – Bethelkerk Wezep 1:100

## 1. Bronnen
| bron | wat | gebruikt voor |
|---|---|---|
| OpenStreetMap (Overpass) | `Bethelkerk`, Azaleastraat 4, `ref:bag` 0269100000011961, HHK, start_date 1976 | vinden van het pand, straten (Azaleastraat, Spireastraat) |
| 3D BAG (`api.3dbag.nl`), LoD 2.2 | grondvlak (14 hoekpunten), 4 dakvlakken: plat 5,86 m (19,8 × 10,6 m) en plat 3,17 m; maaiveld 5,951 m NAP; AHN4 2022, ca. 15 punten/m², RMSE 0,35 m | omtrek van zaal en aanbouw, hoogtes, STL voor de overlay |
| AHN4 DSM 0,5 m (PDOK WCS) | hoogtekaart | mansardekap (helling), dakkapellen (pieken), controle-doorsneden |
| hhgwezep.nl/kerkgebouw | geschiedenis (1977 GKV, uitbreiding 1986, HHG sinds 1 dec 2004); 3 foto's (van ReliWiki) | gevels, ramen, ingang, dakkapelvorm, fotovergelijking |

| ReliWiki, *Wezep, Azaleastraat 4 - Hersteld Hervormde Kerk* | ingebruikname 1978, uitbreiding 1986, orgel; 6 interieurfoto's (`ref_interieur/`) | dakkapellen aan beide kanten, deur zuidwestgevel, podium, preekstoel, orgel, banken |
| foto's en aanwijzingen van de gebruiker | zaal vanaf de preekstoel; het orgel; schetsen: één blok banken met vrije ruimte langs de zijmuren, deur naar de consistorie, twee kerkenraadsbanken, preekstoel van baksteen | interieur |
| Google Street View (april 2025) | noordwest-, zuidwest- en zuidoostgevel | pijlers en smalle ramen bij de westhoek, zuidoostpui, deur, bovenlichtband; zuidwestgevel dicht boven een schutting |

Wikimedia Commons heeft geen foto's van dit gebouw. De drie foto's zijn niet vrij gelicentieerd: ze zijn alleen als referentie gebruikt (zie `fotos/bronvermelding.csv`).

### Lokaal assenstelsel
x langs de lange zijde van de kerkzaal naar het **zuidoosten**, y naar het **noordoosten** (Azaleastraat), z omhoog vanaf maaiveld. Oorsprong: de westhoek van de kerkzaal. Omrekening RD ↔ lokaal staat in `bron/bag_lokaal.py`. De BAG-hoeken van de zaal wijken 0,2–0,4 m af van de rechthoek in het model (de BAG-zijde is 1,2° scheef).

### Maten (m)
| | waarde | bron |
|---|---|---|
| kerkzaal | 19,8 × 11,2 | BAG-omtrek + AHN |
| grondvlak totaal | 25,2 × 20,7, L-vormige aanbouw rond het noordoosten en zuidoosten | BAG |
| goot mansard / plat dak | 3,2 / 5,85 | AHN-doorsneden |
| helling mansard | 67,5° (2,65 m over ca. 1,1 m) | AHN |
| dakkapellen | x = 4,7 / 6,9 / 9,1 / 11,3 / 13,5; 1,5 m breed onder, 0,5 m boven; tot het platte dak | AHN-pieken langs y ≈ 11 m, vorm uit foto's |
| aanbouw | 3,2 (dakplaat-bovenkant) | AHN 3,17 |

## 2. Schaal en materiaal
1:100, 3 mm (= 30 cm muur, de dikte van een spouwmuur). Platen 400 × 300 mm.

## 3. Opbouw (gen.py)
- **Kerkzaal**: doos van vier muren met vingerverbindingen (lange muren vol, korte muren als tussenstuk). Geen spanten tot de vloer: het interieur is vrij.
- **Kap (afneembaar, 49 onderdelen)**: één geheel dat recht van de zaal af te tillen is.
  - Mansardekap berekend als minimum van vier dakvlakken (67,5°) en een horizontaal snijvlak. Beide lange vlakken krijgen uitsparingen waar een dakkapel hoger ligt en vallen elk uiteen in zes stroken. De korte kopse vlakken wijken op de hoeken voor de lange.
  - **Tien dakkapellen** (5 noordoost, 5 zuidwest, zelfde x): voorkant in het gevelvlak met driehoekig raam, staat op de muur, met een pen in een tong van de dekplaat; twee wangen (78°) op lipjes van de voorkant.
  - **Dekplaat** op 5,55–5,85 m met tien tongen over de dakkapellen. De schuine vlakken hebben lipjes aan de bovenrand die schuin in de dekplaat steken.
  - **Vier kapspanten** (dwars op x = 3,0 en 16,0 m, buiten de dakkapellen; kops op y = 5,6 m) hangen aan de dekplaat en dragen de dakvlakken. Ze steken 6 mm binnen de muren omlaag (tot z = 2,6 m), zodat de kap niet kan schuiven en alleen recht omhoog kan.
- **Aanbouw**: een open ketting van acht muren (vingerhoeken op de buitenhoeken, verlengde muren op de binnenhoeken) en een plat dak in twee delen met de luifel boven de ingang. De dakdelen houden 3 mm afstand tot de zaalmuren, zodat ze los van de kap op te tillen zijn (de kier valt onder de overstek van de kap).
- **Interieur** (interieurfoto's op ReliWiki, foto's en schets van de gebruiker): voorin (noordwest) een podium (3 wanden + vloer, 0,7–1,0 m hoog), de bakstenen preekstoel ervoor, een wit paneel erachter; rechts het Leeflang-orgel (brede bovenkas met gegraveerde pijpen en bladornament op een smallere onderkas, kap, orgelbank); links voorin twee kerkenraadsbanken, dwars gedraaid, tegen de voormuur bij de smalle ramen; 15 banken van 6,5 m in één blok (y = 2,8–9,3 m), met vrije ruimte langs beide zijmuren. Het aantal rijen is geschat. Achterin een deuropening (0,9 × 2,1 m) in de zuidoostmuur naar de consistorie.
- **Westhoek**: drie lichtgrijze pijlers (6 × 3 × 45 mm, los vóór de noordwestgevel) met twee smalle ramen in de gevel ertussen.
- **Zuidoostgevel**: glazen pui van 4 ruiten met donkere borstwering, gegraveerde deur, band van 8 bovenlichten.
- **Ramen en gravure** naar de foto's: twee paar hoge ramen met gegraveerde borstwering, vier glazen deuren met gegraveerde omlijsting, letters *Hersteld Hervormde Kerk* (TextPath, gespiegeld zodat ze van buiten leesbaar zijn), groot raam 4 × 2 ruiten, glazen hoek en bovenlichtstrook aan de zuidoostkant. Dakbanen als gravure op de buitenkant van de dakvlakken (c = T; `nest.py` spiegelt die onderdelen daarom niet).
- **Sleuven** automatisch uit de lipjes (projectie van elk lipjesblok op elk ander paneel).

## 4. Wat er misging en hoe het is opgelost
| probleem | oorzaak | oplossing |
|---|---|---|
| wangen bijna weg (16 van 110 mm²) | kilgootregel van de Bovenkerk (gebied verschuiven met −T·N_xy) is bij steile vlakken veel te streng: 3 mm opzij is bij 78° al 14 mm lager | regel uit; nieuwe functie `trim_overlap(A, B)`: snijdt exact uit A weg wat in het volume van B zou zitten (B getrianguleerd, per driehoeksprisma de doorsnede met de plaat van A) |
| lipje van de dakkapelvoorkant stak opzij uit ("oortjes") | wangen waren bijgesneden in plaats van de dakstroken | de dakstroken wijken voor de wangen |
| dunne puntjes onderaan de dakstroken | overlap-aftrek in de kilgoot | morfologische opening (0,65 mm), daarna doorsnede met de oorspronkelijke vorm (een gerende buffer schiet anders uit) |
| zes losse dakstroken | dakkapellen lopen tot het platte dak | lipjes aan de bovenrand in de dekplaat |
| montageplanner: "vrij" terwijl een wang de lege zaal in schoof | planner stopte zodra niets meer geraakt werd | vrij = buiten de omhullende doos van de rest |
| wangen konden niet in één rechte beweging op hun lipje | het lipje steekt 3 mm in de wang; ernaast staat de volgende kapel | planner kent tweestapsbewegingen (≤ 6 mm, dan recht weg); bouwstap wangen vóór de dakstroken |
| wangen botsten met dwarsspant 1 | tussen de voeten van twee wangen is 1,1 mm ruimte | dwarsspanten buiten de dakkapelzone, langsspant in het midden |
| 3 platen, de derde bijna leeg | L-vormig aanbouwdak neemt bij rechthoekig indelen zijn hele omhullende in | dak in twee rechthoekige delen (blijft 3 platen: de rechthoeken samen zijn 216.000 mm² tegen 226.000 mm² netto) |
| stapplaatjes: gegraveerde muren grijs | kleur ging naar het gravurelichaam | `stappen.py` kiest het onderdeel zelf |
| eerst twee vakken banken met middenpad, toen één blok; preekstoel van hout, deur in de zuidwestmuur | verkeerd gelezen uit de interieurfoto | gecorrigeerd naar de aanwijzingen van de gebruiker |
| dakkapellen alleen aan de straatkant | de laser ziet de zuidwestkant slecht (bomen) | interieurfoto (en de gebruiker): ook aan de zuidwestkant; gespiegeld |
| daken niet afneembaar | spanten tot de vloer, voorkanten dakkapellen vast aan de muur | kap als losse subassemblage met hangende kapspanten; voorkanten horen bij de kap |
| kap kon 3 mm opzij schuiven | rust alleen met een lijn op de muurranden | kapspanten 6 mm binnen de muren omlaag |
| aanbouwdak alleen af te nemen als de kap eraf is | overstek van de kap ligt boven de rand van het aanbouwdak | aanbouwdak 3 mm vrij van de zaal |
| lijmvrij-controle meldde de kap als "los" | de kap hangt bewust niet met lipjes aan de muren | `afneembaar.json`: een afneembaar dak mag los liggen als het alleen recht omhoog vrij is; extra test dat elk dak in het complete model recht af te tillen is |

## 5. Controles (laatste run)
| controle | resultaat |
|---|---|
| lipjes zonder gastheer | 0 |
| overlap (`overlap_check.py`) | 0 paren, 0 dunne stukjes, niets gesplitst; getest met een expres 2 mm verschoven spant → 7 paren gevonden |
| montage (`montage_check.py`) | drie subassemblages (kerkzaal, aanbouw, kap) OK, alles kan in elkaar, volgorde past bij de 5 bouwstappen |
| lijmvrij (`vastheid_check.py`) | 46 van 95 onderdelen via klemverbindingen aan de grondplaat; de kap (49) klemt in zichzelf en kan alleen recht omhoog; 0 los |
| daken af te nemen | kap, aanbouwdak zuidoost en aanbouwdak noordoost: elk recht omhoog af te tillen met al het andere aanwezig |
| vorm | AHN-doorsneden vallen op het model (`bron/bag_ahn_views.png`); 3D BAG-overlay klopt in grondvlak en hoogte |
| foto 1 (noordhoek) | camera teruggerekend, mediane afwijking 14 px op 1772 px; dakkapellen 2–10 px |
| foto 2 (Azaleastraat) | dak goed (1–8 px), maar de hoeken van de aanbouw dichtbij de camera wijken 30–40 px af. Getest: lagere muur, gevellijn 1–2 m terug, camera op 2,5–4 m; geen van alle lost het op. **Niet opgelost.** |

De SolidCraft-interferentiecheck is niet gedraaid. De eigen bemonsteringscontrole is de maatstaf.

## 6. Aannames en vereenvoudigingen
- Zuidwestkant (zaal en aanbouw): op Street View alleen baksteen boven een schutting; wat erachter zit is onbekend.
- Maten van de pijlers bij de westhoek zijn geschat uit Street View.
- Interieur: alleen wat op de foto's staat en op 1:100 zinvol is; geen stoelen, verlichting, liedborden, vouwwand naar de aanbouw of houten plafond. De kap is van binnen kaal hout met vier spanten.
- Ingang: in het echt liggen de deuren dieper en hangt de luifel iets lager; in het model staan de deuren in de gevellijn en ligt de luifel op dakhoogte.
- Objecten op het platte dak (ca. 1 m, volgens het AHN; waarschijnlijk ventilatie of lichtkoepels) zijn weggelaten.
- Binnenindeling van de aanbouw onbekend; leeg met twee dragende spanten.
- Op foto 1 lijken de kappen van de dakkapellen forser dan in het model.

## 7. Aanpassen
Alle maten staan bovenin `gen.py` (in meters via `m()`). Na een wijziging: `python bouw_alles.py`. Het SolidCraft-bestand wordt overschreven; staat het open in de app, open het dan opnieuw.
