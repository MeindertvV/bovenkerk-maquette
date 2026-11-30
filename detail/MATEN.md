# Maten en bronnen – detailmodel Bovenkerk Kampen

All dimensions are real-world values in metres. The model is built at 1:100, so 1 m becomes 10 mm in SolidCraft. Axes are the same as in `gen.py`:
- x runs from the west face of the tower to the east;
- y is positive to the north;
- z is height above ground level.

Sources:
- **BAG**: 3D BAG LoD 2.2 (AHN4, 2022), via `bron/` and `gen.py`.
- **F##**: photo number in `fotos/`.
- **Reliwiki**: https://reliwiki.nl/index.php/Kampen,_Koornmarkt_28_-_Bovenkerk
- **RM**: Rijksmonumentenregister 23053.
- **Archimon**: https://archimon.nl/overijssel/kampenbovenkerk.html
- **Toren**: https://debovenkerk.nl/de-toren/

| Element | Dimension | Source / note |
|---|---|---|
| Tower | 10.5 × 10.5; body to 40.0; four stages (0 / 11 / 20.5 / 30 / 40) | BAG; stages from Toren and RM, heights estimated from F35 and F07 |
| Tower walls | 2.0 thick, niches 0.25 deep, galm openings in stages 3 and 4, clock dials 2.6 m at 37–39.6 | F35, F07, F40 (assumption) |
| Spire | Square hipped base (55°) from 40 m, octagonal needle from 44.5 to 68.0, ball and vane to 71.5 | Shape from F35, F40 and Toren (1808, A. M. Sorg). Height is uncertain: BAG gives 63.5 (lidar misses the thin needle), popular sources give 65–75 m. 71.5 is a compromise, see "Open points" |
| Nave and choir | Half-width 5.25; eave 26.8; ridge 33.6 (52°) | BAG |
| Vault | Crown 27.0 inside, springing about 20 m, pointed vault with transverse arches | Reliwiki (27 m); shape is an approximation |
| Five aisles | Outer aisle wall 17.25 from the axis; second row of piers at 11.25; aisle eave 12.6 | BAG; RM ("five-aisled basilica") |
| Aisle roofs | Five cross gables per side, ridge 17.3, **hipped outward** | BAG; F07 |
| Transept | x 42.9–53.4; flat gable to the eave with a hipped end above; pinnacles on the corners | BAG; F07, F08, F32 |
| Portals | In the last bay **west of the transept**, extending to 23.4; eave 9.5; steep hipped roof; pointed doorway 3.8 × 8.2; blind tracery on the west side | BAG; Archimon; F40, F48 |
| Choir | Straight to x 69.4, then a 5/8 closure around x 67.2; three bays; eave gallery | BAG; F08, F26, F32 |
| Ambulatory | Outer wall ±13.5, ends at x 81.6; eave 12.6; **seven radiating chapels**, each with its own low hipped roof; balustrade (1957–72) | BAG; Reliwiki/Archimon (seven chapels, balustrade); F08, F26 |
| Stair turret | Octagonal, at the north transept / choir clerestory corner, flat top at the eave | Archimon; F47 |
| Roof turret | Open octagonal lantern with a spirelet over the crossing, to about 44 m | F07, F08, F26 |
| Annexes by the tower | x 1.5–10.5, to ±15.8; eave 4.5, hipped roof | BAG; F35, F07 |
| West doorway | Classicist, early 19th century | Toren; F35 |
| Materials | Tower and aisles: natural stone (sandstone). Clerestory and transept: brick. Choir clerestory: natural stone. Chapels: tuff. Roofs and spire: slate | Reliwiki, Archimon; colours from photos |

## Checks (`bag_vergelijk.py`, `foto_vergelijk.py`)
- **Roof height compared with the 3D BAG** (highest point per 0.5 m):
  - median deviation **0.63 m**, 90% within **2.5 m**, plan overlap (IoU) **0.95**;
  - the old maquette scores 1.72 m, 4.71 m and 0.94 on the same measures;
  - see `shots/bag_verschil.png`.
- **Photos 07, 08 and 32**: the model is rendered from the calculated camera positions and laid over the photos (`shots/foto_*.png`). Silhouette, chapel crown, transept and choir match. Photo comparison led to these corrections: stair turret flat at the top, flatter chapel roofs behind the balustrade, smaller pinnacles, and the eave gallery on the choir.

## Open points
- **Tower lean.** The highest BAG points of the spire are about 3.8 m west of the tower centre. This may be the known westward lean (about 3 m in 1684; the tower was re-founded in 2017) or a lidar artefact. The model is upright for now. `Z_*` and a possible lean can be adjusted at the top of `gen_detail.py`.
- **Spire height.** There is no authoritative figure. The value used is 68 m (ball) / 71.5 m (vane).
- **Interior.** The vaults are pointed vaults without lunettes, so the upper part of the clerestory windows sits behind the vault. Furniture, organ and painting are not modelled.
