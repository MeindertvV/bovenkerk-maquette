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
out = py("overlap_check.py", check_text="overlappende paren: 0", label="overlapcontrole")
assert "dunne stukjes: 0" in out, out
py("stappen.py", "--alleen-indeling", label="bouwstappen indelen")
py("montage_check.py", check_text="Alles kan in elkaar", label="montagecontrole")
py("vastheid_check.py", check_text="los zonder lijm: 0 onderdelen", label="lijmvrij-controle")
sc("run", "bovenkerk_model.json", "--save", "bovenkerk.sc", "--quiet", "--validation", "off", label="SolidCraft: model (gegroepeerd, met maaswerk)")
py("nest.py", label="snijbestanden 3 mm")
py("nest.py", "200", "150", "maaswerk.json", "snijbestanden_maaswerk", "1", label="snijbestanden maaswerk")
py("nest.py", "400", "300", "panels.json", "bestellen_tmp", "3", "--zonder-nummers", label="bestelbestanden zonder nummers")
import shutil
import glob as _glob
for f in _glob.glob(os.path.join(HERE, "bestellen", "bovenkerk_plaat_*_3mm.svg")): os.remove(f)   # oude platen weg
for f in sorted(_glob.glob(os.path.join(HERE, "bestellen_tmp", "plaat_??.svg"))):
    i = os.path.basename(f)[6:8]
    shutil.copy(f, os.path.join(HERE, "bestellen", f"bovenkerk_plaat_{i}_3mm.svg"))
shutil.copy(os.path.join(HERE, "bestellen_tmp", "onderdelenkaart.pdf"), os.path.join(HERE, "bestellen", "onderdelenkaart.pdf"))
shutil.rmtree(os.path.join(HERE, "bestellen_tmp"))
for f, path in (("step", "bovenkerk_maquette.step"), ("glb", "rapport/bovenkerk.glb")):
    tmp = os.path.join(HERE, "_export.json")
    json.dump({"commands": [{"command": "file.export", "params": {"path": path, "format": f}}]}, open(tmp, "w"))
    sc("run", "_export.json", "--in", "bovenkerk.sc", "--quiet", "--validation", "off", label=f"export {f}")
    os.remove(tmp)
if SNEL:
    py("maak_handleiding.py", label="handleiding"); sys.exit()

M = "bovenkerk.sc"
VIEWS = {  # naam: (target, yaw, pitch, distance)
    "01_zuidwest": ((135, 0, 70), -0.75, 0.45, 560), "02_noordwest": ((135, 0, 70), 2.4, 0.4, 560),
    "03_zuid": ((135, 0, 70), 0, 0.04, 520), "04_oost": ((135, 0, 70), -1.5708, 0.1, 420), "05_boven": ((135, 0, 70), 0, 1.5, 500),
    "08_detail_viering": ((165, 25, 85), -0.9, 0.5, 150), "11_detail_portaal": ((132, -68, 45), -0.6, 0.35, 110),
    "12_detail_maaswerk_transept": ((160, -60, 40), -0.35, 0.2, 120), "13_detail_kooromgang": ((225, -20, 45), -0.9, 0.3, 130),
    "14_doorkijk_zijbeuk": ((90, -80, 30), -0.15, 0.08, 120)}
for nm, (t, yaw, pitch, dist) in VIEWS.items():
    cam = json.dumps(dict(target=list(t), yaw=yaw, pitch=pitch, distance=dist))
    sc("snapshot", "--in", M, "--out", f"screenshots/{nm}.png", "--camera", cam, "--width", "1400", "--height", "900",
       "--no-axes", "--quality", "fine", label=f"screenshot {nm}")
sc("snapshot", "--in", M, "--out", "screenshots/06_doorsnede_z100.png", "--section", "z=100", "--camera",
   json.dumps(dict(target=[135, 0, 40], yaw=-0.6, pitch=0.9, distance=430)), "--width", "1400", "--height", "900", "--no-axes", "--quality", "fine",
   label="screenshot doorsnede z")
sc("snapshot", "--in", M, "--out", "screenshots/07_doorsnede_lengte.png", "--section", "XZ", "--camera",
   json.dumps(dict(target=[135, 0, 70], yaw=3.0, pitch=0.25, distance=480)), "--width", "1400", "--height", "900", "--no-axes", "--quality", "fine",
   label="screenshot lengtedoorsnede")
for nm, yaw, pitch in (("09_vergelijking_3dbag_zuid", 0, 0.04), ("10_vergelijking_3dbag_boven", 0, 1.5707)):
    sc("snapshot", "controle/overlay.json", "--in", "bovenkerk.sc", "--out", f"screenshots/{nm}.png", "--camera",
       json.dumps(dict(target=[135, 0, 70], yaw=yaw, pitch=pitch, distance=480)), "--width", "1400", "--height", "900", "--no-axes", "--no-grid",
       "--body", "3dbag_bovenkerk_1op300:opacity=0.35,color=#e03030", label=f"screenshot {nm}")
py("stappen.py", label="bouwstappen + explosietekeningen")
py("maak_handleiding.py", label="handleiding")
py("camera_match.py", "--render", label="foto-vergelijking")
py("build_rapport.py", label="rapport")
print("KLAAR")
