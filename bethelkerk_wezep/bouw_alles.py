"""Bouwt alles opnieuw op na een wijziging in gen.py:
generator -> controles -> montage -> SolidCraft-modellen -> screenshots -> bouwstappen -> snijbestanden
-> handleiding -> STEP/GLB-export -> foto-vergelijking -> rapport.
Gebruik: python bouw_alles.py            (alles, ca. 10 minuten)
         python bouw_alles.py --snel     (zonder screenshots/bouwstap-plaatjes/rapport)"""
import json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
SC = r"C:\Program Files\SolidCraft\solidcraft-cli.exe"
SNEL = "--snel" in sys.argv

def run(args, check_text=None, label=None):
    t0 = time.time()
    r = subprocess.run(args, cwd=HERE, capture_output=True, text=True, encoding="utf8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    print(f"[{time.time() - t0:5.0f} s] {label or ' '.join(os.path.basename(a) for a in args[:3])}")
    if r.returncode != 0:
        print(out[-3000:]); sys.exit(f"MISLUKT: {label}")
    if check_text and check_text not in out:
        print(out[-3000:]); sys.exit(f"CONTROLE MISLUKT ({label}): verwacht '{check_text}'")
    return out

def py(*a, **k): return run([PY] + list(a), **k)
def sc(*a, **k): return run([SC] + list(a), **k)

py("gen.py", check_text="lipjes zonder gastheer weggelaten: 0", label="generator")
py("bron/bag_lokaal.py", label="3D BAG + AHN naar lokaal (STL, doorsneden)")
out = py("overlap_check.py", check_text="overlappende paren: 0", label="overlapcontrole")
assert "dunne stukjes: 0" in out, out
py("stappen.py", "--alleen-indeling", label="bouwstappen indelen")
py("montage_check.py", check_text="Alles kan in elkaar", label="montagecontrole")
py("vastheid_check.py", check_text="los zonder lijm: 0 onderdelen", label="lijmvrij-controle")
sc("run", "bethelkerk_model.json", "--save", "bethelkerk.sc", "--quiet", "--validation", "off", label="SolidCraft: model (gegroepeerd)")
py("nest.py", label="snijbestanden 3 mm")
py("nest.py", "400", "300", "panels.json", "bestellen_tmp", "3", "--zonder-nummers", label="bestelbestanden zonder nummers")
import shutil
import glob as _glob
for f in _glob.glob(os.path.join(HERE, "bestellen", "bethelkerk_plaat_*_3mm.svg")): os.remove(f)   # oude platen weg
for f in sorted(_glob.glob(os.path.join(HERE, "bestellen_tmp", "plaat_??.svg"))):
    i = os.path.basename(f)[6:8]
    shutil.copy(f, os.path.join(HERE, "bestellen", f"bethelkerk_plaat_{i}_3mm.svg"))
shutil.copy(os.path.join(HERE, "bestellen_tmp", "onderdelenkaart.pdf"), os.path.join(HERE, "bestellen", "onderdelenkaart.pdf"))
shutil.rmtree(os.path.join(HERE, "bestellen_tmp"))
os.makedirs(os.path.join(HERE, "bestellen"), exist_ok=True); os.makedirs(os.path.join(HERE, "rapport"), exist_ok=True)
for f, path in (("step", "bethelkerk_maquette.step"), ("glb", "rapport/bethelkerk.glb")):
    tmp = os.path.join(HERE, "_export.json")
    json.dump({"commands": [{"command": "file.export", "params": {"path": path, "format": f}}]}, open(tmp, "w"))
    sc("run", "_export.json", "--in", "bethelkerk.sc", "--quiet", "--validation", "off", label=f"export {f}")
    os.remove(tmp)
if SNEL:
    py("maak_handleiding.py", label="handleiding"); sys.exit()

M = "bethelkerk.sc"
C0 = (126, 104, 25)
VIEWS = {  # naam: (target, yaw, pitch, distance)
    "01_noordhoek": (C0, 2.5, 0.35, 430), "02_oost_azaleastraat": (C0, -2.5, 0.3, 430), "03_zuid": (C0, -0.64, 0.3, 430),
    "04_west": (C0, 0.64, 0.3, 430), "05_boven": (C0, 0, 1.5, 420),
    "08_detail_dakkapellen": ((90, 110, 45), 2.9, 0.3, 120), "09_detail_dakkapel_zij": ((60, 110, 45), 2.2, 0.15, 90),
    "10_detail_ingang": ((150, 195, 15), -2.75, 0.15, 120), "11_detail_raamgevel": ((40, 168, 15), 2.45, 0.12, 110),
    "16_dakkapellen_zuidwest": ((90, 0, 45), 0.25, 0.3, 140), "17_westhoek": ((0, 20, 22), 1.2, 0.12, 130)}
for nm, (t, yaw, pitch, dist) in VIEWS.items():
    cam = json.dumps(dict(target=list(t), yaw=yaw, pitch=pitch, distance=dist))
    sc("snapshot", "--in", M, "--out", f"screenshots/{nm}.png", "--camera", cam, "--width", "1400", "--height", "900",
       "--no-axes", "--quality", "fine", label=f"screenshot {nm}")
sc("snapshot", "--in", M, "--out", "screenshots/06_interieur_doorsnede.png", "--section", "z=31", "--camera",
   json.dumps(dict(target=[100, 56, 5], yaw=-1.9, pitch=0.6, distance=260)), "--width", "1400", "--height", "900", "--no-axes", "--quality", "fine",
   label="screenshot doorsnede z")
sc("snapshot", "--in", M, "--out", "screenshots/07_dwarsdoorsnede.png", "--section", "x=91", "--camera",
   json.dumps(dict(target=[91, 104, 25], yaw=-1.5708, pitch=0.15, distance=330)), "--width", "1400", "--height", "900", "--no-axes", "--quality", "fine",
   label="screenshot dwarsdoorsnede")
for nm, yaw, pitch in (("12_vergelijking_3dbag", 2.5, 0.35), ("13_vergelijking_3dbag_boven", 0, 1.5707)):
    sc("snapshot", "controle/overlay.json", "--in", M, "--out", f"screenshots/{nm}.png", "--camera",
       json.dumps(dict(target=list(C0), yaw=yaw, pitch=pitch, distance=430)), "--width", "1400", "--height", "900", "--no-axes", "--no-grid",
       "--body", "3dbag_bethelkerk_1op100:opacity=0.35,color=#e03030", label=f"screenshot {nm}")
py("stappen.py", label="bouwstappen + explosietekeningen")
py("maak_handleiding.py", label="handleiding")
py("camera_match.py", "--render", label="foto-vergelijking")
py("build_rapport.py", label="rapport")
py("build_rapport.py", "--zonder-fotos", label="rapport zonder foto's (om te delen)")
print("KLAAR")
