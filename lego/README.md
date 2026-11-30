# Bovenkerk Kampen in LEGO – drie detailniveaus

This is generated from the detailed SolidCraft model (`../detail/`). The model is converted into a grid of studs × plate heights (one colour per cell, taken from the material). From that grid, real stones are laid with joints that alternate per layer, slopes on the roofs and a baseplate underneath. Each level is then checked: no overlap, and every stone is attached to the baseplate through studs.

**Viewing:** open `viewer.html` (3D, level switch, build-up slider, parts list).

The viewer needs internet for three.js. Some browsers block local files; in that case, start a local server from the project folder:
```bash
python -m http.server 8765
```
Then open http://localhost:8765/lego/viewer.html.

| Level | Scale | Size (L × W × H) | Parts | Estimate* | Not stud-connected |
|---|---|---|---|---|---|
| Micro | 1:800 | 11 × 7 × 8 cm | 115 | ± € 6 | 0 |
| Midi | 1:400 | 22 × 14 × 18 cm | 673 | ± € 36 | 0 |
| Minifig | 1:42 | 205 × 124 × 165 cm | 105,954 | ± € 7,100 | 1,906 (1.8%) |

\* Rough estimate based on an average price per stud. The real price comes from BrickLink after you upload the Wanted List.

**What each level contains:**
- **Micro** is solid, with slopes on the roofs and the tower/spire as stacked steps.
- **Midi** is hollow (walls one stud thick) with dark windows.
- **Minifig** has a real interior: piers, arcades, rib vaults, tie beams, the organ and the choir screen. Windows are trans-clear stones with white tracery.

The 1,906 stones at Minifig scale are only attached at the side: tie beams, small vault pieces, the roof turret, the spire ball, and clock dials. A real build needs SNOT brackets or glue for these. Tick "Stenen zonder nopverbinding rood maken" (mark stones without stud connection in red) in the viewer to see where they are.

## Files (`uit/`)
| File | For |
|---|---|
| `bovenkerk_<niveau>.mpd` | LDraw model. Opens in BrickLink Studio, LeoCAD (free) or LDCad. Has one build step per layer, so Studio can generate building instructions from it |
| `onderdelen_<niveau>.csv` | Quantity, part, name, colour (LDraw and BrickLink codes) |
| `bricklink_<niveau>.xml` | **BrickLink Wanted List**. On BrickLink, go to *Want → Upload* to buy everything in one go |
| `rebrickable_<niveau>.csv` | Parts list for Rebrickable (*My LEGO → Parts lists → Import*) |
| `viewer_<niveau>.json` | Data for the viewer |
| `samenvatting.json` | Totals per level |

## Scripts
| Script | Does |
|---|---|
| `bouw_lego.py` | Rebuilds everything: all levels plus `viewer.html` (about 1 minute). `--alleen-viewer` rebuilds only the viewer |
| `voxel.py` | Converts the OBJ into a grid of studs/plates with a material per cell |
| `legger.py` | Level rules, laying stones, slopes, support, bridge plates, checks, and output |
| `onderdelen.py` | Parts and colours (material → LEGO colour). Change colours here |
| `debug_render.py`, `diag_los.py` | Quick check image and an analysis of loose stones |

To change a level (scale, solid or hollow, windows), edit `NIVEAUS` in `legger.py`. For example, `scale=60` gives a more compact minifig version.

## Limitations
- **Colour availability:** the combination of part and colour has not been checked against the BrickLink catalogue. Common colours are used (Tan, Reddish Brown, Dark Bluish Gray, …), but a rare combination may be hard to get, such as some 1×1 stones in Pearl Gold. BrickLink shows this when you upload the list.
- **Slopes:** only *Slope 45 2×1* on the roof edges. There are no corner pieces, and the ridges are made of stones.
- **Stone sizes:** many 1×1 stones and plates where shapes are irregular. Stone selection is "largest that fits first", not optimised for price.
- **Ornament:** pinnacles, tracery and the spire are only as fine as the grid allows. At Micro and Midi, windows are dark stones.
