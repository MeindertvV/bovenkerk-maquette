# Technische documentatie

Hoe het bouwpakket is gemaakt, hoe de generator werkt, hoe het is gecontroleerd en hoe je het aanpast.

## 1. Werkwijze in het kort
1. **Meten**: plattegrond en hoogtes uit de 3D BAG (LoD 2.2), vorm en details uit foto's (`bron/`).
2. **Genereren** (`gen.py`): elk onderdeel wordt een vlak 2D-paneel met een plek in 3D. Daken worden berekend als snijdende dakvlakken. Lipjes worden op randen gezet, en sleuven worden automatisch uitgesneden waar een lipje door een ander paneel steekt.
3. **Bouwen in SolidCraft**: `bovenkerk_model.json` maakt per paneel een schets met precies die contour en extrudeert die 3 mm. Elk onderdeel is een eigen body in `bovenkerk.sc`.
4. **Controleren**: interference-check in SolidCraft, een eigen overlapcontrole (`overlap_check.py`) en vergelijking met het 3D BAG-model.
5. **Uitslaan** (`nest.py`): onderdelen draaien en spiegelen, op platen verdelen, en SVG + DXF schrijven.

## 2. Bronnen en gemeten maten
| bron | wat |
|---|---|
| [3D BAG](https://3dbag.nl/en/viewer), pand `0166100000016074` (kerk) en `0166100000016070` (toren) | LoD 2.2-dakmodel uit AHN4-hoogtedata (2022). Ruwe data in `bron/data/bag_area.json` |
| [OpenStreetMap](https://www.openstreetmap.org/way/267858645) | ligging, BAG-nummer, rijksmonument 23053 (`bron/data/osm_bk.json`) |
| [Wikimedia Commons](https://commons.wikimedia.org/wiki/Category:Exterior_of_Bovenkerk,_Kampen) | foto's: achtkantige spits, hoge koorsluiting, balustrade op de kooromgang, dwarskapjes op de zijbeuken |
| [Rijksmonumentenregister 23053](https://monumentenregister.cultureelerfgoed.nl/monumenten/23053), [Wikipedia](https://nl.wikipedia.org/wiki/Bovenkerk_(Kampen)), [Archimon](https://archimon.nl/overijssel/kampenbovenkerk.html) | indeling: vijfbeukig schip, transept, koor met kooromgang en kapellenkrans, toren met vier geledingen |

`bron/bag_view.py` legt een lokaal assenstelsel langs de lengteas van de kerk. `bron/bag_plan.py` meet daarin hoogteprofielen op (o.a. `bron/bag_plan.png`, `bron/bag_views.png`). Gebruikte maten (werkelijk, in m; x = afstand vanaf de westgevel van de toren):

| element | maat |
|---|---|
| toren | 10,5 × 10,5; romp 40; spitsvoet 55° tot ca. 44,5; naald tot 68 (3D BAG: 63,5, de laser mist de dunne top; zie `detail/MATEN.md`) |
| middenschip / koor | halve breedte 5,25; goot 26,8; nok 33,6 (helling 52°); x 10,5 → 67,2 + koorsluiting 5/8 |
| zijbeuken | buitenmuur op 17,25 uit de as; goot 12,6; 5 dwarskapjes met nok 17,3 |
| transept | x 42,9 → 53,4; tot de zijbeukmuren; goot en nok gelijk aan het schip |
| portalen | laatste travee, verlengd tot 23,4 uit de as |
| kooromgang + kapellen | ±13,5 uit de as; goot 12,6; einde x 81,6; 7 kapelvlakken |
| bijgebouwen bij toren | hoogte 5, tot 15,8 uit de as |

Schaal 1:300 → `m(v) = v × 10/3` mm.

## 3. Assenstelsel van het model
- **x** = lengteas, van west (toren, x = 0) naar oost (koor); **y** = noord positief; **z** = omhoog, 0 = bovenkant grondplaat.
- Eenheid mm (maquette).

## 4. Opbouw van `gen.py`
### Paneel (`Panel`)
Een paneel heeft een oorsprong `O`, twee eenheidsvectoren `u`, `v` in het vlak, normaal `n = u × v` en een 2D-contour (shapely-polygoon) in (u, v). Het hout loopt van het vlak tot 3 mm in richting `n`, net als bij een SolidCraft-extrusie.
- **Muren**: buitenvlak op de muurlijn, `n` wijst naar binnen.
- **Dakvlakken**: onderkant op het dakvlak, `n` wijst naar buiten en omhoog.
- **Platen** (grondplaat, platte daken): horizontaal, `n` = +z.

### Daksystemen
Een daksysteem is een plattegrond (`foot`) plus dakvlakken (`Plane`: gootlijn + helling). Binnen één systeem is het dak het **minimum** van de vlakken; zo ontstaan noks, hoeken en de koorsluiting vanzelf.
- `SYS_N`: schip + koor + 3 vlakken van de koorsluiting.
- `SYS_T`: transept.
- `SYS_AN` / `SYS_AS`: per zijbeuk één systeem **per travee**. Een zaagtand is niet convex, dus het minimum over alle travees zou verkeerd uitkomen.
- `SYS_VOET` en `SYS_NAALD`: spits met twee hellingen. De naald loopt binnen de voet door tot op de dekplaat; de voetvlakken eindigen tegen de buitenkant van de naald (`SYS_NAALD_TOP`), net als een dwarsdak op een hoofddak.

Het **hoofddak loopt door** over de viering (`roof_panels(SYS_N)` zonder `other`; alleen het overstek boven de transeptarmen is weggeknipt via `SYS_N["clip"]`). Het transeptdak (`SYS_T`, met twee **schilden** `P_TSN`/`P_TSZ` aan de uiteinden) wordt geknipt tegen de **bovenkant** van het hoofddak (`SYS_N_TOP`: dezelfde vlakken, `T/cos α` hoger), zodat het er netjes op aansluit. De transeptgevel is vlak tot de goot; een klein **schildspantje** per arm draagt het schild en houdt het vast. De bijgebouwen hebben een **lessenaarsdak** (15°, hoog tegen de toren), dat door de westmuur wordt vastgehouden.

**Kilgoten zonder overlap**: een plaat van 3 mm die schuin in een kilgoot loopt, steekt met zijn bovenkant door de buurplaat. Daarom moet elk dakvlak met **onder- én bovenkant** boven zijn eigen stuk plattegrond blijven. Technisch: de toegestane plattegrond wordt ook verschoven met `−T·N_xy` en daarmee gesneden. Bij noks en hoeken kost dat niets; bij kilgoten ontstaat een klein V-groefje.

### Spanten en gevels
Spanten en gevels worden afgekapt onder de dakvlakken (`clip_below`, `clip_below_systems`). Daarbij wordt naar beide zijden van de plaat gekeken. De randen die precies op een dakvlak vallen, krijgen automatisch lipjes (`auto_top_tabs`), maar alleen waar het paneel ongeveer loodrecht op het dak staat. Op schuine randen schuift het lipje naar boven, zodat er bij de goot of kilgoot genoeg hout overblijft.

### Lipjes en sleuven
- `add_edge_tabs` zet lipjes op een rand, of vingerverbindingen (`fingers=True`) op hoeken.
- Muren en spanten die op de grond staan, krijgen onderlipjes in de grondplaat, behalve onder deuren en ramen.
- **Automatische sleuven**: voor elk lipje wordt het 3D-blokje (lipje × 3 mm) geprojecteerd op elk ander paneel. Wat binnen dat paneel valt (de convexe romp van het blokje, afgekapt tot de plaatdikte) wordt eruit gesneden. Bij een schuine doorsteek wordt de sleuf zo vanzelf iets groter.
- Een lipje dat nergens in steekt, wordt weggelaten en gemeld ("los lipje").
- Uitzondering: het spitskruis (kern A en B) heeft halverwege inkepingen in plaats van sleuven.

### Ramen en arcades (doorkijk)
`window()` snijdt spitsboogramen (gelijkzijdige boog) uit op wereldcoördinaten. Spanten staan bewust op travee-grenzen en de ramen in het midden van de travee, zodat lipjes nooit in een raam vallen. Zijlipjes van spanten zitten onder de 45 mm (onder de lichtbeukramen).

`arcade()` maakt grote spitsbogen met een dorpel van 4 mm (`ARC_Z0`), zodat muren in één stuk blijven en onderlipjes in de dorpel passen:
- **lange muren**: per travee een arcade naar de zijbeuk, een hoge boog naar het transept (viering) en arcades van het koor naar de kooromgang (`CHOIR_ARC`). `shrink()` houdt elke boog minstens 2,5 mm van alle sleuven.
- **spanten** (schip, transept, zijbeuk, kapellen): open bogen; de poten blijven minstens 5 mm breed.
- **koorsluiting** en **transeptmuren**: bogen naar de kooromgang en de zijbeuken.

### Maaswerk (`maaswerk.py`)
Elk raam (behalve galmgaten en deuren) krijgt een stuk van `T_MAAS` = 1 mm. Met `MAASWERK_KLEM = True` (standaard) is het een **klemstuk** in de raamopening, gelijk met de buitenkant van de muur. `nest.py` snijdt de buitenrand `KLEM` = 0,12 mm groter, zodat het klemt. Met `MAASWERK_KLEM = False` komt de oude variant terug: tegen de binnenkant, met een plakrand van `RAND` = 3 mm, uitgespaard rond spanten en lipjes (na de sleuven berekend door alle onderdelen te bemonsteren). Dat is een lijmvariant. In de montage- en lijmvrij-controle hoort het maaswerk bij zijn muur. Het patroon is recursief: een middenstijl maakt twee lancetten, en in de kop komen een oculus (met vierpas als die groot genoeg is) en zwikvensters. Ramen ≥ 15 mm breed krijgen diepte 2 (vier lancetten). Stijlen `BAR` = 0,8 mm. Uitvoer: het maaswerk zit in hetzelfde SolidCraft-script, plus `maaswerk.json`.

### Uitvoer
- `bovenkerk_model.json`: SolidCraft-script (per paneel `sketch.create` → `sketch.line` → `sketch.finish` → `solid.extrude`, daarna `appearance.assign`).
- `panels.json`: alle panelen (code, naam, oorsprong, assen, contour) voor de controle- en uitslagscripts.
- `maaswerk.json`: het maaswerk (voor controles en snijbestanden).
- **Groepering**: aan het eind van `bovenkerk_model.json` worden componenten gemaakt (`component.create`) en de bodies erin geplaatst (`browser.reparent`): *Bouwpakket 3 mm* met de deelcomponenten Grondplaat, Toren, Bijgebouwen, Kern schip en koor, Transept noord/zuid, Zijbeuk noord/zuid, Portaal noord/zuid, Kooromgang en Daken, en daarnaast *Maaswerk 1 mm (optioneel)*. Namen en posities van de onderdelen veranderen daardoor niet. In SolidCraft kun je zo per groep tonen of verbergen.
- `subassemblages.json`: welke onderdelen samen een subassemblage vormen.

### Belangrijke parameters (bovenin `gen.py`)
| parameter | betekenis | standaard |
|---|---|---|
| `T` | plaatdikte (en dus sleufbreedte) | 3.0 mm |
| `OVH` | dakoverstek | 2.0 mm |
| `S` | schaal (mm per meter) | 10/3 (1:300) |
| `Z_*`, `X_*`, `Y_*` | gemeten maten (in meters via `m()`) | zie §2 |
| `N_BAYS` | aantal travees zijbeuk | 5 |

Andere schaal: zet `S` op bijvoorbeeld `5.0` voor 1:200. `T` blijft dan 3 mm, dus de muren worden naar verhouding dunner. Bij 1:200 worden de onderdelen 1,5× zo groot; geef `nest.py` dan grotere platen mee.

## 5. Controles
| controle | hoe | resultaat |
|---|---|---|
| geen overlap | `overlap_check.py`: bemonstert elk paneel (raster 0,4 mm, 3 lagen) en test of punten strikt (>0,05 mm) in een ander paneel liggen. Getest met expres verschoven onderdelen (0,5 mm muur, 1 mm spant), die werden gevonden | **0 overlappende paren** |
| interference in SolidCraft | `controle/interf.json` (`inspect.interference`) | Vond eerst echte fouten (kilgoten, spantpositie, spitskruis), die zijn opgelost. Daarna alleen nog rakende vlakken (< 0,003 mm³), plus enkele paren die de rekenkern zelf niet kon doorrekenen of verkeerd uitrekende bij precies rakende vlakken. Die zijn met `overlap_check.py` nagelopen |
| elk lipje heeft een sleuf | melding in `gen.py` | 0 losse lipjes |
| geen dunne strookjes | `overlap_check.py`: morfologische opening van 1,2 mm | 0 |
| geen losse stukjes | `overlap_check.py` | 0 gesplitste onderdelen |
| vorm klopt met werkelijkheid | 3D BAG als doorschijnende STL over het model (`controle/overlay.json`) | goede overeenkomst (screenshots 09, 10) |
| plaatindeling | onderdelen ≥ 1 mm uit elkaar en binnen de plaat | in orde |
| maaswerk | overlap meegenomen (dikte 1 mm); elk inzetstuk één samenhangend stuk | 0 overlap, 0 losse eilandjes |
| **kan het in elkaar?** | `montage_check.py` (zie §5a) | **ja**: 10 subassemblages + 7 bouwstappen |

### 5a. Montagecontrole (`montage_check.py`)
Een lipje door een gesloten sleuf laat maar één bewegingsrichting toe (langs de normaal van de sleufplaat). Een onderdeel met lipjes in verschillende richtingen past daarom niet meer als zijn buren al staan. De controle rekent dat echt na via **demontage-planning**:
1. Begin met het complete model.
2. Zoek een onderdeel (of subassemblage) dat langs een rechte lijn helemaal vrij kan wegschuiven. Kandidaatrichtingen zijn ±x, ±y, +z en de normalen van het onderdeel en zijn buren.
3. Botsingstest: punten op het onderdeel (raster 0,8 mm + randpunten, 3 lagen) schuiven in stappen van 0,5 mm; een punt dat meer dan 0,1 mm in een ander onderdeel komt, is een botsing.
4. Herhaal tot alleen de grondplaat over is. De omgekeerde volgorde is dan een geldige bouwvolgorde (`montage.json`), en die moet aansluiten op `bouwstappen.json`.

Elke subassemblage wordt ook apart gecontroleerd (in de hand, zonder grondplaat, alle richtingen toegestaan).

**Uitkomst van de eerste versie**: 63 onderdelen zaten vast. Aangepast:
- **Subassemblages** (toren, kern, transeptarmen, zijbeuken, portalen, bijgebouwen) worden in de hand gebouwd en daarna recht omlaag op de grondplaat gezet.
- **Lipjes tussen subassemblages vervallen** (transeptmuur → lange muur, zijbeuk → lange muur/transept, portaal → zijbeuk, bijgebouw → toren/zijbeuk, kooromgang → transept, kapelspant → kooromgang). Elke subassemblage klemt met haar eigen onderlipjes in de grondplaat, dus het geheel blijft zonder lijm staan.
- **Zijbeukdakjes zonder lipjes**: in een kilgoot wijzen de normalen van twee dakvlakken naar elkaar toe, en ook de zaagtandmuur blokkeert de normaalrichting. Door de kilgoot-bijsnijding (§4) zakken de vlakken wel verticaal botsingsvrij op hun plek.
- De kooromgang-spanten zijn vervallen; het raam achter het portaal is weggelaten.

### 5c. Lijmvrij (`vastheid_check.py`)
Eis: het pakket blijft **zonder lijm** in elkaar. Een onderdeel zit vast als het via **klemverbindingen** (lipje in sleuf, vingers, kruisinkeping) aan de grondplaat hangt, of als het in het complete model **nergens heen kan**.
- `gen.py` schrijft `verbindingen.json`: elk paar onderdelen waarvan een lipje in de ander steekt (plus de kruisinkepingen). Het maaswerk staat in `verbindingen_maaswerk.json`.
- De controle maakt hiervan een graaf. Groepen die niet aan de grondplaat hangen, worden met al het andere aanwezig getest op een vrije uitweg (zelfde botsingstest als de montageplanner).
- **Eerste uitkomst: 69 van de 149 onderdelen los.** De zijbeukdakjes (geen lipjes), de hele spits (het spitskruis had nooit lipjes in de dekplaat) en het maaswerk (lijm).
- **Oplossing**: het spitskruis kreeg lipjes in de dekplaat. De zijbeukdakjes kregen **verticale lipjes** uit de zaagtandmuur (dezelfde richting als waarin het dakje op zijn plek zakt, dus geen blokkade). Het maaswerk werd een klemstuk in de opening.
- **Uitkomst nu: 149 van 149 vast**, en de montagecontrole blijft in orde.

### 5b. Spaarzame binnenkant (`SPAARZAAM = True`)
Spanten zijn alleen nodig waar ze iets doen: de lange muren op afstand houden, een dakvlak ondersteunen of het met lipjes op zijn plek houden. Met `SPAARZAAM = True` (standaard) blijven er 10 van de 21 over:

| spanten | was | nu |
|---|---|---|
| middenschip + koor | 9 | 5 (tegen de toren, midden schip, beide kanten van de viering, bij de koorsluiting) |
| transept | 4 | 2 (één per arm, halverwege) |
| zijbeuk (zaagtand) | 2 | 0 (de dakjes rusten op de buitenmuur en klemmen met een verticaal lipje) |
| kapellen | 3 | 0 (het kooromgangdak rust op de buitenmuren en klemt om het koor) |
| koorsluiting | 3 | 3 |

Effect: 110 → 99 onderdelen, hout 2101 → 1911 cm² (−9 %), snijlijn 36,7 → 30,5 m (−17 %). Overlap-, dunte- en montagecontrole blijven in orde. Met `SPAARZAAM = False` komt de oude variant terug.

Let op: de controle gaat uit van starre onderdelen en exacte maten. In de praktijk geven kerf en een beetje buigen extra speling.

## 6. Snijbestanden (`nest.py`)
- Elk onderdeel wordt in de stand gedraaid met de kleinste omhullende rechthoek, en daarna met MaxRects (`rectpack`) op zo weinig mogelijk platen gelegd. Rand 5 mm, tussenruimte 2,5 mm.
- Onderdelen waarvan de **buitenkant naar boven** zou liggen (dakvlakken, platte daken), worden gespiegeld. Daardoor komen gravure en brandaanslag aan de binnenkant.
- **Gevelgravure** (`Panel.gravure`, lokale polygonen op de buitenkant c=0): de torenmuren hebben per zijde twee verdiepingen met drie spitsbogen; de middelste is open (galmgat), de buitenste twee zijn alleen gegraveerd, plus een gegraveerde wijzerplaat. `nest.py` spiegelt onderdelen met gravure zodat de buitenkant boven ligt en tekent de gravure blauw (ook met `--zonder-nummers`; daar komt dan geen nummer op). In SolidCraft staat de gravure als dunne donkere lijnen (0,06 mm) in de component *Gravure*.
- **Spits met twee hellingen**: vier voetvlakken (55°) en vier naaldvlakken (ca. 84°) om een kruis van twee kernen. De kernen hebben vleugels onder de voetvlakken; die steken door een inkeping onderin de naaldvlakken. Elk vlak klemt met één lipje op een kern.
- **Kruis op de spits**: kern A loopt door tot de top en heeft de punt van de naald en het kruisje in zijn omtrek; de naaldvlakken zijn bovenaan open (4 mm) zodat kern A erdoor steekt. De kruisinkeping is daarom omgedraaid (A van onder, B van boven). Twee vinnetjes (`spits punt N/Z`) met een lipje in kern A maken de punt ook dwars taps.
- Gravure: onderdeelnummer op het ruimste punt binnen het onderdeel (`polylabel`), alleen als er plek is.
- Lagen: SVG rood/blauw/groen; DXF-lagen `SNIJDEN` en `GRAVEREN`.
- `python nest.py 600 400` maakt een indeling voor grotere platen.

## 7. Screenshots (`screenshots/`)
| bestand | inhoud |
|---|---|
| 01–05 | aanzichten zuidwest, noordwest, zuid, oost, boven |
| 06, 07 | horizontale doorsnede (z = 100 mm) en lengtedoorsnede: spanten en spitskruis binnenin |
| 08 | detail viering: kilgoten en koorsluiting |
| 09, 10 | vergelijking met 3D BAG (rood, doorschijnend) |
| 11–14 | details: portaal, maaswerk transept, kooromgang, doorkijk zijbeuk |
| stap_1–8 | bouwstappen; nieuwe onderdelen oranje (`stappen.py`) |
| sub_* | explosietekeningen van de subassemblages (onderdelen verschoven langs hun montagerichting) |

### Rapport (`build_rapport.py`)
`rapport.html` bevat het 3D-model ingebed (base64), zodat het zonder webserver opent. Het model komt uit `rapport/bovenkerk.glb`, een export uit SolidCraft:
```bash
"C:\Program Files\SolidCraft\solidcraft-cli.exe" run export_glb.json --in bovenkerk.sc
```
waarbij `export_glb.json` = `{"commands":[{"command":"file.export","params":{"path":"rapport/bovenkerk.glb","format":"glb"}}]}`. De viewer (three.js via jsDelivr) leest per onderdeel de bouwstap en montagerichting uit `bouwstappen.json` en `montage.json`.

Alles in één keer opnieuw bouwen (generator, controles, SolidCraft, plaatjes, snijbestanden, rapport): `python bouw_alles.py` (ca. 10 min; `--snel` slaat de plaatjes over).

Een screenshot maken van een ander standpunt:
```bash
"C:\Program Files\SolidCraft\solidcraft-cli.exe" snapshot --in bovenkerk.sc --out mijnbeeld.png --camera "{\"target\":[135,0,70],\"yaw\":-0.75,\"pitch\":0.45,\"distance\":560}" --width 1400 --height 900 --no-axes
```

### Model en foto over elkaar (`camera_match.py`)
Voor een vergelijking in één oogopslag moet het model vanuit precies dezelfde camera worden gerenderd als de foto.
1. **Camera van SolidCraft nagemeten** met een testscène met gekleurde blokjes: `camera = target + distance·(−sin yaw·cos pitch, −cos yaw·cos pitch, sin pitch)`, met een verticale beeldhoek `fov` en het beeldmidden als hoofdpunt. Voorspelling en render verschillen minder dan 1 px.
2. **IJkpunten**: per foto 4–6 punten die in model én werkelijkheid hetzelfde zijn (top van de spits, top van het koordak, hoeken van transept of portaal). Elementen die in het model anders zijn, zoals de transepttop of een kapelvlak dat niet op de as ligt, zijn bewust níet gebruikt.
3. **Terugrekenen**: kleinste-kwadratenfit (scipy, robuust tegen uitschieters) van camerapositie, yaw, pitch en fov. Randvoorwaarden: ooghoogte 1,6 m, geen kanteling. Vele startpunten rond de kerk.
4. Render met de foto-afmetingen; het rapport legt ze over elkaar met een schuif of doorschijnend.

Resultaat: mediane afwijking 10–14 px op 1280 px (foto's 32, 08, 07). Bevindingen: het echte transept heeft een vlakke gevel met afgewolfd dak, de echte portalen zijn veel groter, en de echte spits is hoger dan de 63,5 m van de 3D BAG (die mist de dunne top). De spits is daarom aangepast: twee hellingen en een top op 68 m. Het ijkpunt "top van de spits" is de bol op de naaldpunt (`Z_SPITS` in `camera_match.py`).

## 8. Bekende vereenvoudigingen en ideeën
- Spits: twee hellingen zoals in het echt (voet 55°, naald ca. 84°), maar vierzijdig (werkelijk achtkantig). Naaldvlakken van 3 mm kunnen niet tot de punt doorlopen: boven 182 mm vormt kern A de punt, met twee vinnetjes dwars erop (`spits punt N/Z`) tot 201 mm; daarboven is de punt van het westen en oosten gezien een latje van 3 mm. De hoogte (68 m) is een schatting; bronnen noemen 65–75 m.
- Transept: werkelijk vlakke gevel met afgewolfd dak; portalen werkelijk hoog met grote deur.
- Dwarskapjes zijbeuken met puntgevel; werkelijk met een schild naar buiten.
- Kapellenkrans als veelhoek met plat dak en balustrade; de kapdakjes achter de balustrade ontbreken.
- Binnenkant: arcades en open spanten geven doorkijk, maar pijlers, gewelven en de tweede rij kolommen van het vijfbeukige schip zijn niet uitgewerkt.
- Transept-, zijbeuk-, portaal- en kooromgangnaden hebben geen lipjes onderling (zie §5a); ze worden op hun plek gehouden door de grondplaat.
- Geen steunberen, traptoren bij het noordtransept of tracering. Steunberen zouden kunnen als losse strookjes met lipjes in de muur.
- Portaalgevel (foto 40/48): het raam begint pas op 4,2 m (glas boven de deur, open). De spitsboog-omlijsting (3,6 m breed) en de dubbele deur (2 vleugels van 1,15 m, 3,8 m hoog) zijn gegraveerd. Daardoor staat er nu op alle drie de platen blauw (lijngraveren).

## Interieur van de spanten
Volgens de interieurfoto's (RCE, Commons; `fotos/interieur/`) heeft de kerk stenen spitsboog-kruisribgewelven die hoog aanzetten, met per travee een houten trekbalk. `gewelfspant()` geeft elk schip- en transeptspant dat profiel: twee schalken van `SCHALK` = 2,5 mm langs de muren, een trekbalk van `BALK` = 2,2 mm op `Z_AANZET` = 18,5 m, en daarboven de open spitsboog (gelijkzijdig). Er komen geen onderdelen bij; alleen de uitsparing verandert.

## Uurwerk
`wijzerplaat()` graveert per torenzijde een vierkante plaat met cijferring, 12 uurstreepjes (dikker op 12-3-6-9) en wijzers op 10:10 (naar foto 21).
