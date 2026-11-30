# Bovenkerk Kampen – lasergesneden maquette 1:300

Een bouwpakket van de Bovenkerk (Sint-Nicolaaskerk) in Kampen, voor **3 mm multiplex** en een lasersnijder. De onderdelen klikken niet, maar **passen in elkaar** met lipjes, sleuven en vingerverbindingen, en blijven **zonder lijm** vastzitten (nagerekend). Ontworpen en gecontroleerd in **SolidCraft**, op basis van gemeten 3D-data (3D BAG) en foto's.

**Begin met [rapport.html](rapport.html)**: een overzicht voor iedereen, met foto's, een interactief 3D-model (bouwstappen afspelen, uit elkaar halen, doorsnede), de controles en de vereenvoudigingen.

![Bovenkerk maquette](screenshots/01_zuidwest.png)

| | |
|---|---|
| schaal | 1:300 |
| afmetingen | 284 × 168 mm (grondplaat), 238 mm hoog (top van het kruis) |
| onderdelen | 99 (3 mm) + 42 maaswerk-inzetjes (1 mm, optioneel) + 1 proefstrook |
| materiaal | 3 platen 3 mm, 400 × 300 mm + 1 plaatje 1 mm, 200 × 150 mm (maaswerk) |
| doorkijk | arcades tussen middenschip en zijbeuken, open spanten, doorkijk door de viering |
| controle | 0 overlap, elk lipje heeft een sleuf, geen strookjes < 1,2 mm, **montage nagerekend: past in elkaar** |

## Snel aan de slag
1. Bekijk [rapport.html](rapport.html) en lees de **[BOUWHANDLEIDING.md](BOUWHANDLEIDING.md)**.
2. Snijd eerst de **proefstrook** (op plaat 2) om je plaatdikte te controleren.
3. Snijd `snijbestanden/plaat_01..03.svg` (of `.dxf`): **rood = snijden, blauw = graveren**. Optioneel `snijbestanden_maaswerk/plaat_01.svg` uit 1 mm.
4. Bouw eerst de **subassemblages** in de hand, daarna de 7 bouwstappen. Maaswerk klem je vooraf in de ramen van de platliggende muren.

## Inhoud van deze map
| pad | inhoud |
|---|---|
| [rapport.html](rapport.html) | rapport met foto's, 3D-viewer, resultaten en vereenvoudigingen. Alle afbeeldingen, 50 foto's en het 3D-model zitten in het bestand zelf (20 MB), dus je kunt het los doorsturen. Internet is alleen nodig voor de 3D-viewer (three.js). Eindigt met *Model naast de echte kerk*: foto en model naast elkaar, een tabel met verschillen, en dezelfde foto's exact over elkaar met een schuif |
| [BOUWHANDLEIDING.md](BOUWHANDLEIDING.md) | snijden, subassemblages, bouwstappen met onderdelen per stap |
| [TECHNISCHE_DOCUMENTATIE.md](TECHNISCHE_DOCUMENTATIE.md) | bronnen, maten, werking van de scripts, controles, aanpassen |
| `bestellen/` | **bestelklare versie** (zonder nummers) + `onderdelenkaart.pdf`, proefstrook en `PRIJZEN.md` (prijsopgave Het Laser Lokaal: € 50,53 incl. btw, excl. verzending) |
| `snijbestanden/` | 3 platen 3 mm (`.svg`, `.dxf`, voorbeeld-`.png`) |
| `snijbestanden_maaswerk/` | maaswerk op 1 mm |
| `onderdelenlijst.csv`, `onderdelenlijst_snijbestanden_maaswerk.csv` | nummer, naam, plaat en maat van elk onderdeel |
| `bovenkerk.sc` | het SolidCraft-model: alle onderdelen, gegroepeerd in componenten (*Bouwpakket 3 mm* met grondplaat, toren, kern, transepten, zijbeuken, portalen, kooromgang en daken; daarnaast *Maaswerk 1 mm (optioneel)*), één body per onderdeel |
| `bovenkerk_maquette.step` | het model als STEP (met maaswerk) |
| `fotos/` | 50 foto's van de echte kerk (Wikimedia Commons, vrije licenties) met `bronvermelding.csv` (maker, licentie, link) |
| `screenshots/` | aanzichten, doorsneden, details, 3D BAG-vergelijking, bouwstappen (`stap_*`), explosietekeningen (`sub_*`) |
| `rapport/` | 3D-model (`.glb`) en afbeeldingen voor het rapport |
| `bron/` | 3D BAG- en OSM-data plus de analysescripts waarmee de maten zijn bepaald |
| `controle/` | 3D BAG als STL op schaal, overlay- en interference-script voor SolidCraft |
| `montage.json`, `subassemblages.json`, `bouwstappen.json` | berekende bouwvolgorde, groepen en stappen |

