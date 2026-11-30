"""Bouwstappen: indeling, screenshots per stap (nieuwe onderdelen oranje) en explosietekeningen
van de subassemblages (onderdelen uit elkaar geschoven langs hun montagerichting uit montage.json).
Gebruik: python stappen.py            (alle plaatjes)
         python stappen.py --alleen-indeling   (alleen bouwstappen.json, voor montage_check.py)"""
import json, os, subprocess, re, sys
import numpy as np
OUT = os.path.dirname(os.path.abspath(__file__))
SC = r"C:\Program Files\SolidCraft\solidcraft-cli.exe"
cmds = json.load(open(os.path.join(OUT, "bethelkerk_model.json")))["commands"]
mcmds = []   # maaswerk zit in bethelkerk_model.json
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
    n = P[code]["name"]; g = insub.get(code, ""); grp = P[code].get("group", "")
    if n == "grondplaat" or g == "Kerkzaal": return 1
    if g == "Aanbouw": return 2
    if grp == "interieur": return 3
    if grp == "pijler": return 2
    if n.startswith("dak aanbouw"): return 4
    return 5
TITELS = {1: "Grondplaat en kerkzaal (vier muren)", 2: "Aanbouw (muren in een ketting) en de pijlers bij de westhoek",
          3: "Interieur: podium, preekstoel, orgel en banken", 4: "Daken van de aanbouw (afneembaar)",
          5: "De kap: in de hand gebouwd en er als geheel op gezet (afneembaar)"}
NSTAP = len(TITELS)
st = {c: stap(c) for c in per}
info = []
for s in range(1, NSTAP + 1):
    new = [c for c in sorted(per) if st[c] == s]
    subs = sorted({insub[c] for c in new if c in insub})
    info.append({"stap": s, "titel": TITELS[s], "subassemblages": subs,
                 "onderdelen": [f'{c} {P[c]["name"]}' for c in new]})
json.dump(info, open(os.path.join(OUT, "bouwstappen.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1)
if "--alleen-indeling" in sys.argv: sys.exit()

def body(c):
    """het onderdeel zelf (niet een gravure-lichaam dat erbij hoort)"""
    return next(x["params"]["body_name"] for x in per[c] if x["command"] == "solid.extrude" and not x["params"]["body_name"].startswith("G"))
def shot(script, png, cam=None, view=None, extra=()):
    fn = os.path.join(OUT, "_tmp_stap.json"); json.dump({"commands": script}, open(fn, "w"))
    args = [SC, "snapshot", fn, "--out", png, "--width", "1400", "--height", "900", "--no-axes", "--quality", "fine"]
    args += (["--camera", cam] if cam else ["--view", view or "iso"]) + list(extra)
    subprocess.run(args, check=True, capture_output=True); os.remove(fn)

os.makedirs(os.path.join(OUT, "screenshots"), exist_ok=True)
CAM = '{"target":[125,105,25],"yaw":2.6,"pitch":0.45,"distance":440}'
for s in range(1, NSTAP + 1):
    sel = [c for c in sorted(per) if st[c] <= s]
    script = [x for c in sel for x in per[c]]
    for c in sel:
        script.append({"command": "appearance.assign", "params": {"bodies": [body(c)], "color": "#f08a24" if st[c] == s else colors.get(body(c), "#c9a46e")}})
    cam = CAM
    shot(script, os.path.join(OUT, "screenshots", f"stap_{s}.png"), cam=cam)
    print("stap", s, TITELS[s], len([c for c in sel if st[c] == s]))

# zonder kap (interieur zichtbaar) en met de kap opgetild
kap = [c for c in per if P[c].get("group") == "kap"]
rest = [c for c in sorted(per) if c not in kap]
def kleur(cs):
    return [{"command": "appearance.assign", "params": {"bodies": [body(c)], "color": colors.get(body(c), "#c9a46e")}} for c in cs]
shot([x for c in rest for x in per[c]] + kleur(rest), os.path.join(OUT, "screenshots", "14_zonder_kap.png"),
     cam='{"target":[100,70,10],"yaw":2.3,"pitch":0.62,"distance":300}')
opgetild = []
for c in kap:
    part = json.loads(json.dumps(per[c]))
    for x in part:
        if x["command"] == "sketch.create":
            o = x["params"]["plane"]["origin"]; o[2] = round(o[2] + 45, 4)
    opgetild += part
shot([x for c in rest for x in per[c]] + opgetild + kleur(rest + kap), os.path.join(OUT, "screenshots", "15_kap_opgetild.png"),
     cam='{"target":[126,104,40],"yaw":2.5,"pitch":0.35,"distance":470}')
print("plaatjes zonder kap en met opgetilde kap")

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
            for x in part:      # ook de gravure beweegt mee
                if x["command"] == "sketch.create":
                    o = np.array(x["params"]["plane"]["origin"]) + d * (18 + 6 * k)
                    x["params"]["plane"]["origin"] = [round(float(v), 4) for v in o]
        script += part
        script.append({"command": "appearance.assign", "params": {"bodies": [body(c)], "color": "#c9a46e" if c not in k_of else "#f08a24"}})
    fn = re.sub(r"[^a-z0-9]+", "_", g.lower()).strip("_")
    shot(script, os.path.join(OUT, "screenshots", f"sub_{fn}.png"), view="iso")
    print("explosietekening", g)
