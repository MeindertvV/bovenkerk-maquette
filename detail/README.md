# Bovenkerk Kampen – gedetailleerd SolidCraft-model (1:100)

This is a solid "digital twin" of the church, and the basis for the LEGO version (`../lego/`). Unlike the laser-cut maquette, this model is not abstracted into 3 mm panels. It has:
- walls with real thickness, niches, and windows with tracery and glass;
- five aisles with piers, arcades and vaults;
- buttresses and pinnacles;
- the spire as a square hipped base with an octagonal needle;
- a roof turret, a stair turret, the chapel crown with balustrade, the portals, the clock and the vane.

![zuidwest](shots/zuidwest.png)

| File | Contents |
|---|---|
| `gen_detail.py` | Generator: dimensions (top of the file) → SolidCraft script |
| `bovenkerk_detail.json` | SolidCraft script (546 bodies in 18 components) |
| `bovenkerk_detail.sc` | The model in SolidCraft |
| `bovenkerk_detail.step` | STEP export |
| `bovenkerk_detail.obj` / `.mtl` | Mesh export with colours, input for the LEGO conversion |
| `materialen.json` | Material per body (natural stone, brick, slate, glass, …) |
| `MATEN.md` | All dimensions with sources, the checks, and open points |
| `bag_vergelijk.py` | Height map compared with the 3D BAG → `shots/bag_verschil.png`, `bag_vergelijk.json` |
| `foto_vergelijk.py` | Model rendered from the photo cameras (`../camera_match.json`) and laid over the photos → `shots/foto_*.png` |
| `shots/` | Views (`zuidwest`, `noordoost`, `zuidoost`, `noordwest`, `boven`), sections and comparisons |

## Rebuilding (about 2 minutes)
```bash
python detail/gen_detail.py
```
```bash
"C:\Program Files\SolidCraft\solidcraft-cli.exe" run detail/bovenkerk_detail.json --save detail/bovenkerk_detail.sc --out detail/bovenkerk_detail.obj --out detail/bovenkerk_detail.step
```
```bash
python detail/bag_vergelijk.py
```
```bash
python detail/foto_vergelijk.py
```
To test a single part, run `python detail/gen_detail.py toren spits`. This writes `detail/test.json`.