### Scripts
| script | doet |
|---|---|
| `bouw_alles.py` | **alles opnieuw bouwen** na een wijziging (generator → controles → SolidCraft → plaatjes → snijbestanden → rapport) |
| `gen.py` | **generator**: maten → panelen, daken, arcades, ramen, lipjes en sleuven; SolidCraft-scripts; subassemblages |
| `maaswerk.py` | ontwerp van het maaswerk (gebruikt door `gen.py`) |
| `overlap_check.py` | controle op overlap (ook maaswerk), dunne stukjes en losse delen |
| `vastheid_check.py` | **lijmvrij-controle**: hangt elk onderdeel via klemverbindingen aan de grondplaat (of zit het opgesloten)? |
| `montage_check.py` | **montagecontrole**: rekent na of alles echt in elkaar kan, en in welke volgorde en richting |
| `stappen.py` | bouwstappen + screenshots + explosietekeningen |
| `nest.py` | plaatindeling, SVG/DXF, onderdelenlijst |
| `maak_handleiding.py` | schrijft BOUWHANDLEIDING.md uit de actuele gegevens |
| `camera_match.py` | rekent het standpunt van een foto terug (ijkpunten + cameramodel) en rendert het model vanuit precies die camera (`screenshots/match_*.png`) |
| `build_rapport.py` | schrijft rapport.html |

## Opnieuw genereren
Nodig: Python 3.10+ en SolidCraft (voor het model en de plaatjes). Alles in één keer, ca. 10 minuten:
```bash
python bouw_alles.py
```
Of stap voor stap:
```bash
pip install -r requirements.txt
```
1. Panelen en SolidCraft-scripts genereren (pas eerst eventueel `T`, de plaatdikte, aan in `gen.py`):
```bash
python gen.py
```
2. Controleren: moet melden *0 overlappende paren* en *0 dunne stukjes*:
```bash
python overlap_check.py
```
3. Bouwstappen indelen en de montage narekenen: moet eindigen met *Alles kan in elkaar*:
```bash
python stappen.py --alleen-indeling
```
```bash
python montage_check.py
```
4. Model opbouwen in SolidCraft (bouwpakket + maaswerk, gegroepeerd):
```bash
"C:\Program Files\SolidCraft\solidcraft-cli.exe" run bovenkerk_model.json --save bovenkerk.sc
```
5. Plaatjes van de bouwstappen en explosietekeningen (duurt een paar minuten):
```bash
python stappen.py
```
6. Snijbestanden (3 mm en maaswerk 1 mm):
```bash
python nest.py
```
```bash
python nest.py 200 150 maaswerk.json snijbestanden_maaswerk 1
```
7. Handleiding en rapport bijwerken. Exporteer voor het rapport eerst `rapport/bovenkerk.glb` uit SolidCraft (zie TECHNISCHE_DOCUMENTATIE.md §7):
```bash
python camera_match.py --render
```
```bash
python maak_handleiding.py
```
```bash
python build_rapport.py
```

## Bronnen
- 3D BAG (TU Delft / 3DGI), pand 0166100000016074 en 0166100000016070 – https://3dbag.nl
- OpenStreetMap, way 267858645 – © OpenStreetMap-bijdragers (ODbL)
- Foto's: Wikimedia Commons, *Exterior of Bovenkerk, Kampen* (o.a. G. Lanting, CC BY-SA 4.0), als referentie en in het rapport (met naamsvermelding)
- Rijksmonumentenregister nr. 23053; Wikipedia *Bovenkerk (Kampen)*; Archimon
