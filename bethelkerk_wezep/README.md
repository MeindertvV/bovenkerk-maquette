# Bethelkerk Wezep – maquette 1:100 (lasergesneden bouwpakket)

De Bethelkerk (Hersteld Hervormde Gemeente Wapenveld-Wezep), Azaleastraat 4, Wezep, als bouwpakket van **95 onderdelen** uit **2 platen** multiplex of MDF van 3 mm (400 × 300 mm). Grondplaat 27 × 22 cm, hoogte 5,9 cm. Alles klemt: lijm is niet nodig.

- **Afneembare daken**: de kap van de kerkzaal (dekplaat, dakvlakken, tien dakkapellen, kapspanten) gaat er als één geheel recht af; de twee aanbouwdaken ook, elk los.
- **Interieur** naar de foto's en jouw aanwijzingen: bakstenen podium en preekstoel, wit paneel, het Leeflang-orgel met orgelbank, twee kerkenraadsbanken, 15 banken in één blok met vrije ruimte langs de zijmuren, en een deuropening naar de consistorie.
- **Gevels** aangevuld met Google Street View: pijlers en smalle ramen bij de westhoek, zuidoostpui met deur en bovenlichtband.
- **Dakkapellen aan beide lange zijden** (5 + 5).

> **Status:** alles is berekend en gecontroleerd op het model. Er is nog niets echt gesneden of gebouwd, en er is niets besteld.

## Wat zit erin
| bestand / map | wat |
|---|---|
| [rapport.html](rapport.html) | overzicht met 3D-viewer, bouwstappen, controles en vergelijking met foto's (voor eigen gebruik: de foto's zijn niet vrij gelicentieerd) |
| [rapport_zonder_fotos.html](rapport_zonder_fotos.html) | hetzelfde zonder de foto's van de echte kerk: deze kun je delen |
| [BOUWHANDLEIDING.md](BOUWHANDLEIDING.md) | stap voor stap in elkaar zetten (automatisch gemaakt uit het model) |
| [TECHNISCHE_DOCUMENTATIE.md](TECHNISCHE_DOCUMENTATIE.md) | bronnen, maten, ontwerpkeuzes, controles, wat er misging |
| `snijbestanden/` | `plaat_01..02.svg/.dxf` (rood snijden, blauw graveren), voorbeeld-PNG's, `onderdelenkaart.pdf` |
| `bestellen/` | dezelfde platen zonder gegraveerde nummers (goedkoper) + onderdelenkaart + [PRIJZEN.md](bestellen/PRIJZEN.md) |
| `bethelkerk.sc` | SolidCraft-model, gegroepeerd: Grondplaat, Kerkzaal, Aanbouw, Interieur, Daken aanbouw, Kap, Gravure |
| `bethelkerk_maquette.step` | het model als STEP |
| `screenshots/` | aanzichten, details, doorsneden, bouwstappen, explosietekeningen, foto-vergelijking |
| `bron/` | ruwe data (3D BAG, AHN4, OpenStreetMap) en `bag_lokaal.py` (doorsneden, STL voor de overlay) |
| `fotos/`, `ref_interieur/` | referentiefoto's (buiten, interieur van ReliWiki) met `fotos/bronvermelding.csv` |

## Opnieuw genereren
```powershell
pip install -r requirements.txt
python bouw_alles.py          # alles, ca. 3 minuten (SolidCraft-CLI nodig)
python bouw_alles.py --snel   # zonder screenshots en rapport
```
`bouw_alles.py` stopt als een controle faalt (overlap, montage, lijmvrij). Andere plaatdikte: zet `T` in `gen.py` op de maat die bij de proefstrook klemt.

## De scripts
| script | doet |
|---|---|
| `gen.py` | de generator: alle panelen, daken (mansard + dakkapellen), lipjes, sleuven, gravure → `panels.json`, `bethelkerk_model.json` (SolidCraft-script), `verbindingen.json`, `subassemblages.json` |
| `overlap_check.py` | overlappen, dunne stukjes, gesplitste onderdelen |
| `montage_check.py` | kan het in elkaar? (demontageplanner, met tweestapsbewegingen) |
| `vastheid_check.py` | blijft het vast zonder lijm, en zijn de daken (`afneembaar.json`) recht af te tillen? |
| `nest.py` | plaatindeling, SVG/DXF, onderdelenkaart |
| `stappen.py` | bouwstappen + explosietekeningen |
| `camera_match.py` | camerastandpunt van een foto terugrekenen en het model vanuit dat punt renderen |
| `maak_handleiding.py`, `build_rapport.py` | handleiding en rapport |
