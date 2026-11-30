"""Bouwstappen: indeling, screenshots per stap (nieuwe onderdelen oranje) en explosietekeningen
van de subassemblages (onderdelen uit elkaar geschoven langs hun montagerichting uit montage.json).
Gebruik: python stappen.py            (alle plaatjes)
         python stappen.py --alleen-indeling   (alleen bouwstappen.json, voor montage_check.py)"""
import json, os, subprocess, re, sys
import numpy as np
OUT = os.path.dirname(os.path.abspath(__file__))
SC = r"C:\Program Files\SolidCraft\solidcraft-cli.exe"
cmds = json.load(open(os.path.join(OUT, "bovenkerk_model.json")))["commands"]
mcmds = []   # maaswerk zit in bovenkerk_model.json
P = {p["code"]: p for p in json.load(open(os.path.join(OUT, "panels.json")))}
if os.path.exists(os.path.join(OUT, "maaswerk.json")):
    P.update({p["code"]: p for p in json.load(open(os.path.join(OUT, "maaswerk.json")))})
SUB = json.load(open(os.path.join(OUT, "subassemblages.json"), encoding="utf8"))
insub = {c: g for g, cs in SUB for c in cs}

# commando's per onderdeel
per, cur, colors = {}, [], {}
for c in cmds + mcmds:
    if c["command"] == "appearance.assign":
        for b in c["params"]["bodies"]: colors[b] = c["params"]["color"]
        continue
    cur.append(c)
    if c["command"] == "solid.extrude":
        k = c["params"]["body_name"].split(" ", 1)[0]
        if k.startswith("G") and k[1:] in per: per[k[1:]] = per[k[1:]] + cur   # gravure hoort bij zijn onderdeel
        else: per[k] = cur
        cur = []

HOST = {p["code"]: next((q["code"] for q in P.values() if q["name"] == p["name"][len("maaswerk "):]), None)
        for p in P.values() if p["code"].startswith("M")}
def stap(code):
    if code.startswith("M"): return stap(HOST[code])          # maaswerk zit vastgelijmd aan zijn muur
    n = P[code]["name"]; g = insub.get(code, "")
    if n == "grondplaat" or g in ("Toren", "Bijgebouw N", "Bijgebouw Z"): return 1
    if g == "Kern schip + koor": return 2
    # volgorde volgt de montageplanner: het schipdak loopt door over de viering en ligt over de bovenkant van de
    # zijbeukdakjes; de transeptarmen haken over de rand van het schipdak
    if g.startswith(("Zijbeuk", "Portaal")): return 3
    if n.startswith(("kooromgang", "spant kapel")): return 4
    if n.startswith(("dak bijgebouw", "dak N zijbeuk", "dak Z zijbeuk", "dak schip")): return 5
    if g.startswith("Transeptarm"): return 6
    return 7
TITELS = {1: "Grondplaat, toren en bijgebouwen", 2: "Kern: lange muren, spanten en koorsluiting", 3: "Zijbeuken en portalen",
          4: "Kooromgang en zijn dak", 5: "Dakjes van bijgebouwen en zijbeuken, en het doorlopende schipdak", 6: "Transeptarmen",
          7: "Balustrade, torendekplaat met spitskruis, overige daken en spits"}
st = {c: stap(c) for c in per}
info = []
for s in range(1, 8):
    new = [c for c in sorted(per) if st[c] == s]
    subs = sorted({insub[c] for c in new if c in insub})
    info.append({"stap": s, "titel": TITELS[s], "subassemblages": subs,
                 "onderdelen": [f'{c} {P[c]["name"]}' for c in new]})
json.dump(info, open(os.path.join(OUT, "bouwstappen.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
if "--alleen-indeling" in sys.argv: sys.exit()

def body(c): return per[c][-1]["params"]["body_name"]
def shot(script, png, cam=None, view=None, extra=()):
    fn = os.path.join(OUT, "_tmp_stap.json"); json.dump({"commands": script}, open(fn, "w"))
    args = [SC, "snapshot", fn, "--out", png, "--width", "1400", "--height", "900", "--no-axes", "--quality", "fine"]
    args += (["--camera", cam] if cam else ["--view", view or "iso"]) + list(extra)
    subprocess.run(args, check=True, capture_output=True); os.remove(fn)

os.makedirs(os.path.join(OUT, "screenshots"), exist_ok=True)
CAM = '{"target":[135,0,60],"yaw":-0.75,"pitch":0.5,"distance":540}'
for s in range(1, 8):
    sel = [c for c in sorted(per) if st[c] <= s]
    script = [x for c in sel for x in per[c]]
    for c in sel:
        script.append({"command": "appearance.assign", "params": {"bodies": [body(c)], "color": "#f08a24" if st[c] == s else colors.get(body(c), "#c9a46e")}})
    cam = CAM
    shot(script, os.path.join(OUT, "screenshots", f"stap_{s}.png"), cam=cam)
    print("stap", s, TITELS[s], len([c for c in sel if st[c] == s]))

# explosietekeningen subassemblages
mont = json.load(open(os.path.join(OUT, "montage.json"), encoding="utf8"))
for g, cs in SUB:
    seq = mont["subassemblages"][g]["volgorde"]          # in bouwvolgorde; richting = weg-richting
    script = []
    k_of = {}
    for k, e in enumerate(seq, 1):
        for c in e["codes"]: k_of[c] = (k, np.array(e["richting"]))
    for c in cs:
        part = json.loads(json.dumps(per[c]))
        if c in k_of:
            k, d = k_of[c]
            o = np.array(part[0]["params"]["plane"]["origin"]) + d * (18 + 6 * k)
            part[0]["params"]["plane"]["origin"] = [round(float(v), 4) for v in o]
        script += part
        script.append({"command": "appearance.assign", "params": {"bodies": [body(c)], "color": "#c9a46e" if c not in k_of else "#f08a24"}})
    fn = re.sub(r"[^a-z0-9]+", "_", g.lower()).strip("_")
    shot(script, os.path.join(OUT, "screenshots", f"sub_{fn}.png"), view="iso")
    print("explosietekening", g)
